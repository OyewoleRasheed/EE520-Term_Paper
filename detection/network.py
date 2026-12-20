"""The IEEE 33-bus radial feeder (Baran & Wu): branch data in per unit, the bus admittance
matrix, and the downstream sets every later module uses.

Conventions: buses are numbered from 1 (bus 1 is the slack). A bus array has length `n_bus` and
index i holds bus i + 1. A branch array has one entry per row of `33_bus_branch_data.csv`.
"""
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import paths

BASE_KV = 12.66
BASE_MVA = 10.0
Z_BASE_OHM = BASE_KV**2 / BASE_MVA
S_BASE_KW = 1e4


@dataclass(frozen=True)
class Network:
    from_bus: np.ndarray  # (n_branch,) int, 1-based
    to_bus: np.ndarray  # (n_branch,) int, 1-based
    r_pu: np.ndarray  # (n_branch,)
    x_pu: np.ndarray  # (n_branch,)
    down_buses: tuple  # D(b): 1-based buses below branch b, its to-bus included
    down_branches: tuple  # T(b): indices of branch b and every branch below it
    n_bus: int


def make_network(from_bus, to_bus, r_pu, x_pu) -> Network:
    """Build a radial network and its downstream sets. Bus 1 is the root."""
    from_bus = np.asarray(from_bus, dtype=int)
    to_bus = np.asarray(to_bus, dtype=int)
    n_bus = len(to_bus) + 1
    feeding = {int(t): b for b, t in enumerate(to_bus)}  # each non-root bus has one feeding branch
    if sorted(feeding) != list(range(2, n_bus + 1)):
        raise ValueError("not a radial network on buses 1..n with root 1")
    children = {j: [] for j in range(1, n_bus + 1)}
    for b, f in enumerate(from_bus):
        children[int(f)].append(b)

    def below(b):
        branches = [b]
        for c in children[int(to_bus[b])]:
            branches += below(c)
        return branches

    down_branches = tuple(np.array(below(b), dtype=int) for b in range(len(to_bus)))
    down_buses = tuple(to_bus[t] for t in down_branches)
    return Network(from_bus, to_bus, np.asarray(r_pu, dtype=float), np.asarray(x_pu, dtype=float),
                   down_buses, down_branches, n_bus)


def load_network(path=paths.BRANCH_CSV) -> Network:
    df = pd.read_csv(path)
    return make_network(df.from_bus.to_numpy(), df.to_bus.to_numpy(),
                        df.r_ohm.to_numpy() / Z_BASE_OHM, df.x_ohm.to_numpy() / Z_BASE_OHM)


def ybus(net: Network) -> np.ndarray:
    """Bus admittance matrix in pu. Series branches only: case33bw has no shunts or line charging."""
    Y = np.zeros((net.n_bus, net.n_bus), dtype=complex)
    y = 1.0 / (net.r_pu + 1j * net.x_pu)
    f = net.from_bus - 1
    t = net.to_bus - 1
    np.add.at(Y, (f, f), y)
    np.add.at(Y, (t, t), y)
    np.add.at(Y, (f, t), -y)
    np.add.at(Y, (t, f), -y)
    return Y


def branch_index(net: Network, from_bus: int, to_bus: int) -> int:
    hits = np.flatnonzero((net.from_bus == from_bus) & (net.to_bus == to_bus))
    if len(hits) != 1:
        raise KeyError(f"no branch {from_bus}-{to_bus}")
    return int(hits[0])


def nominal_loads(path=paths.CASE33BW) -> tuple[np.ndarray, np.ndarray]:
    """Nominal P (kW) and Q (kVAr) per bus from the `mpc.bus` rows of case33bw.m (PD, QD in kW, kVAr)."""
    text = Path(path).read_text()
    block = re.search(r"mpc\.bus\s*=\s*\[[^\n]*\n(.*?)\];", text, re.S).group(1)
    rows = [line.split(";")[0].split() for line in block.splitlines() if line.strip()]
    data = np.array(rows, dtype=float)
    n = int(data[:, 0].max())
    P = np.zeros(n)
    Q = np.zeros(n)
    P[data[:, 0].astype(int) - 1] = data[:, 2]
    Q[data[:, 0].astype(int) - 1] = data[:, 3]
    return P, Q
