"""Objective 3: the WLS estimator on an honest day (actual loads = Base schedule, 48 intervals), for
both operators, both meter setups and every pseudo-measurement accuracy, with calibration where the
honest day raises alarms (spec §7.4).

Writes `results/obj3_estimator/`: honest_J.csv, calibration.csv and honest_J.png.
"""
import pandas as pd

import paths
import plotstyle as ps
from network import load_network
from run_objective2 import solve_schedule
from schedules import load_schedule
from wls import ALPHA, METER_SETUPS, OPERATORS, PSEUDO_ACCURACY, all_calibrations, chi2_threshold

OUT = paths.RESULTS / "obj3_estimator"
SETUP_LABEL = {"substation": "1 meter (substation)", "five": "5 meters"}


def tables(cals) -> tuple[pd.DataFrame, pd.DataFrame]:
    honest, calib = [], []
    for (op, setup, p), cal in cals.items():
        thr = chi2_threshold(len(METER_SETUPS[setup]))
        for t in range(len(cal.j_before)):
            honest.append((op, setup, p, t + 1, ALPHA, thr, cal.j_before[t], cal.j_after[t]))
        for (f, to), e in zip(METER_SETUPS[setup], cal.e_kw):
            calib.append((op, setup, p, ALPHA, cal.needed, cal.alarms_before, cal.alarms_after, f, to, e))
    honest = pd.DataFrame(honest, columns=["operator", "setup", "p", "interval", "alpha", "threshold",
                                           "J_before", "J_after"])
    calib = pd.DataFrame(calib, columns=["operator", "setup", "p", "alpha", "needed", "alarms_before",
                                         "alarms_after", "meter_from", "meter_to", "e_kw"])
    return honest, calib


def plot_honest_j(honest: pd.DataFrame, path) -> None:
    fig, axes = ps.figure(ncols=2, nrows=2, width=8.0, height=5.6, sharex=True, sharey=True)
    for i, op in enumerate(OPERATORS):
        for j, setup in enumerate(METER_SETUPS):
            ax = axes[i, j]
            for p in PSEUDO_ACCURACY:
                d = honest[(honest.operator == op) & (honest.setup == setup) & (honest.p == p)]
                ax.plot(d.interval, d.J_before, color=ps.P_COLOR[p], lw=ps.LINE_W, label=f"p = {p:.0%}")
            thr = chi2_threshold(len(METER_SETUPS[setup]))
            ax.axhline(thr, color=ps.TEXT_2, lw=1, ls="--", label=f"χ² threshold (α = {ALPHA:.0%})")
            ax.set_yscale("log")
            ax.set_xlim(1, 48)
            ax.set_title(f"{ps.OPERATOR_LABEL[op]} · {SETUP_LABEL[setup]} · χ² limit {thr:.2f}",
                         fontsize=8.5, loc="left")
            if i == 1:
                ax.set_xlabel("Interval (30 min)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.supylabel("Honest-day J, before calibration", fontsize=9, color=ps.TEXT)
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, fontsize=7.5, labelcolor=ps.TEXT_2,
               title="pseudo-measurement accuracy", title_fontsize=7.5)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    ps.save(fig, path, tight=False)


def main() -> None:
    net = load_network()
    base = load_schedule("base")
    cals = all_calibrations(net, base, solve_schedule(net, base))
    honest, calib = tables(cals)
    OUT.mkdir(parents=True, exist_ok=True)
    honest.to_csv(OUT / "honest_J.csv", index=False)
    calib.to_csv(OUT / "calibration.csv", index=False)
    plot_honest_j(honest, OUT / "honest_J.png")
    summary = calib.groupby(["operator", "setup", "p"]).agg(
        needed=("needed", "first"), alarms_before=("alarms_before", "first"),
        alarms_after=("alarms_after", "first"), max_e_kw=("e_kw", "max"))
    print(summary.to_string())
    print(f"combinations needing calibration: {int(summary.needed.sum())} of {len(summary)}")
    print("max honest J, loss-corrected:", honest[honest.operator == "loss_corrected"].J_before.max())


if __name__ == "__main__":
    main()
