"""Acceptance checks for the submitted research tables."""
import pandas as pd
import numpy as np

from project.paths import ROOT

OUTPUT = ROOT / "results/extension"


def test_dynamic_sdf_overlap_and_holdouts():
    folder = OUTPUT / "dynamic_sdf"
    panels = [pd.read_csv(folder / name / "aligned_panel.csv").set_index("return_month")
              for name in ("paper", "extended")]
    assets = ["P1", "P2", "P3", "P4", "Q1", "Q2", "Q3", "Q4", "Q5",
              "Agriculture", "Livestock", "Metal", "AVG", "CARRY", "CMOM", "VIX"]
    assert list(map(len, panels)) == [251, 421]
    np.testing.assert_array_equal(panels[0][assets], panels[1].loc[panels[0].index, assets])
    for name, expected in [("paper", [65.60, 62.93]), ("extended", [40.08, 44.38])]:
        rows = pd.read_csv(folder / name / "model_comparison.csv")
        row = rows.query("step == 'one_step_identity' and sample == 'holdout' and state == 'all'")
        np.testing.assert_allclose(row[["rmse_bps_constant", "rmse_bps_dynamic"]].iloc[0],
                                   expected, atol=.005, rtol=0)
        wald = pd.read_csv(folder / name / "hac_sensitivity.csv")
        joint = wald.query("nw_lags == 3 and state == 'all'")
        assert len(joint) == 2 and (joint.b1_joint_pvalue_approx > .05).all()


def test_h4_saved_forecasts_and_calendar_integrity():
    folder = OUTPUT / "extension1_20261102"
    for case in ("baseline", "release_buffer_7d"):
        checks = pd.read_csv(folder / case / "integrity_checks.csv")
        assert checks.passed.all()
        rows = pd.read_csv(folder / case / "out_of_sample_tests.csv")
        test = rows.query("period == 'expanding_2005' and hac_lags == 6 and model == 'spec_plus_factors'")
        assert set(test.benchmark) == {"factors_only", "historical_mean"}
        assert (test.nobs == 181).all()
        assert (test.r2_oos_percent < 0).all()
