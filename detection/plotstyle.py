"""Shared figure style (dataviz skill, reference palette, light mode for the paper).

Runs and operators are categorical: slots 1 and 2 of the reference order (blue, orange).
The pseudo-measurement accuracy p is ordered, so it uses one blue ramp, light → dark, from step 250.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
SERIES = ("#2a78d6", "#eb6834")  # categorical slots 1, 2
RUN_COLOR = {"base": SERIES[0], "minus30": SERIES[1]}
RUN_LABEL = {"base": "Base", "minus30": "−30% P limits"}
OPERATOR_COLOR = {"loss_corrected": SERIES[0], "baseline": SERIES[1]}
OPERATOR_LABEL = {"loss_corrected": "LinDistFlow + L̂", "baseline": "LinDistFlow only"}
P_COLOR = {0.02: "#86b6ef", 0.05: "#3987e5", 0.10: "#1c5cab", 0.20: "#0d366b"}  # blue 250/400/550/700
# Feeder sections, so per-bus lines never join buses on different laterals.
FEEDER_SECTIONS = (range(1, 19), range(19, 23), range(23, 26), range(26, 34))
LINE_W = 1.5
MARKER = 4.5


def figure(ncols: int = 1, nrows: int = 1, width: float = 6.4, height: float = 3.6, **kw):
    fig, axes = plt.subplots(nrows, ncols, figsize=(width, height), facecolor=SURFACE, squeeze=False, **kw)
    for ax in axes.flat:
        ax.set_facecolor(SURFACE)
        ax.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(TEXT_2)
        ax.tick_params(colors=TEXT_2, labelsize=8)
        ax.xaxis.label.set_color(TEXT)
        ax.yaxis.label.set_color(TEXT)
        ax.title.set_color(TEXT)
    return fig, axes


def save(fig, path, tight: bool = True) -> None:
    if tight:
        fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor=SURFACE)
    plt.close(fig)
