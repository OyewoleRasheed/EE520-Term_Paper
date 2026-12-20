"""Objective 2: the error of the operator's LinDistFlow on the market's cleared schedules, measured
against the AC power flow (Base and the −30% branch-limit run, 48 intervals each).

Writes `results/obj2_lindistflow_error/`: voltage_error, flow_error, losses, hidden_violations,
utilization and summary CSVs, plus two figures.
"""
import numpy as np
import pandas as pd

import paths
import plotstyle as ps
from acpf import ACResult, solve_acpf
from lindistflow import loss_estimate_kw
from network import Network, load_network
from schedules import Schedule, load_schedule

OUT = paths.RESULTS / "obj2_lindistflow_error"
DT_H = 0.5
STUDY_RUNS = ("base", "minus30")


def solve_schedule(net: Network, sched: Schedule) -> list[ACResult]:
    """One flat-start AC solve per interval, on the scheduled net loads."""
    return [solve_acpf(net, sched.p_kw[t], sched.q_kvar[t]) for t in range(sched.p_kw.shape[0])]


def hidden_violations(p_ac_kw, q_ac_kvar, p_ldf_kw, q_ldf_kvar, p_limit_kw, q_limit_kvar,
                      margin: float = 0.01) -> pd.DataFrame:
    """Branch-limit violations the AC flow shows and LinDistFlow hides, for one interval.

    A violation is |AC flow| above its limit by more than `margin` (the market leaves some flows
    exactly at their limit) while |LinDistFlow flow| is within its limit (to 1e-6)."""
    rows = []
    for kind, ac, ldf, lim in (("P", p_ac_kw, p_ldf_kw, p_limit_kw), ("Q", q_ac_kvar, q_ldf_kvar, q_limit_kvar)):
        ac, ldf, lim = (np.asarray(a, dtype=float) for a in (ac, ldf, lim))
        hit = (np.abs(ac) > lim + margin) & (np.abs(ldf) <= lim + 1e-6)
        for b in np.flatnonzero(hit):
            rows.append((int(b), kind, ac[b], ldf[b], lim[b], 100 * (abs(ac[b]) - lim[b]) / lim[b]))
    return pd.DataFrame(rows, columns=["branch", "kind", "ac_value", "ldf_value", "limit", "overshoot_pct"])


def analyse_run(net: Network, sched: Schedule, ac: list[ACResult]) -> dict[str, pd.DataFrame]:
    run = sched.run
    n_t, n_bus = sched.p_kw.shape
    vm_ldf = np.sqrt(sched.v2)
    vm_ac = np.array([a.vm for a in ac])
    p_ac = np.array([a.p_from_kw for a in ac])
    q_ac = np.array([a.q_from_kvar for a in ac])
    loss = np.array([a.loss_kw for a in ac])
    lhat = loss_estimate_kw(net, sched.p_br_kw, sched.q_br_kvar, sched.v2)
    intervals = np.arange(1, n_t + 1)
    n_br = len(net.to_bus)

    verr = vm_ldf - vm_ac
    voltage = pd.DataFrame({
        "run": run, "interval": np.repeat(intervals, n_bus), "bus": np.tile(np.arange(1, n_bus + 1), n_t),
        "vm_ldf": vm_ldf.ravel(), "vm_ac": vm_ac.ravel(), "error_pu": verr.ravel()})

    down_loss = np.stack([loss[:, list(net.down_branches[b])].sum(axis=1) for b in range(n_br)], axis=1)
    rep = lambda a: np.tile(a, n_t)
    flow = pd.DataFrame({
        "run": run, "interval": np.repeat(intervals, n_br), "branch": rep(np.arange(n_br)),
        "from_bus": rep(net.from_bus), "to_bus": rep(net.to_bus),
        "p_ldf_kw": sched.p_br_kw.ravel(), "p_ac_kw": p_ac.ravel(),
        "q_ldf_kvar": sched.q_br_kvar.ravel(), "q_ac_kvar": q_ac.ravel(),
        "downstream_ac_loss_kw": down_loss.ravel()})

    losses = pd.DataFrame({"run": run, "interval": intervals, "ac_loss_kw": loss.sum(axis=1),
                           "ac_loss_kvar": np.array([a.loss_kvar.sum() for a in ac]),
                           "lhat_kw": lhat.sum(axis=1)})

    hv = []
    for t in range(n_t):
        df = hidden_violations(p_ac[t], q_ac[t], sched.p_br_kw[t], sched.q_br_kvar[t],
                               sched.p_limit_kw, sched.q_limit_kvar)
        df.insert(0, "interval", t + 1)
        hv.append(df)
    hv = pd.concat(hv, ignore_index=True)
    hv.insert(0, "run", run)
    br = hv.branch.to_numpy(dtype=int)
    hv.insert(3, "from_bus", net.from_bus[br])
    hv.insert(4, "to_bus", net.to_bus[br])

    util = pd.DataFrame({"run": run, "interval": np.repeat(intervals, n_br), "branch": rep(np.arange(n_br)),
                         "market_util": sched.congestion.ravel(),
                         "ac_util": (np.abs(p_ac) / sched.p_limit_kw).ravel()})

    off_slack = verr[:, 1:]
    summary = pd.DataFrame([
        ("max_voltage_error_pu", np.abs(off_slack).max()),
        ("mean_voltage_error_pu", np.abs(off_slack).mean()),
        ("n_optimistic", int((off_slack > 0).sum())),
        ("n_pessimistic", int((off_slack < 0).sum())),
        ("day_ac_loss_kwh", loss.sum() * DT_H),
        ("day_lhat_kwh", lhat.sum() * DT_H),
        ("n_hidden_violations", len(hv)),
        ("worst_overshoot_pct", hv.overshoot_pct.max() if len(hv) else 0.0),
        ("n_vm_below_0_9", int((vm_ac < 0.9).sum())),
        ("n_solves", len(ac)),
        ("max_mismatch_pu", max(a.max_mismatch_pu for a in ac)),
    ], columns=["metric", "value"])
    summary.insert(0, "run", run)
    return {"voltage_error": voltage, "flow_error": flow, "losses": losses,
            "hidden_violations": hv, "utilization": util, "summary": summary}


def plot_voltage_error(voltage: pd.DataFrame, t: int, path) -> None:
    fig, axes = ps.figure()
    ax = axes[0, 0]
    for run in STUDY_RUNS:
        d = voltage[(voltage.run == run) & (voltage.interval == t)].set_index("bus").error_pu * 1e3
        for i, sec in enumerate(ps.FEEDER_SECTIONS):
            ax.plot(list(sec), d.loc[list(sec)], color=ps.RUN_COLOR[run], lw=ps.LINE_W, marker="o",
                    ms=ps.MARKER, label=ps.RUN_LABEL[run] if i == 0 else None)
    ax.set_xlabel("Bus")
    ax.set_ylabel("LinDistFlow − AC |V| (10⁻³ pu)")
    ax.set_title(f"LinDistFlow voltage error at interval {t}", fontsize=10, loc="left")
    ax.set_xlim(0.5, 33.5)
    ax.legend(frameon=False, fontsize=8, labelcolor=ps.TEXT_2)
    ps.save(fig, path)


def plot_losses(losses: pd.DataFrame, path) -> None:
    fig, axes = ps.figure()
    ax = axes[0, 0]
    for run in STUDY_RUNS:
        d = losses[losses.run == run]
        ax.plot(d.interval, d.ac_loss_kw, color=ps.RUN_COLOR[run], lw=ps.LINE_W, label=ps.RUN_LABEL[run])
    ax.set_xlabel("Interval (30 min)")
    ax.set_ylabel("AC losses (kW)")
    ax.set_title("AC losses per interval (LinDistFlow assumes none)", fontsize=10, loc="left")
    ax.set_xlim(1, 48)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8, labelcolor=ps.TEXT_2)
    ps.save(fig, path)


def main() -> None:
    net = load_network()
    tables: dict[str, list[pd.DataFrame]] = {}
    for run in STUDY_RUNS:
        sched = load_schedule(run)
        for name, df in analyse_run(net, sched, solve_schedule(net, sched)).items():
            tables.setdefault(name, []).append(df)
    OUT.mkdir(parents=True, exist_ok=True)
    merged = {name: pd.concat(dfs, ignore_index=True) for name, dfs in tables.items()}
    for name, df in merged.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
    plot_voltage_error(merged["voltage_error"], 39, OUT / "voltage_error_t39.png")
    plot_losses(merged["losses"], OUT / "ac_losses_per_interval.png")
    print(merged["summary"].pivot(index="metric", columns="run", values="value").to_string())


if __name__ == "__main__":
    main()
