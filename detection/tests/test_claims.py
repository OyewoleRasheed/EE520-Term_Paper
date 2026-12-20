import math

import numpy as np
from pytest import approx

from claims import (ClaimModel, closed_form_claim_kw, first_alarm, group_buses, smallest_claim_kw)
from lindistflow import lindistflow, loss_estimate_kw
from network import branch_index
from wls import build_estimator


def test_first_alarm_monotone():
    c = first_alarm(lambda c: c >= 3.217, step=1.0, hi=500.0, tol=0.01)
    assert 3.217 <= c <= 3.227


def test_first_alarm_finds_first_window():
    c = first_alarm(lambda c: 2.5 <= c <= 3.5 or c >= 6, step=1.0, hi=500.0, tol=0.01)
    assert c == approx(2.5, abs=0.01)


def test_first_alarm_at_first_point():
    c = first_alarm(lambda c: True, step=1.0, hi=500.0, tol=0.01)
    assert 0 < c <= 0.01


def test_first_alarm_none():
    assert first_alarm(lambda c: False, step=1.0, hi=500.0, tol=0.01) == math.inf


def test_A_equals_B_on_linear_readings(net, base):
    est = build_estimator(net, base, 39, "five", 0.05, "loss_corrected")
    lhat = loss_estimate_kw(net, base.p_br_kw[38], base.q_br_kvar[38], base.v2[38])
    down_loss = np.array([lhat[net.down_branches[b]].sum() for b in range(32)])
    offset = np.zeros(32)
    offset[branch_index(net, 1, 2)] = 6.0

    def readings(extra):
        p_br = lindistflow(net, base.p_kw[38] + extra, base.q_kvar[38])[0]
        return p_br + down_loss + offset

    honest = readings(np.zeros(33))[list(est.meters)]
    for bus in (11, 18, 33):
        a = smallest_claim_kw(readings, est, bus)
        b = closed_form_claim_kw(est, honest, net, bus)
        assert math.isfinite(a), bus
        assert abs(a - b) <= 0.01 + 1e-9, (bus, a, b)


def test_readings_cache(net, base, base_ac):
    model = ClaimModel(net, base, 39, base_ac[38])
    extra = np.zeros(33)
    extra[17] = 5.0
    r1 = model.readings_kw(extra)
    r2 = model.readings_kw(extra.copy())
    assert np.array_equal(r1, r2)
    assert model.solves == 1


def test_largest_claim_converges(net, base, base_ac):
    model = ClaimModel(net, base, 39, base_ac[38])
    extra = np.zeros(33)
    extra[17] = 500.0
    model.readings_kw(extra)
    assert model.last.vm.min() == approx(0.8912, abs=5e-4)


def test_group_sums(base):
    expected = {"pair_same_lateral": 18.20, "pair_across": 18.20, "zone_2_6": 23.0, "zone_19_22": 27.8,
                "zone_7_18": 60.8, "zone_26_33": 25.5, "all_sellers": 137.1}
    for name, kw in expected.items():
        buses = group_buses(name, base, 7)
        assert base.nw_sold_kw[6, np.array(buses) - 1].sum() == approx(kw, abs=0.05), name
    assert len(group_buses("all_sellers", base, 7)) == 19
