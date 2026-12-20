import numpy as np
import pytest
from pytest import approx

from lindistflow import lindistflow, loss_estimate_kw
from network import make_network


@pytest.mark.parametrize("run", ["base", "minus30"])
def test_reproduces_market(net, run, request):
    sched = request.getfixturevalue(run)
    p_br, q_br, v2 = lindistflow(net, sched.p_kw, sched.q_kvar)
    assert np.abs(p_br - sched.p_br_kw).max() < 1e-6
    assert np.abs(q_br - sched.q_br_kvar).max() < 1e-6
    assert np.abs(v2 - sched.v2).max() < 1e-6


def test_loss_estimate_two_bus():
    net = make_network([1], [2], [0.01], [0.02])
    lhat = loss_estimate_kw(net, np.array([3000.0]), np.array([1000.0]), np.array([0.98, 0.95]))
    assert lhat[0] == approx(0.01 * (0.3**2 + 0.1**2) / 0.98 * 1e4)


def test_loss_estimate_values(net, base):
    lhat = loss_estimate_kw(net, base.p_br_kw, base.q_br_kvar, base.v2)
    assert lhat.shape == (48, 32)
    assert lhat[38].sum() == approx(99.99, abs=0.01)
    assert lhat[6].sum() == approx(52.86, abs=0.01)
