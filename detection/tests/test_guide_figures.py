import pandas as pd
from pytest import approx

import paths
from guide_figures import flow_gap, plot_flow_gap, plot_loading, plot_nr_vs_matpower

OBJ1 = paths.RESULTS / "obj1_validation"
OBJ2 = paths.RESULTS / "obj2_lindistflow_error"
PNG_MAGIC = b"\x89PNG"


def _is_png(path) -> bool:
    return path.exists() and path.read_bytes()[:4] == PNG_MAGIC


def test_flow_gap_is_ac_minus_lindistflow():
    gap = flow_gap(pd.read_csv(OBJ2 / "flow_error.csv"), "base", 39).set_index("to_bus")
    assert len(gap) == 32
    # Branch 1–2 carries the whole feeder's losses: 106.25 kW at interval 39.
    assert gap.loc[2, "gap_kw"] == approx(106.25, abs=0.01)
    assert (gap.gap_kw - gap.downstream_kw).abs().max() < 1e-4


def test_nr_vs_matpower_figure(tmp_path):
    out = tmp_path / "nr.png"
    plot_nr_vs_matpower(pd.read_csv(OBJ1 / "bus_validation.csv"),
                        pd.read_csv(OBJ1 / "branch_validation.csv"), out)
    assert _is_png(out)


def test_flow_gap_figure(tmp_path):
    out = tmp_path / "gap.png"
    plot_flow_gap(pd.read_csv(OBJ2 / "flow_error.csv"), "base", 39, out)
    assert _is_png(out)


def test_loading_figure(tmp_path):
    out = tmp_path / "loading.png"
    plot_loading(pd.read_csv(OBJ2 / "utilization.csv"), pd.read_csv(OBJ2 / "flow_error.csv"), out)
    assert _is_png(out)
