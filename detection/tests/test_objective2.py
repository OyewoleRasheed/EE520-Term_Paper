import numpy as np
from pytest import approx

from network import S_BASE_KW, branch_index
from run_objective2 import hidden_violations


def _hv(p_ac, p_ldf, q_ac=0.0, q_ldf=0.0):
    a = lambda x: np.array([x], dtype=float)
    return hidden_violations(a(p_ac), a(q_ac), a(p_ldf), a(q_ldf), a(100.0), a(50.0))


def test_hidden_violation_rule():
    assert len(_hv(100.005, 100.0)) == 0
    one = _hv(100.02, 100.0)
    assert len(one) == 1
    assert one.iloc[0].kind == "P"
    assert one.iloc[0].overshoot_pct == approx(0.02)
    assert len(_hv(100.02, 100.5)) == 0
    assert len(_hv(-100.02, -100.0)) == 1
    q = _hv(10.0, 10.0, q_ac=50.02, q_ldf=50.0)
    assert len(q) == 1 and q.iloc[0].kind == "Q"


def test_self_check_every_point(base, minus30, base_ac, minus30_ac):
    for sched, acs in ((base, base_ac), (minus30, minus30_ac)):
        assert len(acs) == 48
        for t, ac in enumerate(acs):
            assert ac.max_mismatch_pu <= 1e-8
            # Ruling (Task 2): the balance bound is 1e-6 pu.
            assert abs(ac.p_gen_kw - sched.p_kw[t].sum() - ac.loss_kw.sum()) < 1e-6 * S_BASE_KW


def test_known_losses(base_ac, minus30_ac):
    assert base_ac[38].loss_kw.sum() == approx(106.25, abs=0.01)
    assert base_ac[6].loss_kw.sum() == approx(55.21, abs=0.01)
    assert minus30_ac[38].loss_kw.sum() == approx(99.53, abs=0.01)


def test_reverse_flow_sign_matches_lindistflow(net, base, base_ac):
    b = branch_index(net, 32, 33)
    assert base.p_br_kw[0, b] < 0
    assert base_ac[0].p_from_kw[b] < 0
