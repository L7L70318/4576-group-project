"""Compare concurrent and next-month positioning around M5 momentum formation."""
import argparse
from pathlib import Path
import sys

import pandas as pd
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from project.data import momentum_signal
from project.extension1 import calendar_hac_fit
from project.portfolios import make_portfolios

KEYS = ["formation_date", "paper_code"]
METRICS = ["long", "short", "gross"]
CUTOFF = pd.Timestamp("2011-09-30")
START = pd.Timestamp("2000-01-31")


def periods(frame):
    return {
        "all": frame,
        "paper_overlap": frame.loc[:CUTOFF],
        "post_paper": frame.loc["2011-10-01":],
    }


def positioning(audit):
    oi = audit.open_interest_all
    longs = audit.noncomm_positions_long_all
    shorts = audit.noncomm_positions_short_all
    valid = (audit.eligible & audit.usable_date.lt(audit.decision_date) & oi.gt(0)
             & longs.between(0, oi) & shorts.between(0, oi))
    out = audit.loc[valid, KEYS + ["report_date"]].copy()
    out["long"] = longs[valid] / (2 * oi[valid])
    out["short"] = shorts[valid] / (2 * oi[valid])
    out["gross"] = out["long"] + out["short"]
    return out


def attach_snapshot(frame, positions, offset, label):
    snapshot = positions.copy()
    snapshot["formation_date"] -= pd.offsets.MonthEnd(offset)
    snapshot = snapshot.rename(columns={name: f"{label}_{name}"
                                        for name in ["report_date", *METRICS]})
    return frame.merge(snapshot, on=KEYS, how="left", validate="many_to_one")


def memberships(signals, positions):
    formed = signals.merge(positions, on=KEYS, validate="one_to_one")
    formed = attach_snapshot(formed, positions, -1, "prior")
    state = formed.dropna(subset=["prior_gross"]).sort_values(
        ["formation_date", "prior_gross", "paper_code"])
    groups = state.groupby("formation_date")
    size = groups.paper_code.transform("size")
    rank = groups.cumcount()
    high = state.loc[rank >= size - size // 2].assign(state="high")
    low = state.loc[rank < size // 2].assign(state="low")
    frames = []
    for candidates, k in [(formed.assign(state="all"), 5), (pd.concat([low, high]), 2)]:
        ordered = candidates.sort_values(["formation_date", "state", "momentum", "paper_code"])
        groups = ordered.groupby(["formation_date", "state"])
        size = groups.paper_code.transform("size")
        rank = groups.cumcount()
        frames.extend([
            ordered.loc[(size >= 2*k) & (rank < k)].assign(leg="loser", leg_size=k),
            ordered.loc[(size >= 2*k) & (rank >= size-k)].assign(leg="winner", leg_size=k),
        ])
    rows = attach_snapshot(pd.concat(frames), positions, 1, "next")
    fresh = rows.prior_report_date.lt(rows.report_date) & rows.report_date.lt(rows.next_report_date)
    for metric in METRICS:
        rows[f"{metric}_same"] = (100*(rows[metric] - rows[f"prior_{metric}"])).where(fresh)
        rows[f"{metric}_next"] = (100*(rows[f"next_{metric}"] - rows[metric])).where(fresh)
        rows[f"{metric}_next_minus_same"] = rows[f"{metric}_next"] - rows[f"{metric}_same"]
    return rows


def monthly_contrasts(rows):
    contrasts = []
    for metric in METRICS:
        for horizon in ["same", "next", "next_minus_same"]:
            groups = rows.groupby(["formation_date", "state", "leg"])
            column = f"{metric}_{horizon}"
            means = groups[column].mean().where(groups[column].count().eq(groups.leg_size.first()))
            cells = means.unstack(["state", "leg"])
            all_legs = cells["all"].dropna()
            double = cells.drop(columns="all", level=0).dropna()
            high = double["high", "winner"] - double["high", "loser"]
            low = double["low", "winner"] - double["low", "loser"]
            series = pd.DataFrame({
                "winner": all_legs.winner,
                "loser": all_legs.loser,
                "winner_minus_loser": all_legs.winner - all_legs.loser,
                "high_spread": high,
                "low_spread": low,
                "high_minus_low_spread": high - low,
            })
            contrasts.append(series.assign(metric=metric, horizon=horizon))
    return pd.concat(contrasts)


def summarize(monthly):
    results = []
    for (metric, horizon), frame in monthly.groupby(["metric", "horizon"]):
        names = frame.columns.difference(["metric", "horizon"])
        for period, sample in periods(frame.sort_index()).items():
            tests = []
            for name in names:
                fit = calendar_hac_fit(sample, name, [], 6).iloc[0]
                tests.append(dict(metric=metric, horizon=horizon, period=period, contrast=name,
                                  months=fit.nobs, mean_pp=fit.estimate, p=fit.p_two_sided))
            result = pd.DataFrame(tests)
            primary = result.contrast.isin(["winner", "winner_minus_loser", "high_minus_low_spread"])
            result.loc[primary, "p_holm"] = multipletests(result.loc[primary, "p"], method="holm")[1]
            results.append(result)
    return pd.concat(results, ignore_index=True)


def factor_legs(raw):
    factors, weights = make_portfolios(
        raw.loc[raw.date.ge("1999-01-31")], carry_policy="strict"
    )
    legs = weights.loc[weights.portfolio.eq("M5")].merge(
        raw[["date", "paper_code", "excess_return"]], on=["date", "paper_code"],
        validate="many_to_one")
    legs["leg"] = legs.weight.gt(0).map({True: "winner", False: "signed_short"})
    legs["contribution"] = legs.weight * legs.excess_return
    legs = legs.groupby(["date", "leg"]).contribution.sum(min_count=5).unstack()
    return factors[["M5"]].join(legs)


def factor_regressions(legs, signals):
    frame = legs.join(signals[["share_ar_innovation"]]).asfreq("ME")
    frame["lagged_innovation"] = frame.share_ar_innovation.shift(1)
    frame = frame.loc[START:].dropna()
    results = []
    for period, sample in periods(frame).items():
        for predictor in ["share_ar_innovation", "lagged_innovation"]:
            for leg in legs.columns:
                fit = calendar_hac_fit(sample, leg, [predictor], 6).iloc[1]
                results.append(dict(period=period, predictor=predictor, leg=leg,
                                    months=fit.nobs, beta=fit.estimate, p=fit.p_two_sided,
                                    r2=fit.r2))
    return pd.DataFrame(results)


def run(source, output):
    raw = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    signals = momentum_signal(raw).rename(columns={"date": "formation_date"})
    # The existing signal date is its next-return month; relabel to formation month.
    signals["formation_date"] -= pd.offsets.MonthEnd(1)
    signals = signals.loc[signals.formation_date.between(START, "2025-11-30")]
    returns = factor_legs(raw)
    group_results, group_monthly, factor_results, membership = [], [], [], []
    for calendar in ["baseline", "release_buffer_7d"]:
        case = source / calendar
        positions = positioning(pd.read_parquet(case / "commodity_positioning_audit.parquet"))
        rows = memberships(signals, positions)
        monthly = monthly_contrasts(rows)
        group_results.append(summarize(monthly).assign(calendar=calendar))
        group_monthly.append(monthly.reset_index().assign(calendar=calendar))
        membership.append(rows.assign(calendar=calendar))
        aggregates = pd.read_parquet(case / "monthly_signals.parquet")
        factor_results.append(factor_regressions(returns, aggregates).assign(calendar=calendar))
    output.mkdir(parents=True, exist_ok=True)
    pd.concat(group_results).to_csv(output / "positioning_tests.csv", index=False)
    pd.concat(group_monthly).to_csv(output / "monthly_contrasts.csv", index=False)
    pd.concat(membership).to_parquet(output / "memberships.parquet", index=False)
    pd.concat(factor_results).to_csv(output / "factor_leg_tests.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path,
                        default=ROOT / "results/extension1_directionality_20261102")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/extension1_paper_mechanism")
    args = parser.parse_args()
    run(args.source_dir, args.output_dir)
