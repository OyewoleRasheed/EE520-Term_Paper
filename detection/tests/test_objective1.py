import numpy as np
from pytest import approx

from acpf import solve_acpf
from matpower_report import read_report
from network import nominal_loads
from run_objective1 import validate

EPS = 1e-9


def test_read_report(net):
    buses, branches = read_report()
    assert len(buses) == 33
    assert len(branches) == 37
    b18 = buses.set_index("bus").loc[18]
    assert b18.vm == 0.913
    assert b18.va_deg == -0.495
    assert branches.set_index("branch").loc[2, "loss_mw"] == 0.052
    first = branches.iloc[:32]
    assert list(zip(first.from_bus, first.to_bus)) == list(zip(net.from_bus, net.to_bus))
    ties = branches.iloc[32:]
    assert (ties[["p_from_mw", "q_from_mvar", "p_to_mw", "q_to_mvar", "loss_mw"]] == 0).all().all()


def test_validation_within_report_rounding(net):
    ac = solve_acpf(net, *nominal_loads())
    buses, branches = read_report()
    bus_t, br_t, summary = validate(ac, buses, branches)
    assert (bus_t.dvm.abs() <= 0.0005 + EPS).all()
    assert (bus_t.dva_deg.abs() <= 0.0005 + EPS).all()
    for col in ("dp_from_mw", "dq_from_mvar", "dp_to_mw", "dq_to_mvar"):
        assert (br_t[col].abs() <= 0.005 + EPS).all(), col
    assert (br_t.dloss_mw.abs() <= 0.0005 + EPS).all()
    assert (br_t.dloss_mvar.abs() <= 0.005 + EPS).all()
    s = summary.set_index("metric").value
    assert abs(s["total_loss_kw"] / 1000 - 0.203) <= 0.0005
    assert s["min_vm_bus"] == 18
