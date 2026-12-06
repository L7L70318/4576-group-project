"""Track weekly CFTC positioning around monthly M5 formation."""
import argparse
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from project.data import momentum_signal
from project.extension1 import calendar_hac_fit, release_calendar

WEEKS = range(-4, 9)
INTERVALS = [(-4, 0), (0, 4), (0, 8), (1, 5), (2, 6), (-4, -1), (1, 4)]
MEASURES = ["long_share_pp", "long_count_component_pp", "open_interest_component_pp",
            "long_count_growth_pct", "open_interest_growth_pct"]


def load_inputs():
    raw = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    signals = momentum_signal(raw).rename(columns={"date": "formation_date"})
    signals["formation_date"] -= pd.offsets.MonthEnd(1)
    signals = signals.loc[signals.formation_date.between("2000-01-31", "2025-11-30")]
    mapping = pd.read_csv(ROOT / "configs/cftc_map.csv", dtype={"market_code": "string"})
    weekly = pd.read_parquet(ROOT / "data/processed/cftc_legacy_weekly.parquet")
    weekly = weekly.merge(mapping, on="market_code", validate="many_to_one")
    weekly = weekly.loc[weekly.report_date.ge("1999-10-01")].copy()
    weekly = weekly.merge(release_calendar(weekly.report_date), on="report_date",
                          validate="many_to_one")
    if weekly.duplicated(["paper_code", "report_date"]).any():
        raise ValueError("Duplicate commodity report")
    weekly = weekly.rename(columns={"noncomm_positions_long_all": "long_count",
                                    "open_interest_all": "open_interest"})
    for col in ["long_count", "open_interest"]:
        weekly[col] = pd.to_numeric(weekly[col], errors="coerce")
    return signals, weekly


def weekly_snapshots(signals, weekly, buffer_days):
    grid = signals.merge(pd.DataFrame({"week": list(WEEKS)}), how="cross")
    grid["anchor"] = grid.formation_date.map(pd.offsets.BMonthEnd().rollback)
    grid["cutoff"] = grid.anchor + pd.to_timedelta(7 * grid.week, unit="D")
    weekly = weekly.assign(usable_date=weekly.availability_date
                           + pd.Timedelta(days=buffer_days))
    cols = ["report_date", "usable_date", "long_count", "open_interest"]
    snapshots = pd.merge_asof(
        grid.sort_values("cutoff"),
        weekly.dropna(subset=["usable_date"]).sort_values(["usable_date", "report_date"])[
            ["paper_code", *cols]],
        left_on="cutoff", right_on="usable_date", by="paper_code",
        direction="backward", allow_exact_matches=False)
    valid = ((snapshots.cutoff - snapshots.report_date).dt.days.between(0, 21)
             & snapshots.open_interest.gt(0)
             & snapshots.long_count.between(0, snapshots.open_interest))
    snapshots.loc[~valid, ["long_count", "open_interest"]] = np.nan

    formation = snapshots.loc[snapshots.week.eq(0)].dropna(subset=["long_count"])
    formation = formation.sort_values(["formation_date", "momentum", "paper_code"])
    groups = formation.groupby("formation_date")
    rank = groups.cumcount()
    size = groups.paper_code.transform("size")
    winners = formation.loc[(size >= 10) & (rank >= size - 5)].assign(leg="winner")
    losers = formation.loc[(size >= 10) & (rank < 5)].assign(leg="loser")
    keys = ["formation_date", "paper_code"]
    return snapshots.merge(pd.concat([winners, losers])[keys + ["leg"]], on=keys,
                           validate="many_to_one")


def interval(rows, start, end):
    keys = ["formation_date", "paper_code", "leg"]
    columns = ["report_date", "long_count", "open_interest"]
    left = rows.loc[rows.week.eq(start), keys + columns]
    right = rows.loc[rows.week.eq(end), keys + columns]
    pair = left.merge(right, on=keys, suffixes=("_0", "_1"), validate="one_to_one")
    pair = pair.dropna()
    if start != end:
        pair = pair.loc[pair.report_date_1.gt(pair.report_date_0)]
    l0, l1 = pair.long_count_0, pair.long_count_1
    oi0, oi1 = pair.open_interest_0, pair.open_interest_1
    pair = pair.assign(
        long_share_pp=50 * (l1 / oi1 - l0 / oi0),
        long_count_component_pp=25 * (l1 - l0) * (1 / oi0 + 1 / oi1),
        open_interest_component_pp=25 * (l1 + l0) * (1 / oi1 - 1 / oi0),
        long_count_growth_pct=100 * (l1 / l0.where(l0.gt(0)) - 1),
        open_interest_growth_pct=100 * (oi1 / oi0 - 1),
    )
    np.testing.assert_allclose(pair.long_share_pp,
                               pair.long_count_component_pp + pair.open_interest_component_pp,
                               atol=1e-11)
    groups = pair.groupby(["formation_date", "leg"])[MEASURES]
    means = groups.mean().where(groups.count().eq(5)).unstack("leg")
    spread = means.xs("winner", axis=1, level="leg") - means.xs("loser", axis=1, level="leg")
    return spread.rename_axis("formation_date")


def summarize(frames):
    results = []
    for labels, monthly in frames:
        for measure in MEASURES:
            fit = calendar_hac_fit(monthly, measure, [], 6).iloc[0]
            results.append(dict(**labels, measure=measure, months=fit.nobs, mean=fit.estimate,
                                lo=fit.estimate-1.96*fit.se, hi=fit.estimate+1.96*fit.se,
                                p=fit.p_two_sided))
    result = pd.DataFrame(results)
    for _, family in result.groupby("measure"):
        result.loc[family.index, "p_holm"] = multipletests(family.p, method="holm")[1]
    return result


def common_path(rows):
    # A balanced set of formation months and fixed names across the whole plotted path.
    valid = rows.groupby(["formation_date", "week"]).long_count.count().unstack("week")
    balanced = valid.index[valid.eq(10).all(axis=1)]
    selected = rows.loc[rows.formation_date.isin(balanced)]
    levels = selected.assign(share_pp=50*selected.long_count/selected.open_interest)
    levels = levels.groupby(["formation_date", "week", "leg"]).share_pp.mean().unstack("leg")
    spread = (levels.winner - levels.loser).unstack("week")
    changes = spread.sub(spread[-4], axis=0)
    path = []
    for week in WEEKS:
        if week == -4:
            path.append(dict(week=week, n=len(changes), mean=0., lo=0., hi=0.))
            continue
        fit = calendar_hac_fit(changes.rename(columns={week: "change"}), "change", [], 6).iloc[0]
        path.append(dict(week=week, n=fit.nobs, mean=fit.estimate,
                         lo=fit.estimate-1.96*fit.se, hi=fit.estimate+1.96*fit.se))
    return pd.DataFrame(path)


def run(output):
    signals, weekly = load_inputs()
    summaries, audits, paths = [], [], []
    for delay in [0, 7]:
        rows = weekly_snapshots(signals, weekly, delay)
        frames = [(dict(start=a, end=b), interval(rows, a, b)) for a, b in INTERVALS]
        windows = {(d["start"], d["end"]): frame for d, frame in frames}
        paired = [
            (dict(start="post_minus_pre", end="shared"), windows[0, 4] - windows[-4, 0]),
            (dict(start="post_minus_pre", end="disjoint"), windows[1, 4] - windows[-4, -1]),
        ]
        summary = summarize(frames + paired)
        summaries.append(summary.assign(delay_days=delay))
        audits.append(rows.assign(delay_days=delay))
        paths.append(common_path(rows).assign(delay_days=delay))

    output.mkdir(parents=True, exist_ok=True)
    pd.concat(summaries, ignore_index=True).to_csv(output / "weekly_intervals.csv", index=False)
    pd.concat(audits, ignore_index=True).to_parquet(output / "weekly_membership.parquet", index=False)
    path = pd.concat(paths, ignore_index=True)
    path.to_csv(output / "weekly_path.csv", index=False)
    fig, ax = plt.subplots(figsize=(8.4, 4.4), layout="constrained")
    for delay, series in path.groupby("delay_days"):
        label = "Baseline" if delay == 0 else "Additional 7-day lag"
        ax.plot(series.week, series["mean"], marker="o", markersize=3,
                label=f"{label} ({series.n.iloc[0]} formations)")
        ax.fill_between(series.week, series.lo, series.hi, alpha=.12)
    ax.axhline(0, color=".55", linewidth=.8)
    ax.axvline(0, color=".55", linewidth=.8, linestyle="--")
    ax.set(xticks=list(WEEKS), xlabel="Weeks from month-end momentum formation",
           ylabel="Change from week −4 (percentage points)",
           title="Noncommercial long share: winners minus losers")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=.2)
    fig.savefig(output / "weekly_positioning.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/extension1_weekly_positioning")
    run(parser.parse_args().output_dir)
