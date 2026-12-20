import numpy as np
import pytest
from pytest import approx

from acpf import NotConverged, jacobian, power_injections, solve_acpf
from network import S_BASE_KW, nominal_loads, ybus


def test_jacobian_matches_finite_differences(net):
    Y = ybus(net)
    i = np.arange(33)
    vm = 1 - 0.002 * i
    va = -0.001 * i
    J = jacobian(Y, vm, va)
    n = 32
    assert J.shape == (2 * n, 2 * n)
    h = 1e-7
    J_num = np.zeros_like(J)
    for col in range(2 * n):
        bus = 1 + col % n
        dva = np.zeros(33)
        dvm = np.zeros(33)
        (dva if col < n else dvm)[bus] = h
        Pp, Qp = power_injections(Y, vm + dvm, va + dva)
        Pm, Qm = power_injections(Y, vm - dvm, va - dva)
        J_num[:, col] = np.concatenate([(Pp - Pm)[1:], (Qp - Qm)[1:]]) / (2 * h)
    assert np.abs(J - J_num).max() < 1e-5


def test_no_load_is_flat(net):
    ac = solve_acpf(net, np.zeros(33), np.zeros(33))
    assert np.all(ac.vm == 1)
    assert np.all(ac.va == 0)
    assert ac.iterations == 0
    assert np.all(ac.loss_kw == 0)


def test_two_bus_closed_form(two_bus):
    ac = solve_acpf(two_bus, np.array([0.0, 5000.0]), np.array([0.0, 2000.0]))
    V = ac.vm[1] * np.exp(1j * ac.va[1])
    z = 0.01 + 0.02j
    s = 0.5 + 0.2j
    assert V == approx(1 - z * np.conj(s / V), abs=1e-9)
    I = np.conj(s / V)
    assert ac.loss_kw[0] == approx(0.01 * abs(I) ** 2 * 1e4)


def test_export_reverses_flow(two_bus):
    ac = solve_acpf(two_bus, np.array([0.0, -300.0]), np.array([0.0, 0.0]))
    assert ac.p_from_kw[0] < 0
    assert ac.p_to_kw[0] > 0
    assert ac.loss_kw[0] > 0


def test_power_balance_nominal(net):
    P, Q = nominal_loads()
    ac = solve_acpf(net, P, Q)
    assert ac.max_mismatch_pu <= 1e-8
    # Spec §8: balance to 1e-6, read in pu (0.01 kW); the 1e-8 pu stopping rule allows ~1e-4 kW.
    assert abs(ac.p_gen_kw - P.sum() - ac.loss_kw.sum()) < 1e-6 * S_BASE_KW
    assert abs(ac.q_gen_kvar - Q.sum() - ac.loss_kvar.sum()) < 1e-6 * S_BASE_KW
    assert ac.loss_kw.sum() == approx(202.677, abs=1e-3)
    assert ac.vm.min() == approx(0.91309, abs=1e-5)
    assert ac.vm.argmin() == 17


def test_not_converged(net):
    P, Q = nominal_loads()
    with pytest.raises(NotConverged):
        solve_acpf(net, P, Q, max_iter=1)


def test_warm_start(net):
    P, Q = nominal_loads()
    base = solve_acpf(net, P, Q)
    P2 = P.copy()
    P2[17] += 10
    flat = solve_acpf(net, P2, Q)
    warm = solve_acpf(net, P2, Q, start=base)
    # Both stop at a 1e-8 pu mismatch, which leaves voltage differences of a few 1e-9 pu.
    assert np.abs(warm.vm - flat.vm).max() < 1e-7
    assert np.abs(warm.va - flat.va).max() < 1e-7
    assert warm.iterations < flat.iterations
