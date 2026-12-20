"""The operator's Weighted Least Squares estimator with a chi-square bad-data alarm (spec §7.3–7.4).

State: the net P of buses 2..33 (32 values, kW). Measurements: one pseudo-measurement per bus (the
cleared schedule) and 1 or 5 P meters at branch sending ends. Everything is linear in P:
h = H x + c, where H = [I; A] (row b of A marks the buses in D(b)) and c holds, for the
loss-corrected operator, each meter's downstream loss estimate Σ_{e∈T(b)} L̂_e (0 for the baseline).

    x̂ = (HᵀWH)⁻¹ HᵀW (z − c),   J = Σ (z − Hx̂ − c)² / σ²,   alarm if J > χ²_{1−α}(m − n),

where W = diag(1/σ²) and m − n is the number of meters.
"""
from dataclasses import dataclass, replace

import numpy as np
from scipy.stats import chi2

from acpf import ACResult
from lindistflow import loss_estimate_kw
from network import Network, branch_index
from schedules import Schedule

METER_SETUPS = {"substation": ((1, 2),), "five": ((1, 2), (2, 19), (3, 23), (6, 26), (6, 7))}
PSEUDO_ACCURACY = (0.02, 0.05, 0.10, 0.20)
METER_ACCURACY = 0.01
ALPHA = 0.05
OPERATORS = ("loss_corrected", "baseline")
N_T = 48


def chi2_threshold(n_meters: int, alpha: float = ALPHA) -> float:
    return float(chi2.ppf(1 - alpha, n_meters))


@dataclass(frozen=True)
class Estimator:
    H: np.ndarray  # (32 + m, 32)
    c: np.ndarray  # (32 + m,) offsets: 0 for pseudo rows, downstream L̂ for meter rows
    sigma: np.ndarray  # (32 + m,) kW
    z_pseudo: np.ndarray  # (32,) scheduled net P at buses 2..33
    threshold: float
    meters: tuple  # branch indices

    def estimate(self, z_meter_kw) -> tuple[np.ndarray, float]:
        z = np.concatenate([self.z_pseudo, np.asarray(z_meter_kw, dtype=float)])
        w = 1.0 / self.sigma**2
        HtW = self.H.T * w
        x_hat = np.linalg.solve(HtW @ self.H, HtW @ (z - self.c))
        r = z - self.H @ x_hat - self.c
        return x_hat, float(np.sum(w * r**2))

    def alarm(self, z_meter_kw) -> bool:
        return self.estimate(z_meter_kw)[1] > self.threshold

    def widened(self, e_kw) -> "Estimator":
        """Meter σ_b ← √(σ_b² + e_b²); pseudo-measurement σ unchanged."""
        sigma = self.sigma.copy()
        sigma[32:] = np.sqrt(sigma[32:] ** 2 + np.asarray(e_kw, dtype=float) ** 2)
        return replace(self, sigma=sigma)


def build_estimator(net: Network, sched: Schedule, t: int, setup: str, p: float, operator: str) -> Estimator:
    if operator not in OPERATORS:
        raise ValueError(f"unknown operator {operator!r}")
    meters = tuple(branch_index(net, f, to) for f, to in METER_SETUPS[setup])
    n = net.n_bus - 1
    A = np.zeros((len(meters), n))
    for i, b in enumerate(meters):
        A[i, net.down_buses[b] - 2] = 1.0
    if operator == "loss_corrected":
        lhat = loss_estimate_kw(net, sched.p_br_kw[t - 1], sched.q_br_kvar[t - 1], sched.v2[t - 1])
        c_meter = np.array([lhat[net.down_branches[b]].sum() for b in meters])
    else:
        c_meter = np.zeros(len(meters))
    z_pseudo = sched.p_kw[t - 1, 1:].astype(float)
    h = A @ z_pseudo + c_meter
    sigma = np.concatenate([p * np.maximum(np.abs(sched.u_kw[t - 1, 1:]), 1.0), METER_ACCURACY * np.abs(h)])
    return Estimator(np.vstack([np.eye(n), A]), np.concatenate([np.zeros(n), c_meter]), sigma, z_pseudo,
                     chi2_threshold(len(meters)), meters)


@dataclass(frozen=True)
class Calibration:
    needed: bool
    e_kw: np.ndarray  # (m,) widening per meter; zeros if not needed
    alarms_before: int
    alarms_after: int
    j_before: np.ndarray  # (48,)
    j_after: np.ndarray  # (48,)


def calibrate(net: Network, sched: Schedule, ac: list[ACResult], setup: str, p: float,
              operator: str) -> Calibration:
    """Honest-day calibration (spec §7.4): if any of the 48 honest intervals alarms, widen each meter's
    σ by its largest honest prediction error e_b = max_t |z_b − h_b(x_sched)|."""
    ests = [build_estimator(net, sched, t, setup, p, operator) for t in range(1, N_T + 1)]
    z = [ac[t].p_from_kw[list(ests[t].meters)] for t in range(N_T)]
    j_before = np.array([est.estimate(zt)[1] for est, zt in zip(ests, z)])
    alarms_before = int((j_before > ests[0].threshold).sum())
    m = len(ests[0].meters)
    if alarms_before:
        errors = np.array([np.abs(zt - (est.H[32:] @ est.z_pseudo + est.c[32:])) for est, zt in zip(ests, z)])
        e_kw = errors.max(axis=0)
        j_after = np.array([est.widened(e_kw).estimate(zt)[1] for est, zt in zip(ests, z)])
    else:
        e_kw = np.zeros(m)
        j_after = j_before.copy()
    return Calibration(bool(alarms_before), e_kw, alarms_before, int((j_after > ests[0].threshold).sum()),
                       j_before, j_after)


def all_calibrations(net: Network, sched: Schedule, ac: list[ACResult]) -> dict[tuple[str, str, float], Calibration]:
    return {(op, setup, p): calibrate(net, sched, ac, setup, p, op)
            for op in OPERATORS for setup in METER_SETUPS for p in PSEUDO_ACCURACY}
