"""Compare a monthly CFTC spreading-pressure factor with POSITION."""
from pathlib import Path

import numpy as np
import pandas as pd

from project.paths import ROOT
from project.asset_pricing import FACTORS
from project.extension1 import calendar_hac_fit, positioning_portfolio, release_calendar

from . import extension3_positioning_factor as pricing
from project.paths import study_settings

SETTINGS = study_settings("extension4_sp_factor")
OUT = ROOT / "results/extension/extension4_sp_factor"
CASES = {"baseline": 0, "release_buffer_7d": 7}
WINDOW = pd.Timedelta(weeks=SETTINGS["window_weeks"])
MIN_REPORTS = SETTINGS["min_reports"]
SPREAD_COLUMN = "noncomm_postions_spread_all"


def weekly_pressure():
    mapping = pd.read_csv(ROOT / "configs/cftc_map.csv", dtype={"market_code": "string"})
    weekly = pd.read_parquet(ROOT / "data/processed/cftc_legacy_weekly.parquet")
    weekly = weekly.merge(mapping, on="market_code", validate="many_to_one")
    weekly = weekly.loc[weekly.report_date.ge("1998-12-01")].copy()
    if weekly.duplicated(["paper_code", "report_date"]).any():
        raise ValueError("Repeated reports in the mapped CFTC sample")
    calendar = release_calendar(weekly.report_date)
    weekly = weekly.merge(calendar, on="report_date", validate="many_to_one")
    oi = pd.to_numeric(weekly.open_interest_all, errors="coerce")
    spreads = pd.to_numeric(weekly[SPREAD_COLUMN], errors="coerce")
    weekly["sp"] = (spreads / oi).where(oi.gt(0) & spreads.between(0, oi))
    return weekly.dropna(subset=["sp", "availability_date"])


def form_signal(panel, weekly, delay):
    eligible = panel.loc[
        panel.mapping_status.eq("verified") & panel.selected_futcode.notna()
        & panel.formation_date.ne(pd.Timestamp("2013-10-31"))
    ].copy()
    decision = eligible.formation_date.map(pd.offsets.BMonthEnd().rollback)
    eligible["cutoff"] = pd.concat([decision, eligible.entry_quote_date], axis=1).min(
        axis=1, skipna=False)
    history = {
        code: frame.assign(usable_date=frame.availability_date + pd.Timedelta(days=delay))
        for code, frame in weekly.groupby("paper_code")
    }
    signals = []
    for row in eligible.itertuples():
        reports = history.get(row.paper_code)
        if reports is None or pd.isna(row.cutoff):
            continue
        trailing = reports.loc[
            reports.report_date.gt(row.cutoff-WINDOW)
            & reports.usable_date.lt(row.cutoff)
        ]
        last = trailing.report_date.max()
        if len(trailing) < MIN_REPORTS or row.cutoff-last > pd.Timedelta(days=SETTINGS["max_age_days"]):
            continue
        signals.append(dict(date=row.date, paper_code=row.paper_code,
                            cutoff=row.cutoff, report_count=len(trailing),
                            oldest_report_date=trailing.report_date.min(),
                            latest_report_date=last, latest_usable_date=trailing.usable_date.max(),
                            sp=trailing.sp.mean()))
    result = pd.DataFrame(signals)
    assert result.latest_usable_date.lt(result.cutoff).all()
    return result


def run():
    panel = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    assets, factors = pricing.strict_baseline_returns(panel.loc[panel.date.ge("1999-01-31")])
    weekly = weekly_pressure()
    target = panel.loc[panel.date.between("2000-01-31", "2025-12-31")]
    frames, audits, positions, histories = {}, [], [], []
    for case, delay in CASES.items():
        signals = form_signal(target, weekly, delay)
        eligible = target.merge(signals[["date", "paper_code", "sp"]],
                                on=["date", "paper_code"], validate="one_to_one")
        # positioning_portfolio buys the highest signal, so reverse the pressure score.
        returns, members = positioning_portfolio(eligible.assign(delta_nc=-eligible.sp))
        members = members.drop(columns="signal").merge(
            signals, on=["date", "paper_code"], validate="one_to_one")
        position = pd.read_parquet(ROOT / f"results/extension/extension1_20261102/{case}/positioning_returns.parquet")
        factor_history = returns.positioning_ls.rename("SP").to_frame().join(
            position.positioning_ls.rename("POSITION"), how="outer")
        frames[case] = assets.join(factors).join(factor_history).dropna()
        audits.append(signals.assign(case=case))
        positions.append(members.assign(case=case))
        histories.append(factor_history.reset_index().assign(case=case))

    common = frames["baseline"].index.intersection(frames["release_buffer_7d"].index)
    rows, errors, params, profiles = [], [], [], []
    for case, frame in frames.items():
        data = frame.loc[common]
        for extra in ["SP", "POSITION"]:
            summary, detail, coefficients = pricing.evaluate(data, case, "strict", extra)
            rows.extend(dict(row, added_factor=extra) for row in summary
                        if extra == "SP" or row["model"] != "three")
            errors.extend(dict(row, added_factor=extra) for row in detail
                          if extra == "SP" or row["model"] != "three")
            params.extend(dict(row, added_factor=extra) for row in coefficients
                          if extra == "SP" or row["model"] != "three")
            for period, sample in [("train", data.loc[:pricing.SPLIT]),
                                   ("future", data.loc[data.index > pricing.SPLIT])]:
                fit = calendar_hac_fit(sample, extra, FACTORS, 6).iloc[0]
                returns = sample[extra]
                profiles.append(dict(case=case, factor=extra, period=period, months=len(sample),
                                     mean_ann_pp=1200*returns.mean(),
                                     sharpe_ann=np.sqrt(12)*returns.mean()/returns.std(),
                                     alpha_ann_pp=1200*fit.estimate, alpha_p=fit.p_two_sided))

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in [("pricing_summary", rows), ("pricing_errors", errors),
                       ("sdf_loadings", params), ("factor_profiles", profiles)]:
        pd.DataFrame(data).to_csv(OUT / f"{name}.csv", index=False)
    pd.concat(histories, ignore_index=True).to_csv(OUT / "factor_returns.csv", index=False)
    pd.concat(audits, ignore_index=True).to_parquet(OUT / "signal_audit.parquet", index=False)
    pd.concat(positions, ignore_index=True).to_parquet(OUT / "membership.parquet", index=False)


def main():
    run()


if __name__ == "__main__":
    main()
