"""Newton–Raphson AC power flow in polar form, derived by hand (Saadat, Power System Analysis, §6.10).

Bus 1 is the slack bus (|V| = 1 pu, θ = 0). Every other bus is a PQ bus whose specified injection
is minus its load: P_i^sp = −P_load,i / S_base, Q_i^sp = −Q_load,i / S_base.

Power injections. With V_i = |V_i| e^{jθ_i}, Y_ik = G_ik + jB_ik and θ_ik = θ_i − θ_k, the complex
injection S_i = V_i Σ_k conj(Y_ik V_k) splits into

    P_i = Σ_k |V_i||V_k| (G_ik cos θ_ik + B_ik sin θ_ik)
    Q_i = Σ_k |V_i||V_k| (G_ik sin θ_ik − B_ik cos θ_ik)

Jacobian. Differentiating term by term; for k ≠ i only the k-th term depends on θ_k or |V_k|:

    ∂P_i/∂θ_k   =  |V_i||V_k| (G_ik sin θ_ik − B_ik cos θ_ik)
    ∂P_i/∂|V_k| =  |V_i|      (G_ik cos θ_ik + B_ik sin θ_ik)
    ∂Q_i/∂θ_k   = −|V_i||V_k| (G_ik cos θ_ik + B_ik sin θ_ik)
    ∂Q_i/∂|V_k| =  |V_i|      (G_ik sin θ_ik − B_ik cos θ_ik)

For k = i, every term of the sum depends on θ_i, and the k = i term is |V_i|² G_ii (P) or
−|V_i|² B_ii (Q); collecting the sums back into P_i and Q_i gives

    ∂P_i/∂θ_i   = −Q_i − B_ii |V_i|²
    ∂P_i/∂|V_i| =  P_i / |V_i| + G_ii |V_i|
    ∂Q_i/∂θ_i   =  P_i − G_ii |V_i|²
    ∂Q_i/∂|V_i| =  Q_i / |V_i| − B_ii |V_i|

Iteration. With x = [θ_2..θ_n, |V|_2..|V|_n] and the mismatch Δ = [P^sp − P(x); Q^sp − Q(x)] over
buses 2..n, each step solves J Δx = Δ and sets x ← x + Δx, until max |Δ| ≤ tol.

Branch flows (series impedance z, no shunts): I = (V_f − V_t)/z, S_from = V_f conj(I),
S_to = V_t conj(−I); the branch loss is S_from + S_to.
"""
from dataclasses import dataclass

import numpy as np

from network import S_BASE_KW, Network, ybus


@dataclass(frozen=True)
class ACResult:
    vm: np.ndarray  # (n_bus,) pu
    va: np.ndarray  # (n_bus,) rad
    p_from_kw: np.ndarray  # (n_branch,) power entering the branch at its from-bus
    q_from_kvar: np.ndarray
    p_to_kw: np.ndarray  # power entering the branch at its to-bus
    q_to_kvar: np.ndarray
    loss_kw: np.ndarray  # p_from + p_to
    loss_kvar: np.ndarray
    p_gen_kw: float  # slack injection
    q_gen_kvar: float
    iterations: int
    max_mismatch_pu: float


class NotConverged(RuntimeError):
    pass


def power_injections(Y: np.ndarray, vm: np.ndarray, va: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """P and Q injected at every bus, in pu."""
    V = vm * np.exp(1j * va)
    S = V * np.conj(Y @ V)
    return S.real, S.imag


def jacobian(Y: np.ndarray, vm: np.ndarray, va: np.ndarray) -> np.ndarray:
    """[[∂P/∂θ, ∂P/∂|V|], [∂Q/∂θ, ∂Q/∂|V|]] over buses 2..n (the slack row and column removed)."""
    G, B = Y.real, Y.imag
    th = va[:, None] - va[None, :]
    A = G * np.cos(th) + B * np.sin(th)
    C = G * np.sin(th) - B * np.cos(th)
    VV = vm[:, None] * vm[None, :]
    P, Q = power_injections(Y, vm, va)
    g, b = np.diag(G), np.diag(B)

    dP_dth = VV * C
    dP_dV = vm[:, None] * A
    dQ_dth = -VV * A
    dQ_dV = vm[:, None] * C
    d = np.diag_indices_from(Y)
    dP_dth[d] = -Q - b * vm**2
    dP_dV[d] = P / vm + g * vm
    dQ_dth[d] = P - g * vm**2
    dQ_dV[d] = Q / vm - b * vm

    s = slice(1, None)
    return np.block([[dP_dth[s, s], dP_dV[s, s]], [dQ_dth[s, s], dQ_dV[s, s]]])


def solve_acpf(net: Network, p_load_kw, q_load_kvar, *, tol: float = 1e-8, max_iter: int = 20,
               start: ACResult | None = None) -> ACResult:
    """Solve the AC power flow for the given bus loads (kW, kVAr; index i is bus i + 1)."""
    Y = ybus(net)
    n = net.n_bus
    p_sp = -np.asarray(p_load_kw, dtype=float)[1:] / S_BASE_KW
    q_sp = -np.asarray(q_load_kvar, dtype=float)[1:] / S_BASE_KW
    if start is None:
        vm, va = np.ones(n), np.zeros(n)
    else:
        vm, va = start.vm.copy(), start.va.copy()

    iterations = 0
    while True:
        P, Q = power_injections(Y, vm, va)
        mismatch = np.concatenate([p_sp - P[1:], q_sp - Q[1:]])
        worst = float(np.abs(mismatch).max())
        if worst <= tol:
            break
        if iterations == max_iter:
            raise NotConverged(f"max mismatch {worst:.3e} pu after {max_iter} iterations")
        dx = np.linalg.solve(jacobian(Y, vm, va), mismatch)
        va[1:] += dx[: n - 1]
        vm[1:] += dx[n - 1:]
        iterations += 1

    V = vm * np.exp(1j * va)
    f, t = net.from_bus - 1, net.to_bus - 1
    I = (V[f] - V[t]) / (net.r_pu + 1j * net.x_pu)
    s_from = V[f] * np.conj(I) * S_BASE_KW
    s_to = V[t] * np.conj(-I) * S_BASE_KW
    loss = s_from + s_to
    return ACResult(vm, va, s_from.real, s_from.imag, s_to.real, s_to.imag, loss.real, loss.imag,
                    float(P[0] * S_BASE_KW), float(Q[0] * S_BASE_KW), iterations, worst)
