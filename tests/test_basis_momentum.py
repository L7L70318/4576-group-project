import numpy as np
import pandas as pd

from project import auxiliary
from project.extension_analysis import basis_momentum as bm
from project.extension_analysis import vix_states

FORMATION = pd.Timestamp("2020-01-31")
EXIT = pd.Timestamp("2020-02-29")
CODES = [f"X{i}" for i in range(10)]


def _quote(futcode, date, maturity, price, cutoff):
    return {
        "contrcode": 1,
        "futcode": futcode,
        "date": pd.Timestamp(date),
        "settlement": price,
        "quote_age_days": 0,
        "maturity": pd.Timestamp(maturity),
        "expiry": pd.Timestamp(maturity) + pd.offsets.MonthEnd(0),
        "notice_cutoff": pd.Timestamp(cutoff),
    }


def test_n2_is_next_safe_contract_after_n1():
    contracts = [
        (101, "2020-02-01", 90.0, "2020-02-10"),  # nearest: never held
        (102, "2020-03-01", 100.0, "2020-02-20"),  # unsafe through exit month
        (103, "2020-04-01", 110.0, "2020-03-15"),  # N1
        (104, "2020-05-01", 120.0, "2020-04-15"),  # N2
    ]
    rows = [_quote(f, FORMATION, m, p, c) for f, m, p, c in contracts]
    rows += [_quote(103, EXIT, "2020-04-01", 121.0, "2020-03-15")]
    rows += [_quote(104, EXIT, "2020-05-01", 126.0, "2020-04-15")]
    panel = pd.DataFrame({"paper_code": ["C"], "contrcode": [1], "formation_date": [FORMATION]})
    held = bm.next_contract_returns(pd.DataFrame(rows), panel, 7).iloc[0]
    assert held.n1_futcode == 103 and held.n2_futcode == 104
    assert np.isclose(held.n1_return, 0.10) and np.isclose(held.n2_return, 0.05)


def test_signal_uses_only_completed_months():
    dates = pd.date_range("2020-01-31", periods=4, freq="ME")
    held = pd.DataFrame(
        {
            "date": dates,
            "paper_code": "C",
            "n1_return": [0.10, 0.10, 0.50, 0.0],
            "n2_return": [0.0, 0.0, 0.0, 0.0],
        }
    )
    signal = bm.basis_momentum_signal(held, 2)
    assert np.isnan(signal.loc["2020-02-29", "C"])
    assert np.isclose(signal.loc["2020-03-31", "C"], 1.1**2 - 1)
    assert np.isclose(signal.loc["2020-04-30", "C"], 1.1 * 1.5 - 1)


def test_factor_is_long_high_signal_and_never_reweights():
    date = pd.Timestamp("2020-03-31")
    panel = pd.DataFrame(
        {
            "date": date,
            "paper_code": CODES,
            "excess_return": [0.0] * 5 + [0.02] * 5,
            "mapping_status": "verified",
            "selected_futcode": range(10),
        }
    )
    signal = pd.DataFrame([np.arange(10.0)], index=[date], columns=CODES)
    assert np.isclose(bm.long_short_factor(panel, signal, 5).loc[date, "BM"], 0.02)
    panel.loc[9, "excess_return"] = np.nan
    assert np.isnan(bm.long_short_factor(panel, signal, 5).loc[date, "BM"])


def test_spanning_alpha_detects_only_unspanned_premium():
    rng = np.random.default_rng(4576)
    frame = pd.DataFrame(rng.normal(0.005, 0.03, (400, 3)), columns=bm.FACTORS)
    noise = rng.normal(0, 0.01, 400)
    noise -= noise.mean()
    spanned = bm.spanning_row(frame.assign(BM=0.5 * frame.CARRY + noise))
    unspanned = bm.spanning_row(frame.assign(BM=0.5 * frame.CARRY + noise + 0.01))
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
