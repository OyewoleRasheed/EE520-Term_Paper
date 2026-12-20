"""False negawatt claims: the smallest claim the estimator detects (spec §6, §7.5, §8 objective 4).

A false claim of c kW by the user at bus k means bus k draws c kW more P than its schedule; Q is
unchanged. Approach A re-runs the whole chain for each trial claim (AC power flow → meter readings →
WLS → chi-square alarm) and finds the smallest alarming claim by a scan, then bisection. Approach B
is the closed form from the linear WLS, kept as a cross-check: the gap between the two is the
nonlinearity (the claim's own extra losses).
"""
import math
from typing import Callable

import numpy as np

from acpf import ACResult, solve_acpf
from network import Network
from schedules import Schedule
from wls import Estimator

SCAN_KW = {"step": 1.0, "hi": 500.0, "tol": 0.01}
SCAN_FACTOR = {"step": 0.05, "hi": 10.0, "tol": 1e-4}
SCENARIO1_INTERVALS = (7, 39)
SCENARIO2_INTERVAL = 7
SCENARIO2_GROUPS = {
    "pair_same_lateral": (21, 22),
    "pair_across": (22, 18),
    "zone_2_6": (3, 5, 6),
    "zone_19_22": (19, 21, 22),
    "zone_7_18": (9, 10, 11, 12, 13, 15, 16, 17, 18),
    "zone_26_33": (26, 27, 28, 33),
    "all_sellers": None,  # every bus that sold nW in the interval
}


def group_buses(name: str, sched: Schedule, t: int) -> tuple[int, ...]:
    buses = SCENARIO2_GROUPS[name]
    if buses is None:
        return tuple(int(b) for b in np.flatnonzero(sched.nw_sold_kw[t - 1] > 1e-9) + 1)
    return tuple(buses)


def first_alarm(alarm: Callable[[float], bool], *, step: float, hi: float, tol: float) -> float:
    """Smallest x in (0, hi] that alarms: scan step, 2·step, … then bisect the first alarming step to
    tol. The scan comes first because J can dip before it rises. Returns inf if nothing alarms."""
    prev = 0.0
    for i in range(1, int(round(hi / step)) + 1):
        x = i * step
        if alarm(x):
            lo, up = prev, x
            while up - lo > tol:
                mid = 0.5 * (lo + up)
                if alarm(mid):
                    up = mid
                else:
                    lo = mid
            return up
        prev = x
    return math.inf


class ClaimModel:
    """AC meter readings at one interval for extra loads on top of the schedule, cached and warm-started."""

    def __init__(self, net: Network, sched: Schedule, t: int, honest: ACResult):
        self.net = net
        self.p = sched.p_kw[t - 1]
        self.q = sched.q_kvar[t - 1]
        self.honest = honest
        self.cache: dict[bytes, np.ndarray] = {}
        self.solves = 0
        self.last: ACResult | None = None
        self.max_mismatch_pu = 0.0  # spec §8 self-check over every solve
        self.max_balance_kw = 0.0  # |Σgen − Σload − Σloss|

    def readings_kw(self, extra_kw: np.ndarray) -> np.ndarray:
        """Sending-end P (kW) on every branch with load p + extra_kw."""
        key = np.round(np.asarray(extra_kw, dtype=float), 9).tobytes()
        if key not in self.cache:
            load = self.p + extra_kw
            self.last = solve_acpf(self.net, load, self.q, start=self.honest)
            self.solves += 1
            self.max_mismatch_pu = max(self.max_mismatch_pu, self.last.max_mismatch_pu)
            self.max_balance_kw = max(self.max_balance_kw,
                                      abs(self.last.p_gen_kw - load.sum() - self.last.loss_kw.sum()))
            self.cache[key] = self.last.p_from_kw
        return self.cache[key]


def _unit(est: Estimator, bus: int) -> np.ndarray:
    e = np.zeros(len(est.z_pseudo) + 1)
    e[bus - 1] = 1.0
    return e


def smallest_claim_kw(readings: Callable[[np.ndarray], np.ndarray], est: Estimator, bus: int,
                      scan: dict = SCAN_KW) -> float:
    """Approach A: the smallest false claim at `bus` that raises the alarm (inf if none up to scan['hi'])."""
    meters = list(est.meters)
    e = _unit(est, bus)
    return first_alarm(lambda c: est.alarm(readings(c * e)[meters]), **scan)


def closed_form_claim_kw(est: Estimator, honest_meter_kw: np.ndarray, net: Network, bus: int) -> float:
    """Approach B: the claim c where the linear-WLS J(c) = J₀ + 2cβ + c²α first reaches the threshold.

    z(c) = z₀ + c·d, with d marking the meter rows whose D(b) holds the bus. With W = diag(1/σ²),
    G = HᵀWH and M = I − H G⁻¹ HᵀW: ρ₀ = M(z₀ − c_off), d̃ = M d, α = d̃ᵀW d̃, β = d̃ᵀW ρ₀."""
    n, m = len(est.z_pseudo), len(est.meters)
    w = 1.0 / est.sigma**2
    HtW = est.H.T * w
    G = HtW @ est.H
    M = lambda v: v - est.H @ np.linalg.solve(G, HtW @ v)
    z0 = np.concatenate([est.z_pseudo, np.asarray(honest_meter_kw, dtype=float)])
    rho0 = M(z0 - est.c)
    d = np.zeros(n + m)
    for i, b in enumerate(est.meters):
        d[n + i] = float(bus in net.down_buses[b])
    dt = M(d)
    alpha = float(np.sum(w * dt * dt))
    beta = float(np.sum(w * dt * rho0))
    j0 = float(np.sum(w * rho0 * rho0))
    if j0 > est.threshold:
        return 0.0
    if alpha <= 0.0:
        return math.inf
    return (-beta + math.sqrt(beta**2 - alpha * (j0 - est.threshold))) / alpha


def smallest_group_factor(readings: Callable[[np.ndarray], np.ndarray], est: Estimator, buses,
                          nw_sold_kw_t: np.ndarray, scan: dict = SCAN_FACTOR) -> float:
    """Smallest f such that every bus in the group claiming f × its nW sold raises the alarm."""
    meters = list(est.meters)
    e = np.zeros(len(est.z_pseudo) + 1)
    for b in buses:
        e[b - 1] = nw_sold_kw_t[b - 1]
    return first_alarm(lambda f: est.alarm(readings(f * e)[meters]), **scan)
