import numpy as np
from pytest import approx

from network import S_BASE_KW, Z_BASE_OHM, branch_index, nominal_loads, ybus


def test_bases():
    assert Z_BASE_OHM == approx(16.0276, abs=1e-4)
    assert S_BASE_KW == 10000


def test_branch_data(net):
    assert len(net.from_bus) == 32
    assert net.n_bus == 33
    assert (net.from_bus[0], net.to_bus[0]) == (1, 2)
    assert (net.from_bus[31], net.to_bus[31]) == (32, 33)
    assert net.r_pu[0] == approx(0.0922 / Z_BASE_OHM, rel=1e-12)
    assert net.x_pu[1] == approx(0.2511 / Z_BASE_OHM, rel=1e-12)


def test_downstream_sets(net):
    bi = lambda f, t: branch_index(net, f, t)
    assert set(net.down_buses[bi(1, 2)]) == set(range(2, 34))
    assert set(net.down_buses[bi(2, 19)]) == {19, 20, 21, 22}
    assert set(net.down_buses[bi(3, 23)]) == {23, 24, 25}
    assert set(net.down_buses[bi(6, 26)]) == set(range(26, 34))
    assert set(net.down_buses[bi(6, 7)]) == set(range(7, 19))
    assert list(net.down_branches[bi(17, 18)]) == [bi(17, 18)]
    assert len(net.down_branches[bi(1, 2)]) == 32


def test_ybus(net):
    Y = ybus(net)
    assert Y.shape == (33, 33)
    assert np.allclose(Y, Y.T)
    assert np.abs(Y.sum(axis=1)).max() < 1e-9
    assert Y[0, 1] == approx(-1 / (net.r_pu[0] + 1j * net.x_pu[0]))
    z = lambda f, t: net.r_pu[branch_index(net, f, t)] + 1j * net.x_pu[branch_index(net, f, t)]
    assert Y[1, 1] == approx(1 / z(1, 2) + 1 / z(2, 3) + 1 / z(2, 19))


def test_nominal_loads():
    P, Q = nominal_loads()
    assert len(P) == len(Q) == 33
    assert (P[1], Q[1]) == (100, 60)
    assert P[0] == Q[0] == 0
    assert P.sum() == approx(3715)
    assert Q.sum() == approx(2300)
