"""Read the market's saved schedules (phase 1, `market_model/`) for the two runs phase 2 uses.

Arrays are (48 intervals, 33 buses) or (48, 32 branches); row t − 1 is interval t. User k sits at
bus k + 1. Phase 2 only reads these files and never re-solves the market.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

import paths

RUNS = {
    "base": "results_centralized_case_by_case/case_1_Base",
    "minus30": "results_centralized_branch_sensitivity/BranchLimit_-30pct",
}
P_LIMIT_SCALE = {"base": 1.0, "minus30": 0.7}  # the sweep scales P limits only (Case_Runs.jl:216, 235)
# CES units and their member users, copied from market_model/System_Layout.jl:16-23.
CES_GROUPS = {
    18: tuple(range(6, 18)),
    22: (1, *range(18, 22)),
    25: (2, *range(22, 25)),
    33: (*range(3, 6), *range(25, 33)),
}
N_T, N_BUS, N_USER = 48, 33, 32


@dataclass(frozen=True)
class Schedule:
    run: str
    p_kw: np.ndarray  # scheduled net P per bus (10_net_load_per_bus), bus 1 = 0
    q_kvar: np.ndarray  # reactive load per bus, bus 1 = 0
    ces_kw: np.ndarray  # CES group injection P_c − P_d at buses 18/22/25/33, else 0
    u_kw: np.ndarray  # p_kw − ces_kw: the users' own net load
    nw_sold_kw: np.ndarray  # nW sold by the user at each bus
    p_br_kw: np.ndarray  # (48, 32) market LinDistFlow P flows (06a)
    q_br_kvar: np.ndarray  # (48, 32) market LinDistFlow Q flows (06b)
    v2: np.ndarray  # squared voltage per bus (07)
    congestion: np.ndarray  # (48, 32) |P| / scaled P limit (08a)
    p_limit_kw: np.ndarray  # (32,)
    q_limit_kvar: np.ndarray  # (32,)


def _by_user(df: pd.DataFrame, prefix: str) -> np.ndarray:
    """(48, 33) array with column `<prefix><k>` of user k placed at bus k + 1."""
    out = np.zeros((N_T, N_BUS))
    out[:, 1:] = df[[f"{prefix}{k}" for k in range(1, N_USER + 1)]].to_numpy()
    return out


def load_schedule(run: str) -> Schedule:
    folder = paths.MARKET / RUNS[run]
    read = lambda name: pd.read_csv(folder / f"{name}.csv")

    p_kw = read("10_net_load_per_bus")[[f"Bus_{k}_kW" for k in range(1, N_BUS + 1)]].to_numpy()
    q_kvar = np.zeros((N_T, N_BUS))
    q_kvar[:, 1:] = pd.read_csv(paths.MARKET / "33_bus_reactive_power_data.csv").to_numpy()  # by position

    charge = _by_user(read("04b_ces_charge"), "charge_P")
    discharge = _by_user(read("04c_ces_discharge"), "discharge_P")
    ces_kw = np.zeros((N_T, N_BUS))
    for bus, members in CES_GROUPS.items():
        cols = list(members)  # user k sits at bus k + 1, which is index k of a bus array
        ces_kw[:, bus - 1] = (charge[:, cols] - discharge[:, cols]).sum(axis=1)

    v07 = read("07_bus_voltages")
    limits = pd.read_csv(paths.MARKET / "Power_Flow_Limits_MATPOWER_Base_Copy.csv")
    return Schedule(
        run=run,
        p_kw=p_kw,
        q_kvar=q_kvar,
        ces_kw=ces_kw,
        u_kw=p_kw - ces_kw,
        nw_sold_kw=_by_user(read("02c_p2p_nW_sell"), "nW_sell_P"),
        p_br_kw=read("06a_branch_P_flows_kW").drop(columns="Hour").to_numpy(),
        q_br_kvar=read("06b_branch_Q_flows_kVAr").drop(columns="Hour").to_numpy(),
        v2=v07[[f"V2_bus{k}" for k in range(1, N_BUS + 1)]].to_numpy(),
        congestion=read("08a_branch_congestion").drop(columns="Hour").to_numpy(),
        p_limit_kw=limits.P_Limit.to_numpy() * 1000 * P_LIMIT_SCALE[run],
        q_limit_kvar=limits.Q_Limit.to_numpy() * 1000,
    )
