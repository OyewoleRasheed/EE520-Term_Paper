"""The operator's network model: LinDistFlow, exactly as the market uses it (spec §5.3), and the loss
estimate L̂ the loss-corrected operator adds back (spec §7.2).

LinDistFlow (Baran & Wu) drops the loss terms of DistFlow: each branch carries the sum of the net
loads below it, and v = V² drops by 2(rP + xQ) along it, with v₁ = 1.
"""
import numpy as np

from network import S_BASE_KW, Network


def _incidence(net: Network) -> np.ndarray:
    """(n_branch, n_bus) matrix with 1 where the bus is in D(b)."""
    A = np.zeros((len(net.to_bus), net.n_bus))
    for b, buses in enumerate(net.down_buses):
        A[b, buses - 1] = 1.0
    return A


def lindistflow(net: Network, p_kw, q_kvar):
    """Branch P (kW), Q (kVAr) and squared bus voltages for net loads of shape (n_bus,) or (T, n_bus)."""
    p_kw = np.asarray(p_kw, dtype=float)
    q_kvar = np.asarray(q_kvar, dtype=float)
    A = _incidence(net)
    p_br = p_kw @ A.T
    q_br = q_kvar @ A.T
    v2 = np.ones(p_kw.shape)
    for b in range(len(net.to_bus)):  # branches are topologically ordered: from-bus solved first
        f, t = net.from_bus[b] - 1, net.to_bus[b] - 1
        v2[..., t] = v2[..., f] - 2.0 * (net.r_pu[b] * p_br[..., b] + net.x_pu[b] * q_br[..., b]) / S_BASE_KW
    return p_br, q_br, v2


def loss_estimate_kw(net: Network, p_br_kw, q_br_kvar, v2) -> np.ndarray:
    """L̂_e = r_e (P_e² + Q_e²) / v_from(e), in pu, returned in kW; same leading shape as the flows."""
    p = np.asarray(p_br_kw, dtype=float) / S_BASE_KW
    q = np.asarray(q_br_kvar, dtype=float) / S_BASE_KW
    v_from = np.asarray(v2, dtype=float)[..., net.from_bus - 1]
    return net.r_pu * (p**2 + q**2) / v_from * S_BASE_KW
