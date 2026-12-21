"""Test whether published winner positioning predicts later futures returns."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

from project.paths import ROOT
from project.extension1 import calendar_hac_fit

from project.paths import study_settings

SETTINGS = study_settings("extension1_weekly_price_feedback")
SIGNAL_WEEK = SETTINGS["signal_week"]
HORIZONS = SETTINGS["horizons"]
DAILY = ROOT / "data/raw/wrds_contracts/1969-01-01_2025-12-31"


def endpoints(membership, monthly):
    keys = ["formation_date", "paper_code", "leg", "delay_days"]
    columns = ["cutoff", "usable_date", "report_date", "long_count", "open_interest"]
    prior = membership.loc[membership.week.eq(0), keys + columns]
    published = membership.loc[membership.week.eq(SIGNAL_WEEK), keys + columns]
    panel = prior.merge(published, on=keys, suffixes=("_0", "_2"), validate="one_to_one")
    panel = panel.dropna(subset=["long_count_0", "long_count_2"])
    panel = panel.loc[panel.report_date_2.gt(panel.report_date_0)].copy()
    assert (panel.usable_date_2 < panel.cutoff_2).all()
    panel["long_share_change_pp"] = 50 * (
        panel.long_count_2 / panel.open_interest_2 - panel.long_count_0 / panel.open_interest_0
    )
    contracts = monthly.loc[
        monthly.mapping_status.eq("verified") & monthly.selected_futcode.notna(),
        ["formation_date", "paper_code", "contrcode", "selected_futcode", "expiry",
         "notice_cutoff", "entry_quote_date", "entry_price"]]
    panel = panel.merge(contracts, on=["formation_date", "paper_code"], validate="many_to_one")
    panel["selected_futcode"] = panel.selected_futcode.astype("int64")
    panel["last_safe"] = panel[["expiry", "notice_cutoff"]].min(axis=1, skipna=False)
    return panel


def settlement_returns(panel, daily_dir):
    observed = []
    for code, trades in panel.groupby("contrcode"):
        quotes = pd.read_parquet(daily_dir / f"contrcode={int(code)}.parquet",
                                 columns=["futcode", "date", "settlement"])
        quotes = quotes.rename(columns={"futcode": "selected_futcode", "date": "quote_date"})
        quotes = quotes.loc[quotes.selected_futcode.isin(trades.selected_futcode)
                            & quotes.quote_date.ge(trades.cutoff_2.min())].drop_duplicates()
        quotes = quotes.loc[~quotes.duplicated(["selected_futcode", "quote_date"], keep=False)]
        quotes = quotes.sort_values("quote_date")
        trades = trades.assign(entry_target=trades.cutoff_2)
        trades = attach_price(trades, quotes, "entry_target", "entry")
        trades["recent_return_pct"] = 100*(trades.entry_settlement/trades.entry_price - 1)
        valid_prior = trades.entry_price.gt(0) & trades.entry_quote_date.lt(trades.entry_date)
        trades = trades.loc[valid_prior]
        for horizon in HORIZONS:
            # Keep the month-end contract fixed and reject delivery/expiry crossings.
            base = trades.assign(exit_target=trades.entry_date + pd.Timedelta(weeks=horizon))
            base = base.dropna(subset=["exit_target"])
            priced = attach_price(base, quotes, "exit_target", "exit")
            valid = ((priced.entry_date >= priced.cutoff_2)
                     & (priced.exit_date > priced.entry_date)
                     & (priced.exit_date < priced.last_safe))
            priced = priced.loc[valid].copy()
            priced["forward_return_pct"] = 100*(priced.exit_settlement/priced.entry_settlement - 1)
            observed.append(priced.assign(horizon=horizon))
    return pd.concat(observed, ignore_index=True)


def attach_price(trades, quotes, target, label):
    trades = trades.assign(**{target: trades[target].astype(quotes.quote_date.dtype)})
    matched = pd.merge_asof(
        trades.sort_values(target), quotes, left_on=target, right_on="quote_date",
        by="selected_futcode", direction="forward", tolerance=pd.Timedelta(days=4))
    matched.loc[~matched.settlement.gt(0), ["quote_date", "settlement"]] = [pd.NaT, np.nan]
    return matched.rename(columns={"quote_date": f"{label}_date",
                                   "settlement": f"{label}_settlement"})


def regressions(observed):
    measures = ["long_share_change_pp", "recent_return_pct", "forward_return_pct"]
    rows, monthly = [], []
    for (delay, horizon), trades in observed.groupby(["delay_days", "horizon"]):
        legs = trades.groupby(["formation_date", "leg"])[measures]
        means = legs.mean().where(legs.count().eq(5)).unstack("leg")
        # Every leg regression uses the same formation months as the spread regression.
        winner = means.xs("winner", axis=1, level="leg")
        loser = means.xs("loser", axis=1, level="leg")
        common = means.dropna().index
        for label, data in [("winner", winner), ("loser", loser), ("spread", winner-loser)]:
            data = data.loc[common]
            monthly.append(data.reset_index().assign(delay_days=delay, horizon=horizon, leg=label))
            for control in [False, True]:
                cols = ["long_share_change_pp", "recent_return_pct"] if control else [
                    "long_share_change_pp"]
                fit = calendar_hac_fit(data, "forward_return_pct", cols, 6).iloc[1]
                rows.append(dict(delay_days=delay, horizon=horizon, leg=label, control=control,
                                 n=fit.nobs, beta=fit.estimate, p=fit.p_two_sided,
                                 lo=fit.estimate-1.96*fit.se, hi=fit.estimate+1.96*fit.se))
    tests = pd.DataFrame(rows)
    for _, family in tests.groupby(["delay_days", "control"]):
        tests.loc[family.index, "p_holm"] = multipletests(family.p, method="holm")[1]
    return tests, pd.concat(monthly, ignore_index=True)


def run(membership_file, output, daily_dir):
    membership = pd.read_parquet(membership_file)
    monthly = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    panel = endpoints(membership, monthly)
    priced = settlement_returns(panel, daily_dir)
    tests, averages = regressions(priced)
    output.mkdir(parents=True, exist_ok=True)
    tests.to_csv(output / "weekly_return_tests.csv", index=False)
    averages.to_csv(output / "monthly_portfolio_observations.csv", index=False)
    priced.to_parquet(output / "quote_timing_audit.parquet", index=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--membership", type=Path, default=ROOT /
                        "results/extension/extension1_weekly_positioning/weekly_membership.parquet")
    parser.add_argument("--daily-dir", type=Path, default=DAILY)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/extension/extension1_weekly_price_feedback")
    args = parser.parse_args(argv)
    run(args.membership, args.output_dir, args.daily_dir)


if __name__ == "__main__":
    main()
