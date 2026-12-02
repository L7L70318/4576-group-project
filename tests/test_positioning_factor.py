import numpy as np
import pandas as pd

from project import auxiliary
from project.extension_analysis import positioning_factor as pf
from project.extension_analysis import vix_states

DATE = pd.Timestamp("2000-03-31")
CODES = [f"X{i}" for i in range(10)]


def _panel(returns):
    return pd.DataFrame(
        {
            "date": DATE,
            "paper_code": CODES,
            "excess_return": returns,
            "mapping_status": "verified",
            "selected_futcode": range(10),
        }
    )


def test_signal_never_uses_reports_newer_than_the_lag():
    months = pd.date_range("2000-01-31", periods=6, freq="ME")
    reports = pd.DataFrame({"month": months, "paper_code": "C", "hedging_pressure": range(6)})
    signal = pf.lagged_signal(reports, "hedging_pressure", 1, 2)
    assert signal.loc["2000-03-31", "C"] == 0
    assert signal.loc["2000-08-31", "C"] == 5
    averaged = pf.lagged_signal(reports, "hedging_pressure", 3, 2)
    assert np.isnan(averaged.loc["2000-04-30", "C"])
    assert averaged.loc["2000-05-31", "C"] == 1


def test_factor_is_long_high_hedging_pressure_and_never_reweights():
    signal = pd.DataFrame([np.arange(10.0)], index=[DATE], columns=CODES)
    result = pf.hedging_pressure_factor(_panel([0.0] * 5 + [0.02] * 5), signal)
    assert np.isclose(result.loc[DATE, "HP"], 0.02)
    missing = pf.hedging_pressure_factor(_panel([0.0] * 5 + [0.02] * 4 + [np.nan]), signal)
    assert np.isnan(missing.loc[DATE, "HP"])


def test_holm_adjustment():
    assert np.allclose(pf.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


def test_spanning_alpha_detects_only_unspanned_premium():
    rng = np.random.default_rng(4576)
    frame = pd.DataFrame(rng.normal(0.005, 0.03, (400, 3)), columns=pf.FACTORS)
    noise = rng.normal(0, 0.01, 400)
    noise -= noise.mean()
    spanned = pf.spanning_row(frame.assign(HP=0.5 * frame.CARRY + noise))
    unspanned = pf.spanning_row(frame.assign(HP=0.5 * frame.CARRY + noise + 0.01))
    assert spanned["alpha_nw_pvalue"] > 0.05
    assert unspanned["alpha_nw_pvalue"] < 0.01


def test_prepare_public_writes_the_vix_file_the_extension_reads(tmp_path, monkeypatch):
    raw = tmp_path / "data/raw/auxiliary"
    raw.mkdir(parents=True)
    pd.DataFrame(
        {"DATE": ["01/30/2020", "01/31/2020", "02/28/2020"], "CLOSE": [15.0, 18.0, 40.0]}
    ).to_csv(raw / "vix.csv", index=False)
    monkeypatch.setattr(auxiliary, "ROOT", tmp_path)
    monkeypatch.setattr(vix_states, "ROOT", tmp_path)
    auxiliary.prepare_public()
    assert vix_states.vix_series().loc["2020-02-29", "VIX"] == 18.0
