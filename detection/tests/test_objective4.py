import math

import numpy as np
import pytest
from pytest import approx

from run_objective4 import plot_detectability, scenario1, scenario2
from wls import all_calibrations

SUBSET = dict(setups=("five",), ps=(0.05,), operators=("loss_corrected",))


@pytest.fixture(scope="module")
def cals(net, base, base_ac):
    return all_calibrations(net, base, base_ac)


def test_scenario1_subset(net, base, base_ac, cals):
    df = scenario1(net, base, base_ac, cals, intervals=(39,), buses=(11, 18), **SUBSET)
    assert len(df) == 2
    assert (df.c_star_kw > 0).all()
    row11 = df.set_index("bus").loc[11]
    assert row11.nw_sold_kw == approx(7.75, abs=0.01)
    assert row11.status in ("caught", "hidden")
    assert df.set_index("bus").loc[18].status == "no_sale"


def test_inf_threshold_written_and_plotted(net, base, base_ac, cals, tmp_path):
    df = scenario1(net, base, base_ac, cals, intervals=(39,), buses=(11, 18), **SUBSET,
                   scan={"step": 0.1, "hi": 0.2, "tol": 0.01})
    assert np.isinf(df.c_star_kw).all()
    assert not (df.status == "caught").any()
    path = tmp_path / "s1.csv"
    df.to_csv(path, index=False)
    assert "inf" in path.read_text()
    png = tmp_path / "m.png"
    plot_detectability(df, png)
    assert png.stat().st_size > 0


def test_scenario2_subset(net, base, base_ac, cals):
    df = scenario2(net, base, base_ac, cals, groups={"pair_same_lateral": (21, 22)}, **SUBSET)
    assert len(df) == 1
    row = df.iloc[0]
    assert row.nw_sold_kw == approx(18.20, abs=0.05)
    if math.isfinite(row.f_star):
        assert row.f_star_kw == approx(row.f_star * row.nw_sold_kw)
    else:
        assert math.isinf(row.f_star_kw)


def test_scenario1_reports_calibration(net, base, base_ac, cals):
    df = scenario1(net, base, base_ac, cals, intervals=(39,), buses=(11,), setups=("five", "substation"),
                   ps=(0.02, 0.05), operators=("baseline",))
    r = df.set_index(["setup", "p"])
    assert not r.loc[("five", 0.05)].calibrated
    assert r.loc[("five", 0.05)].j_honest == approx(8.59, abs=0.01)
    assert r.loc[("five", 0.05)].threshold == approx(11.07, abs=0.01)
    assert r.loc[("substation", 0.02)].calibrated
    assert (df.j_honest < df.threshold).all()


def test_scenario2_reports_calibration(net, base, base_ac, cals):
    df = scenario2(net, base, base_ac, cals, groups={"pair_same_lateral": (21, 22)}, **SUBSET)
    assert {"calibrated", "j_honest", "threshold"} <= set(df.columns)


def test_scenario3_keeps_alpha(net, base, base_ac, cals):
    from run_objective4 import scenario3
    s1 = scenario1(net, base, base_ac, cals, buses=(11,), **SUBSET)
    s3 = scenario3(s1)
    assert (s3.alpha == 0.05).all()


def test_operator_figure_states_calibration(net, base, base_ac, cals, tmp_path):
    from run_objective4 import OPERATOR_FIGURE_P, calibration_note, plot_operator_comparison
    assert OPERATOR_FIGURE_P == 0.02
    df = scenario1(net, base, base_ac, cals, intervals=(39,), buses=(11, 18), setups=("five", "substation"),
                   ps=(0.02, 0.05), operators=("loss_corrected", "baseline"))
    assert "honest J 8.59 of 11.07" in calibration_note(df, "five", 39, 0.05)
    assert "calibrated" in calibration_note(df, "substation", 39, 0.02)
    df.loc[df.bus == 18, "c_star_kw"] = math.inf
    png = tmp_path / "op.png"
    plot_operator_comparison(df, png)
    assert png.stat().st_size > 0


def test_claim_model_self_check(net, base, base_ac):
    from claims import ClaimModel
    from network import S_BASE_KW
    model = ClaimModel(net, base, 39, base_ac[38])
    extra = np.zeros(33)
    for kw in (5.0, 50.0, 500.0):
        extra[17] = kw
        model.readings_kw(extra)
    assert 0 < model.max_mismatch_pu <= 1e-8
    assert model.max_balance_kw < 1e-6 * S_BASE_KW
