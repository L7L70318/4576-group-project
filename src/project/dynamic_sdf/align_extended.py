"""Extend the paper-window portfolios through 2025 and align lagged VIX."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from project.asset_pricing import FACTORS, PAPER_END, TEST_ASSETS, construct_baseline_returns

from project.paths import ROOT
OUTPUT = ROOT / "results/extension/dynamic_sdf/extended"


def main():
    panel = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    windows = pd.read_csv(ROOT / "configs/paper_sample_dates.csv", parse_dates=["start", "end"])
    # Preserve every original start and early exit. Only remove the common
    # paper-sample endpoint for commodities still present at 2011-09.
    windows.loc[windows.end.eq(PAPER_END), "end"] = panel.date.max()
    extended = panel.merge(windows, on="paper_code", how="inner", validate="many_to_one")
    extended = extended[extended.date.ge(extended.start) & extended.date.le(extended.end)].drop(
        columns=["start", "end"]
    )
    assets, factors, _ = construct_baseline_returns(extended)

    # Assert that removing the endpoint did not alter any published-sample value.
    old_assets = pd.read_csv(
        ROOT / "results/replication/tables/asset_pricing/monthly_test_asset_returns.csv",
        parse_dates=["date"],
    ).set_index("date")
    old_factors = pd.read_csv(
        ROOT / "results/replication/tables/asset_pricing/monthly_factor_returns.csv",
        parse_dates=["date"],
    ).set_index("date")
    if not np.allclose(
        old_assets[TEST_ASSETS],
        assets.loc[old_assets.index, TEST_ASSETS],
        equal_nan=True,
        atol=1e-12,
    ):
        raise AssertionError("Extended asset construction changed the paper sample")
    if not np.allclose(
        old_factors[FACTORS],
        factors.loc[old_factors.index, FACTORS],
        equal_nan=True,
        atol=1e-12,
    ):
        raise AssertionError("Extended factor construction changed the paper sample")

    vix = pd.read_csv(
        ROOT / "data/interim/h5_vix_monthly.csv",
        parse_dates=["formation_month", "observation_date"],
    )
    vix["return_month"] = vix.formation_month + pd.offsets.MonthEnd(1)
    combined = pd.concat([assets[TEST_ASSETS], factors[FACTORS]], axis=1)
    combined.index.name = "return_month"
    candidate = (
        combined.reset_index()
        .merge(
            vix[["formation_month", "observation_date", "VIX", "return_month"]],
            on="return_month",
            how="inner",
            validate="one_to_one",
        )
        .sort_values("return_month")
    )
    candidate = candidate[
        candidate.return_month.between(pd.Timestamp("1990-02-28"), panel.date.max())
    ].copy()
    required = [*TEST_ASSETS, *FACTORS, "VIX"]
    candidate["missing_asset_count"] = candidate[TEST_ASSETS].isna().sum(axis=1)
    candidate["missing_factor_count"] = candidate[FACTORS].isna().sum(axis=1)
    candidate["complete_case"] = candidate[required].notna().all(axis=1)
    missing = candidate[~candidate.complete_case].copy()
    missing["missing_assets"] = missing[TEST_ASSETS].apply(
        lambda row: "|".join(row.index[row.isna()]), axis=1
    )
    missing["missing_factors"] = missing[FACTORS].apply(
        lambda row: "|".join(row.index[row.isna()]), axis=1
    )

    aligned = candidate[candidate.complete_case].copy()
    train_count = int(len(aligned) * 2 / 3)
    aligned["proposed_split"] = np.where(np.arange(len(aligned)) < train_count, "train", "holdout")
    output_columns = [
        "formation_month",
        "observation_date",
        "VIX",
        "return_month",
        *TEST_ASSETS,
        *FACTORS,
        "proposed_split",
    ]
    aligned = aligned[output_columns].rename(columns={"observation_date": "vix_observation_date"})

    OUTPUT.mkdir(parents=True, exist_ok=True)
    aligned.to_csv(OUTPUT / "aligned_panel.csv", index=False)
    candidate.to_csv(OUTPUT / "alignment_calendar.csv", index=False)
    missing[
        [
            "formation_month",
            "return_month",
            "VIX",
            "missing_asset_count",
            "missing_factor_count",
            "missing_assets",
            "missing_factors",
        ]
    ].to_csv(OUTPUT / "missing_months.csv", index=False)
    audit = {
        "construction": "paper commodity starts/early exits preserved; common 2011-09 endpoint extended to 2025-12",
        "paper_sample_unchanged_at_tolerance": 1e-12,
        "candidate_months": len(candidate),
        "complete_months": len(aligned),
        "missing_months": len(missing),
        "start": aligned.return_month.min().date().isoformat(),
        "end": aligned.return_month.max().date().isoformat(),
        "train_months": train_count,
        "train_end": aligned.iloc[train_count - 1].return_month.date().isoformat(),
        "holdout_months": len(aligned) - train_count,
        "holdout_start": aligned.iloc[train_count].return_month.date().isoformat(),
    }
    (OUTPUT / "input_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
