"""Three extra figures for the results guide, drawn only from the committed CSVs (no solves):

- `results/obj1_validation/nr_vs_matpower.png`: our Newton–Raphson against the MATPOWER report,
  voltage at every bus and loss on every branch;
- `results/obj2_lindistflow_error/flow_gap_t39.png`: AC minus LinDistFlow sending-end P on every
  branch (Base, interval 39), next to the AC losses downstream of that branch;
- `results/obj2_lindistflow_error/loading_vs_market.png`: each branch-interval's AC loading against
  the market's own loading, Base and −30%, zoomed to loadings of 0.8 and above.

Run it after `run_objective1.py` and `run_objective2.py`.
"""
import pandas as pd

import paths
import plotstyle as ps

OBJ1 = paths.RESULTS / "obj1_validation"
OBJ2 = paths.RESULTS / "obj2_lindistflow_error"
OURS, REF = ps.SERIES  # our solver / AC (slot 1), the reference it is compared with (slot 2)


def flow_gap(flow: pd.DataFrame, run: str, t: int) -> pd.DataFrame:
    """Per branch: AC minus LinDistFlow sending-end P, and the AC losses downstream of the branch."""
    d = flow[(flow.run == run) & (flow.interval == t)]
    return pd.DataFrame({"to_bus": d.to_bus.to_numpy(), "gap_kw": (d.p_ac_kw - d.p_ldf_kw).to_numpy(),
                         "downstream_kw": d.downstream_ac_loss_kw.to_numpy()})


def _hollow(ax, x, y, label):
    ax.plot(x, y, ls="none", marker="o", ms=7, mfc="none", mec=REF, mew=1.2, label=label)


def plot_nr_vs_matpower(bus: pd.DataFrame, branch: pd.DataFrame, path) -> None:
    fig, axes = ps.figure(ncols=2, width=9.6)
    ax = axes[0, 0]
    v = bus.set_index("bus")
    for i, sec in enumerate(ps.FEEDER_SECTIONS):
        ax.plot(list(sec), v.vm.loc[list(sec)], color=OURS, lw=ps.LINE_W, marker="o", ms=ps.MARKER,
                label="Our Newton–Raphson" if i == 0 else None)
    _hollow(ax, v.index, v.vm_matpower, "MATPOWER report")
    ax.set_xlabel("Bus")
    ax.set_ylabel("|V| (pu)")
    ax.set_title("Voltage at every bus", fontsize=10, loc="left")
    ax.set_xlim(0.5, 33.5)
    ax.legend(frameon=False, fontsize=8, labelcolor=ps.TEXT_2)

    ax = axes[0, 1]
    ax.bar(branch.to_bus, branch.loss_mw * 1e3, width=0.6, color=OURS, label="Our Newton–Raphson")
    _hollow(ax, branch.to_bus, branch.loss_mw_matpower * 1e3, "MATPOWER report")
    ax.set_xlabel("Receiving bus of the branch")
    ax.set_ylabel("Branch loss (kW)")
    ax.set_title("Loss on every branch", fontsize=10, loc="left")
    ax.set_xlim(0.5, 33.5)
    ax.legend(frameon=False, fontsize=8, labelcolor=ps.TEXT_2)
    ps.save(fig, path)


def plot_flow_gap(flow: pd.DataFrame, run: str, t: int, path) -> None:
    g = flow_gap(flow, run, t)
    fig, axes = ps.figure()
    ax = axes[0, 0]
    ax.bar(g.to_bus, g.gap_kw, width=0.6, color=OURS, label="AC − LinDistFlow sending-end P")
    _hollow(ax, g.to_bus, g.downstream_kw, "AC losses downstream of the branch")
    top = g.set_index("to_bus").gap_kw.loc[2]
    ax.annotate("branch 1–2\n(substation meter)", (2.3, top * 0.97), xytext=(5, top * 0.85),
                fontsize=8, color=ps.TEXT_2, va="center",
                arrowprops={"arrowstyle": "->", "color": ps.TEXT_2, "lw": 0.8})
    ax.set_xlabel("Receiving bus of the branch")
    ax.set_ylabel("kW")
    label = ps.RUN_LABEL[run]
    ax.set_title(f"How much more P each branch carries in AC ({label}, interval {t})", fontsize=10, loc="left")
    ax.set_xlim(0.5, 33.5)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8, labelcolor=ps.TEXT_2, loc="upper right")
    ps.save(fig, path)


def plot_loading(util: pd.DataFrame, flow: pd.DataFrame, path) -> None:
    """Zoomed to loadings of 0.8 and above, where the market's limits bind."""
    names = flow[["run", "interval", "branch", "from_bus", "to_bus"]]
    util = util.merge(names, on=["run", "interval", "branch"], how="left")
    lo, hi = 0.8, 1.05
    fig, axes = ps.figure(ncols=2, width=9.6, sharex=True, sharey=True)
    for ax, run in zip(axes[0], ("base", "minus30")):
        d = util[util.run == run]
        over = d.ac_util > 1
        ax.plot([lo, hi], [lo, hi], color=ps.TEXT_2, lw=0.8, ls=":", label="AC = market")
        ax.axhline(1, color=ps.TEXT_2, lw=0.8, ls="--", label="branch limit")
        ax.plot(d.market_util[~over], d.ac_util[~over], ls="none", marker="o", ms=3.5, color=OURS,
                alpha=0.6, label="within the limit in AC")
        ax.plot(d.market_util[over], d.ac_util[over], ls="none", marker="o", ms=5, color=REF,
                label="over the limit in AC")
        ax.set_title(f"{ps.RUN_LABEL[run]}: {int(over.sum())} branch-intervals over the limit in AC",
                     fontsize=10, loc="left")
        ax.set_xlabel("Market (LinDistFlow) loading")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
    for _, r in util[(util.run == "base") & (util.market_util >= 0.999)].iterrows():
        axes[0, 0].annotate(f"branch {r.from_bus}–{r.to_bus}, interval {r.interval}:\n"
                            f"at its limit in the market, {r.ac_util:.3f} in AC",
                            (r.market_util, r.ac_util), xytext=(0.815, 0.975), fontsize=8, color=ps.TEXT_2, va="top",
                            arrowprops={"arrowstyle": "->", "color": ps.TEXT_2, "lw": 0.8})
    axes[0, 0].set_ylabel("AC loading")
    axes[0, 1].legend(frameon=False, fontsize=8, labelcolor=ps.TEXT_2, loc="lower right")
    ps.save(fig, path)


def main() -> None:
    plot_nr_vs_matpower(pd.read_csv(OBJ1 / "bus_validation.csv"), pd.read_csv(OBJ1 / "branch_validation.csv"),
                        OBJ1 / "nr_vs_matpower.png")
    plot_flow_gap(pd.read_csv(OBJ2 / "flow_error.csv"), "base", 39, OBJ2 / "flow_gap_t39.png")
    plot_loading(pd.read_csv(OBJ2 / "utilization.csv"), pd.read_csv(OBJ2 / "flow_error.csv"),
                 OBJ2 / "loading_vs_market.png")


if __name__ == "__main__":
    main()
