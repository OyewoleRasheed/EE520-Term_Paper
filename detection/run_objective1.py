"""Objective 1: the Newton–Raphson solver at case33bw's nominal load, validated against the saved
MATPOWER report. Writes `results/obj1_validation/{bus_validation,branch_validation,summary}.csv`."""
import numpy as np
import pandas as pd

import paths
from acpf import ACResult, solve_acpf
from matpower_report import read_report
from network import load_network, nominal_loads

OUT = paths.RESULTS / "obj1_validation"


def validate(ac: ACResult, buses: pd.DataFrame, branches: pd.DataFrame):
    """Bus, branch and summary tables comparing our solution with the MATPOWER report."""
    bus_t = pd.DataFrame({"bus": np.arange(1, len(ac.vm) + 1), "vm": ac.vm, "va_deg": np.degrees(ac.va)})
    ref = buses.set_index("bus").loc[bus_t.bus]
    bus_t["vm_matpower"] = ref.vm.to_numpy()
    bus_t["dvm"] = bus_t.vm - bus_t.vm_matpower
    bus_t["va_deg_matpower"] = ref.va_deg.to_numpy()
    bus_t["dva_deg"] = bus_t.va_deg - bus_t.va_deg_matpower
    bus_t = bus_t[["bus", "vm", "vm_matpower", "dvm", "va_deg", "va_deg_matpower", "dva_deg"]]

    n = len(ac.p_from_kw)
    rb = branches.iloc[:n].reset_index(drop=True)
    br_t = rb[["branch", "from_bus", "to_bus"]].copy()
    ours = {"p_from_mw": ac.p_from_kw, "q_from_mvar": ac.q_from_kvar, "p_to_mw": ac.p_to_kw,
            "q_to_mvar": ac.q_to_kvar, "loss_mw": ac.loss_kw, "loss_mvar": ac.loss_kvar}
    for col, kw in ours.items():
        br_t[col] = kw / 1000
        br_t[f"{col}_matpower"] = rb[col]
        br_t[f"d{col}"] = br_t[col] - br_t[f"{col}_matpower"]

    dp = br_t[["dp_from_mw", "dp_to_mw"]].abs().to_numpy().max()
    dq = br_t[["dq_from_mvar", "dq_to_mvar"]].abs().to_numpy().max()
    summary = pd.DataFrame([
        ("total_loss_kw", ac.loss_kw.sum()),
        ("total_loss_matpower_mw", branches.attrs.get("total_loss_mw", rb.loss_mw.sum())),
        ("min_vm", ac.vm.min()),
        ("min_vm_bus", int(ac.vm.argmin()) + 1),
        ("p_gen_kw", ac.p_gen_kw),
        ("q_gen_kvar", ac.q_gen_kvar),
        ("iterations", ac.iterations),
        ("max_mismatch_pu", ac.max_mismatch_pu),
        ("max_abs_dvm", bus_t.dvm.abs().max()),
        ("max_abs_dva_deg", bus_t.dva_deg.abs().max()),
        ("max_abs_dp_mw", dp),
        ("max_abs_dq_mvar", dq),
        ("max_abs_dloss_mw", br_t.dloss_mw.abs().max()),
    ], columns=["metric", "value"])
    return bus_t, br_t, summary


def main() -> None:
    net = load_network()
    ac = solve_acpf(net, *nominal_loads())
    bus_t, br_t, summary = validate(ac, *read_report())
    OUT.mkdir(parents=True, exist_ok=True)
    bus_t.to_csv(OUT / "bus_validation.csv", index=False)
    br_t.to_csv(OUT / "branch_validation.csv", index=False)
    summary.to_csv(OUT / "summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
