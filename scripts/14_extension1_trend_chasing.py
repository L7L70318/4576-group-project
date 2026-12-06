"""Test commodity-level trend chasing using existing Extension 1 inputs."""
import argparse
from pathlib import Path
import sys

import pandas as pd
import yaml
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from project.data import momentum_signal
from project.extension1 import calendar_hac_fit


def monthly_groups(formed, keys):
    ranked = formed.sort_values([*keys, "momentum", "paper_code"]).copy()
    groups = ranked.groupby(keys, sort=False)
    size = groups.paper_code.transform("size")
    rank = groups.cumcount()
    ranked["momentum_group"] = "middle"
    ranked.loc[rank < size // 2, "momentum_group"] = "loser"
    ranked.loc[rank >= size - size // 2, "momentum_group"] = "winner"
    return ranked.loc[(size >= 4) & ranked.momentum_group.ne("middle")].copy()


def form_memberships(signals, positions, state_lag):
    keys = ["formation_date", "paper_code"]
    initial = signals.merge(positions, on=keys, validate="one_to_one")
    initial = initial.dropna(subset=["spec_share", "long_share"])
    initial["formation_pool"] = initial.groupby("formation_date").paper_code.transform("size")
    overall = monthly_groups(initial, ["formation_date"]).assign(spec_group="all")

    lagged = positions[keys + ["spec_share"]].rename(columns={"spec_share": "state_share"})
    lagged["formation_date"] += pd.offsets.MonthEnd(state_lag)
    stratified = initial.merge(lagged, on=keys, validate="one_to_one")
    stratified = stratified.dropna(subset=["state_share"]).sort_values(
        ["formation_date", "state_share", "paper_code"])
    groups = stratified.groupby("formation_date", sort=False)
    counts = groups.paper_code.transform("size")
    ranks = groups.cumcount()
    stratified["spec_group"] = "middle"
    stratified.loc[ranks < counts // 2, "spec_group"] = "low"
    stratified.loc[ranks >= counts - counts // 2, "spec_group"] = "high"
    stratified = monthly_groups(
        stratified.loc[(counts >= 8) & stratified.spec_group.ne("middle")],
        ["formation_date", "spec_group"])
    membership = pd.concat([overall, stratified], ignore_index=True)
    membership["target_date"] = membership.formation_date + pd.offsets.MonthEnd(1)
    future = positions.rename(columns={"formation_date": "target_date",
                                        "long_share": "future_long_share",
                                        "report_date": "future_report_date"})
    membership = membership.merge(
        future[["target_date", "paper_code", "future_long_share", "future_report_date"]],
        on=["target_date", "paper_code"], how="left", validate="many_to_one")
    fresh = membership.future_report_date.gt(membership.report_date)
    membership["delta_long_pp"] = 100 * (
        membership.future_long_share - membership.long_share
    ).where(fresh)
    return membership


def monthly_contrasts(membership):
    cells = membership.groupby(["target_date", "spec_group", "momentum_group"]).agg(
        formed=("paper_code", "size"), observed=("delta_long_pp", "count"),
        mean_delta_pp=("delta_long_pp", "mean"))
    means = cells.mean_delta_pp.where(cells.observed >= 2).unstack(["spec_group", "momentum_group"])
    overall = means["all"].dropna(subset=["winner", "loser"])
    within_state = means.drop(columns="all", level=0).dropna()
    result = pd.DataFrame({
        "winner": overall.winner,
        "loser": overall.loser,
        "winner_minus_loser": overall.winner - overall.loser,
        "high_spread": within_state["high", "winner"] - within_state["high", "loser"],
        "low_spread": within_state["low", "winner"] - within_state["low", "loser"],
    })
    result["high_minus_low_spread"] = result.high_spread - result.low_spread
    return cells.reset_index(), result


def inference(monthly):
    rows = []
    for name in monthly.columns:
        fit = calendar_hac_fit(monthly, name, [], 6).iloc[0]
        rows.append(dict(contrast=name, months=fit.nobs, start=fit.start, end=fit.end,
                         estimate_pp=fit.estimate, p=fit.p_two_sided,
                         ci_low=fit.estimate - 1.96*fit.se, ci_high=fit.estimate + 1.96*fit.se))
    result = pd.DataFrame(rows)
    primary = result.contrast.isin(["winner", "winner_minus_loser", "high_minus_low_spread"])
    result.loc[primary, "p_holm"] = multipletests(result.loc[primary, "p"], method="holm")[1]
    return result


def run(source, output):
    settings = yaml.safe_load((ROOT / "configs/extension1.yaml").read_text())
    raw_returns = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    signals = momentum_signal(raw_returns)
    signals = signals.loc[signals.date.between(settings["start"], settings["end"])].copy()
    signals["formation_date"] = signals.pop("date") - pd.offsets.MonthEnd(1)
    results, audits, cells_out = [], [], []
    for calendar in ["baseline", "release_buffer_7d"]:
        audit = pd.read_parquet(source / calendar / "commodity_positioning_audit.parquet")
        oi = audit.open_interest_all
        longs = audit.noncomm_positions_long_all
        shorts = audit.noncomm_positions_short_all
        valid = (
            audit.eligible & audit.usable_date.lt(audit.decision_date) & oi.gt(0)
            & longs.between(0, oi) & shorts.between(0, oi)
        )
        positions = audit.loc[valid, ["formation_date", "paper_code", "report_date", "spec_share"]].copy()
        positions["long_share"] = longs[valid] / (2 * oi[valid])
        for state_lag in [0, 1]:
            membership = form_memberships(signals, positions, state_lag)
            cells, monthly = monthly_contrasts(membership)
            results.append(inference(monthly).assign(calendar=calendar, state_lag=state_lag))
            cells_out.append(cells.assign(calendar=calendar, state_lag=state_lag))
            audits.append(membership.assign(calendar=calendar, state_lag=state_lag))
    output.mkdir(parents=True, exist_ok=True)
    pd.concat(results, ignore_index=True).to_csv(output / "contrasts.csv", index=False)
    pd.concat(cells_out, ignore_index=True).to_csv(output / "monthly_cells.csv", index=False)
    pd.concat(audits, ignore_index=True).to_parquet(output / "membership.parquet", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path,
                        default=ROOT / "results/extension1_directionality_20261102")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/extension1_trend_chasing")
    args = parser.parse_args()
    run(args.source_dir, args.output_dir)
