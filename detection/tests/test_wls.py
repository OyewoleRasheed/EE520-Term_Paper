import numpy as np
from pytest import approx

from lindistflow import loss_estimate_kw
from wls import (METER_SETUPS, OPERATORS, PSEUDO_ACCURACY, build_estimator, chi2_threshold)


def _consistent(est):
    return est.H[32:] @ est.z_pseudo + est.c[32:]


def test_chi2_thresholds():
    assert chi2_threshold(1) == approx(3.841, abs=1e-3)
    assert chi2_threshold(5) == approx(11.070, abs=1e-3)


def test_H_structure(net, base):
    est = build_estimator(net, base, 39, "five", 0.05, "loss_corrected")
    assert est.H.shape == (37, 32)
    assert np.array_equal(est.H[:32], np.eye(32))
    row = est.H[32 + 3]  # meter (6, 26), fourth in the "five" setup
    assert set(np.flatnonzero(row) + 2) == set(range(26, 34))
    assert est.threshold == approx(chi2_threshold(5))


def test_consistent_data_is_exact(net, base):
    for t in (7, 39):
        for setup in METER_SETUPS:
            for p in PSEUDO_ACCURACY:
                for op in OPERATORS:
                    est = build_estimator(net, base, t, setup, p, op)
                    x_hat, J = est.estimate(_consistent(est))
                    assert np.abs(x_hat - est.z_pseudo).max() < 1e-6
                    assert J < 1e-12


def test_gross_error_raises_alarm(net, base):
    for setup in METER_SETUPS:
        for p in PSEUDO_ACCURACY:
            for op in OPERATORS:
                est = build_estimator(net, base, 39, setup, p, op)
                z0 = _consistent(est)
                for i in range(len(est.meters)):
                    z = z0.copy()
                    z[i] += 1.0
                    k = est.estimate(z)[1]
                    e_star = np.sqrt(est.threshold / k)
                    z[i] = z0[i] + 2 * e_star
                    assert est.alarm(z), (setup, p, op, i)
                    z[i] = z0[i] + 0.5 * e_star
                    assert not est.alarm(z), (setup, p, op, i)


def test_pseudo_sigma_uses_abs_and_floor(net, base):
    u = base.u_kw[:, 1:]
    neg = np.argwhere(u < -1)
    small = np.argwhere(np.abs(u) < 1)
    assert len(neg) > 0 and len(small) > 0
    t, k = neg[0]
    est = build_estimator(net, base, int(t) + 1, "five", 0.05, "loss_corrected")
    assert est.sigma[k] == approx(0.05 * abs(u[t, k]))
    t, k = small[0]
    est = build_estimator(net, base, int(t) + 1, "five", 0.05, "loss_corrected")
    assert est.sigma[k] == approx(0.05 * 1.0)


def test_meter_sigma_and_offsets(net, base):
    lc = build_estimator(net, base, 39, "five", 0.05, "loss_corrected")
    lhat = loss_estimate_kw(net, base.p_br_kw[38], base.q_br_kvar[38], base.v2[38])
    assert lc.c[32] == approx(lhat.sum())
    assert np.all(lc.c[:32] == 0)
    h = lc.H[32] @ lc.z_pseudo + lc.c[32]
    assert lc.sigma[32] == approx(0.01 * abs(h))
    bl = build_estimator(net, base, 39, "five", 0.05, "baseline")
    assert np.all(bl.c == 0)


def test_widened_changes_meters_only(net, base):
    est = build_estimator(net, base, 39, "five", 0.05, "loss_corrected")
    e = np.arange(1.0, 6.0)
    w = est.widened(e)
    assert np.array_equal(w.sigma[:32], est.sigma[:32])
    assert w.sigma[32:] == approx(np.sqrt(est.sigma[32:] ** 2 + e**2))
