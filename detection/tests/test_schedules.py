import numpy as np
from pytest import approx

from network import branch_index

METER_BRANCHES = [(1, 2), (2, 19), (3, 23), (6, 26), (6, 7)]


def test_shapes_and_slack(base):
    for name in ("p_kw", "q_kvar", "ces_kw", "u_kw", "nw_sold_kw", "v2"):
        assert getattr(base, name).shape == (48, 33), name
    for name in ("p_br_kw", "q_br_kvar", "congestion"):
        assert getattr(base, name).shape == (48, 32), name
    assert base.p_limit_kw.shape == base.q_limit_kvar.shape == (32,)
    assert np.all(base.p_kw[:, 0] == 0)
    assert np.all(base.nw_sold_kw[:, 0] == 0)


def test_ces_split(base):
    assert np.allclose(base.u_kw + base.ces_kw, base.p_kw)
    nonzero_cols = set(np.flatnonzero(np.abs(base.ces_kw).sum(axis=0) > 0) + 1)
    assert nonzero_cols == {18, 22, 25, 33}
    assert base.ces_kw[:, 17].min() == approx(-66.20, abs=0.01)
    assert base.ces_kw[:, 17].max() == approx(94.15, abs=0.01)
    assert base.ces_kw[:, 32].max() == approx(360.64, abs=0.01)


def test_nw_facts(base):
    t7 = base.nw_sold_kw[6]
    sellers = np.flatnonzero(t7 > 1e-9)
    assert len(sellers) == 19
    assert t7.sum() == approx(137.10, abs=0.01)
    t39 = base.nw_sold_kw[38]
    assert list(np.flatnonzero(t39 > 1e-9) + 1) == [11]
    assert t39[10] == approx(7.75, abs=0.01)


def test_limits(base, minus30):
    assert base.p_limit_kw[0] == approx(3690)
    assert minus30.p_limit_kw[0] == approx(2583)
    assert np.array_equal(base.q_limit_kvar, minus30.q_limit_kvar)


def test_meter_flows(net, base):
    idx = [branch_index(net, f, t) for f, t in METER_BRANCHES]
    assert base.p_br_kw[6, idx] == approx([1934.5, 145.7, 494.3, 461.4, 606.9], abs=0.05)
    assert base.p_br_kw[38, idx] == approx([2718.1, 262.5, 671.3, 559.0, 872.2], abs=0.05)
