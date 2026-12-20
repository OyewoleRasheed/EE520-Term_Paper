"""Objective 4: the smallest false nW claim the estimator detects, by bus, interval, meter setup,
pseudo-measurement accuracy and operator (spec §8).

Scenario 1: one claim moved bus by bus (buses 2–33 × intervals 7 and 39 × 2 setups × 4 accuracies ×
2 operators = 1,024 thresholds), with approach B's closed form beside each. Scenario 2: groups of
sellers failing together at interval 7 (7 groups × 16 = 112). Scenario 3: scenario 1 at night
against peak. Every threshold is a deterministic best case for the operator: no meter noise.

Writes `results/obj4_detectability/`.
"""
import math
import time

import numpy as np
import pandas as pd

import paths
import plotstyle as style
from claims import (SCAN_FACTOR, SCAN_KW, SCENARIO1_INTERVALS, SCENARIO2_GROUPS, SCENARIO2_INTERVAL,
                    ClaimModel, closed_form_claim_kw, group_buses, smallest_claim_kw, smallest_group_factor)
from network import load_network
from run_objective2 import solve_schedule
from schedules import load_schedule
from wls import ALPHA, METER_SETUPS, OPERATORS, PSEUDO_ACCURACY, all_calibrations, build_estimator

OUT = paths.RESULTS / "obj4_detectability"
SETUP_LABEL = {"substation": "1 meter (substation)", "five": "5 meters"}
SHORT_OPERATOR = {"loss_corrected": "with L̂", "baseline": "without L̂"}
# The operator figure uses p = 2%, where both baseline setups are calibrated, so the gap between the
# operators is the room the missing losses give; every p is in the CSVs, with each row's calibration state.
OPERATOR_FIGURE_P = 0.02


def _estimator(net, sched, calibs, t, setup, p, op):
    return build_estimator(net, sched, t, setup, p, op).widened(calibs[(op, setup, p)].e_kw)


def _status(c_star: float, sold: float) -> str:
    if sold <= 1e-9:
        return "no_sale"
    return "caught" if c_star <= sold else "hidden"


def scenario1(net, sched, ac, calibs, *, intervals=SCENARIO1_INTERVALS, buses=range(2, 34),
              setups=tuple(METER_SETUPS), ps=PSEUDO_ACCURACY, operators=OPERATORS, scan=SCAN_KW,
              models: dict | None = None) -> pd.DataFrame:
    rows = []
    for t in intervals:
        model = ClaimModel(net, sched, t, ac[t - 1])
        if models is not None:
            models[("s1", t)] = model
        for setup in setups:
            for p in ps:
                for op in operators:
                    est = _estimator(net, sched, calibs, t, setup, p, op)
                    honest = ac[t - 1].p_from_kw[list(est.meters)]
                    calibrated, j_honest = calibs[(op, setup, p)].needed, est.estimate(honest)[1]
                    for bus in buses:
                        c_star = smallest_claim_kw(model.readings_kw, est, bus, scan)
                        c_b = closed_form_claim_kw(est, honest, net, bus)
                        sold = float(sched.nw_sold_kw[t - 1, bus - 1])
                        rows.append((t, bus, bus - 1, setup, p, op, ALPHA, est.threshold, calibrated, j_honest,
                                     c_star, c_b, sold, _status(c_star, sold)))
    return pd.DataFrame(rows, columns=["interval", "bus", "user", "setup", "p", "operator", "alpha", "threshold",
                                       "calibrated", "j_honest", "c_star_kw", "c_closed_form_kw", "nw_sold_kw",
                                       "status"])


def scenario2(net, sched, ac, calibs, *, t=SCENARIO2_INTERVAL, groups=SCENARIO2_GROUPS,
              setups=tuple(METER_SETUPS), ps=PSEUDO_ACCURACY, operators=OPERATORS, scan=SCAN_FACTOR,
              models: dict | None = None) -> pd.DataFrame:
    model = ClaimModel(net, sched, t, ac[t - 1])
    if models is not None:
        models[("s2", t)] = model
    sold_t = sched.nw_sold_kw[t - 1]
    rows = []
    for name, spec in groups.items():
        buses = group_buses(name, sched, t) if spec is None else tuple(spec)
        total = float(sold_t[np.array(buses) - 1].sum())
        for setup in setups:
            for p in ps:
                for op in operators:
                    est = _estimator(net, sched, calibs, t, setup, p, op)
                    j_honest = est.estimate(ac[t - 1].p_from_kw[list(est.meters)])[1]
                    f = smallest_group_factor(model.readings_kw, est, buses, sold_t, scan)
                    rows.append((name, " ".join(map(str, buses)), t, setup, p, op, ALPHA, est.threshold,
                                 calibs[(op, setup, p)].needed, j_honest, total, f,
                                 f * total if math.isfinite(f) else math.inf))
    return pd.DataFrame(rows, columns=["group", "buses", "interval", "setup", "p", "operator", "alpha",
                                       "threshold", "calibrated", "j_honest", "nw_sold_kw", "f_star", "f_star_kw"])


def scenario3(s1: pd.DataFrame) -> pd.DataFrame:
    """Scenario 1 at night (interval 7) and at the evening peak (interval 39), side by side."""
    wide = s1.pivot_table(index=["bus", "setup", "p", "operator", "alpha"], columns="interval",
                          values=["c_star_kw", "nw_sold_kw"])
    wide.columns = [f"{v}_t{t}" for v, t in wide.columns]
    return wide.reset_index()


def _capped(values: pd.Series, cap: float) -> tuple[np.ndarray, np.ndarray]:
    v = values.to_numpy(dtype=float)
    over = ~np.isfinite(v)
    return np.where(over, cap, v), over


def plot_detectability(s1: pd.DataFrame, path, operator: str = "loss_corrected", cap: float = 500.0) -> None:
    """c* per bus against the nW each bus sold; panels setup × interval, a line per p. Claims not
    detected up to the scan limit are drawn as triangles at the top, labelled '> 500 kW'."""
    d = s1[s1.operator == operator]
    setups = [s for s in METER_SETUPS if s in set(d.setup)]
    intervals = sorted(set(d.interval))
    fig, axes = style.figure(ncols=len(intervals), nrows=len(setups), width=4.2 * len(intervals) + 0.6,
                          height=2.9 * len(setups) + 0.7, sharex=True, sharey=True)
    top = cap * 1.6
    for i, setup in enumerate(setups):
        for j, t in enumerate(intervals):
            ax = axes[i, j]
            dd = d[(d.setup == setup) & (d.interval == t)]
            for p in [p for p in style.P_COLOR if p in set(dd.p)]:
                g = dd[dd.p == p].set_index("bus").sort_index()
                y, over = _capped(g.c_star_kw, top)
                s = pd.Series(y, index=g.index)
                for k, sec in enumerate(style.FEEDER_SECTIONS):
                    sec = [b for b in sec if b in s.index and not over[list(s.index).index(b)]]
                    ax.plot(sec, s.loc[sec], color=style.P_COLOR[p], lw=style.LINE_W, marker="o", ms=3,
                            label=f"c*, p = {p:.0%}" if k == 0 else None)
                if over.any():
                    ax.plot(s.index[over], y[over], ls="none", marker="^", ms=5, color=style.P_COLOR[p])
            sold = dd.drop_duplicates("bus").set_index("bus").nw_sold_kw
            sold = sold[sold > 1e-9]
            ax.plot(sold.index, sold.values, ls="none", marker="_", ms=10, mew=2, color=style.TEXT,
                    label="nW sold")
            ax.axhline(cap, color=style.GRID, lw=0.8)
            ax.annotate("> 500 kW (▲)", (33.5, top), ha="right", va="bottom", fontsize=7, color=style.TEXT_2)
            ax.set_yscale("log")
            ax.set_ylim(0.5, top * 1.25)
            ax.set_xlim(1.5, 33.5)
            ax.set_title(f"Interval {t} · {SETUP_LABEL[setup]}", fontsize=9, loc="left")
            if i == len(setups) - 1:
                ax.set_xlabel("Bus of the false claim")
    fig.supylabel("Smallest detected claim c* (kW)", fontsize=9, color=style.TEXT)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False, fontsize=7.5,
               labelcolor=style.TEXT_2)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    style.save(fig, path, tight=False)


def calibration_note(s1: pd.DataFrame, setup: str, t: int, p: float) -> str:
    """Each operator's honest-day state for one panel: calibrated, or its honest J against the threshold."""
    parts = []
    for op in OPERATORS:
        g = s1[(s1.setup == setup) & (s1.interval == t) & (s1.p == p) & (s1.operator == op)]
        if g.empty:
            continue
        r = g.iloc[0]
        state = "calibrated" if r.calibrated else f"honest J {r.j_honest:.2f} of {r.threshold:.2f}"
        parts.append(f"{SHORT_OPERATOR[op]}: {state}")
    return " · ".join(parts)


def plot_operator_comparison(s1: pd.DataFrame, path, p: float = OPERATOR_FIGURE_P, cap: float = 500.0) -> None:
    """c* per bus with and without the loss estimate L̂, at one accuracy p; panels setup × interval."""
    d = s1[s1.p == p]
    setups = [s for s in METER_SETUPS if s in set(d.setup)]
    intervals = sorted(set(d.interval))
    fig, axes = style.figure(ncols=len(intervals), nrows=len(setups), width=4.2 * len(intervals) + 0.6,
                          height=2.9 * len(setups) + 0.7, sharex=True, sharey=True)
    top = cap * 1.6
    for i, setup in enumerate(setups):
        for j, t in enumerate(intervals):
            ax = axes[i, j]
            for op in OPERATORS:
                g = d[(d.setup == setup) & (d.interval == t) & (d.operator == op)].set_index("bus").sort_index()
                if g.empty:
                    continue
                y, over = _capped(g.c_star_kw, top)
                s = pd.Series(y, index=g.index)
                for k, sec in enumerate(style.FEEDER_SECTIONS):
                    sec = [b for b in sec if b in s.index and not over[list(s.index).index(b)]]
                    ax.plot(sec, s.loc[sec], color=style.OPERATOR_COLOR[op], lw=style.LINE_W, marker="o", ms=3,
                            label=style.OPERATOR_LABEL[op] if k == 0 else None)
                if over.any():
                    ax.plot(s.index[over], y[over], ls="none", marker="^", ms=5, color=style.OPERATOR_COLOR[op])
            ax.axhline(cap, color=style.GRID, lw=0.8)
            ax.annotate("> 500 kW (▲)", (33.5, top), ha="right", va="bottom", fontsize=7, color=style.TEXT_2)
            ax.set_yscale("log")
            ax.set_ylim(0.5, top * 1.25)
            ax.set_xlim(1.5, 33.5)
            ax.set_title(f"Interval {t} · {SETUP_LABEL[setup]} · p = {p:.0%}\n{calibration_note(d, setup, t, p)}",
                         fontsize=8, loc="left")
            if i == len(setups) - 1:
                ax.set_xlabel("Bus of the false claim")
    fig.supylabel("Smallest detected claim c* (kW)", fontsize=9, color=style.TEXT)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), frameon=False, fontsize=7.5,
               labelcolor=style.TEXT_2)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    style.save(fig, path, tight=False)


def scenario2_markdown(s2: pd.DataFrame) -> str:
    """f* (and f*·nW in kW) per group, operator and setup, one column per accuracy p."""
    fmt = lambda r: "> 10" if not math.isfinite(r.f_star) else f"{r.f_star:.2f} ({r.f_star_kw:.1f} kW)"
    ps_ = sorted(set(s2.p))
    lines = ["| Group | Buses | nW sold (kW) | Operator | Setup | " + " | ".join(f"p = {p:.0%}" for p in ps_) + " |",
             "|---|---|---|---|---|" + "---|" * len(ps_)]
    for (group, op, setup), g in s2.groupby(["group", "operator", "setup"], sort=False):
        g = g.set_index("p")
        first = g.iloc[0]
        cells = " | ".join(fmt(g.loc[p]) for p in ps_)
        lines.append(f"| {group} | {first.buses} | {first.nw_sold_kw:.1f} | {style.OPERATOR_LABEL[op]} | "
                     f"{SETUP_LABEL[setup]} | {cells} |")
    note = ("\nf* is the smallest factor of each seller's nW sold at which the group's false claims raise the "
            f"alarm (α = {ALPHA:.0%}); f* > 1 means the whole group can fail to deliver undetected. "
            "Deterministic best case for the operator: no meter noise.\n")
    return "\n".join(lines) + "\n" + note


def main() -> None:
    start = time.perf_counter()
    net = load_network()
    base = load_schedule("base")
    ac = solve_schedule(net, base)
    calibs = all_calibrations(net, base, ac)
    models: dict = {}
    s1 = scenario1(net, base, ac, calibs, models=models)
    s2 = scenario2(net, base, ac, calibs, models=models)
    s3 = scenario3(s1)
    OUT.mkdir(parents=True, exist_ok=True)
    s1.to_csv(OUT / "scenario1_thresholds.csv", index=False)
    s2.to_csv(OUT / "scenario2_groups.csv", index=False)
    s3.to_csv(OUT / "scenario3_night_vs_peak.csv", index=False)
    (OUT / "scenario2_table.md").write_text(scenario2_markdown(s2))
    plot_detectability(s1, OUT / "detectability_map.png")
    plot_operator_comparison(s1, OUT / "operator_comparison.png")
    info = pd.DataFrame([("n_thresholds", len(s1)), ("n_group_results", len(s2)),
                         ("n_ac_solves", sum(m.solves for m in models.values())),
                         ("max_mismatch_pu", max(m.max_mismatch_pu for m in models.values())),
                         ("max_balance_kw", max(m.max_balance_kw for m in models.values())),
                         ("wall_time_s", round(time.perf_counter() - start, 1))], columns=["metric", "value"])
    info.to_csv(OUT / "run_info.csv", index=False)
    print(info.to_string(index=False))
    print(s1.groupby(["interval", "operator", "setup", "p"]).status.value_counts().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
