"""Cache month-end VIX and align it to the existing Extension 2 inputs.

This audit uses only the Python standard library so it can run even before the
project's scientific Python environment has been repaired.  Existing
replication outputs are read-only; all generated files go to data/extension2
or results/extension/dynamic_sdf/paper.
"""

from __future__ import annotations

import calendar
import csv
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

from project.paths import ROOT
VIX_DAILY = ROOT / "data/raw/auxiliary/vix.csv"
ASSETS = (
    ROOT
    / "results/replication/tables/asset_pricing/monthly_test_asset_returns.csv"
)
FACTORS = ROOT / "results/replication/tables/asset_pricing/monthly_factor_returns.csv"
VIX_MONTHLY = ROOT / "data/interim/h5_vix_monthly.csv"
OUTPUT = ROOT / "results/extension/dynamic_sdf/paper"

ASSET_COLUMNS = [
    "P1", "P2", "P3", "P4", "Q1", "Q2", "Q3", "Q4", "Q5",
    "Agriculture", "Livestock", "Metal",
]
FACTOR_COLUMNS = ["AVG", "CARRY", "CMOM"]


def month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def following_month(value: date) -> date:
    year = value.year + (value.month == 12)
    month = 1 if value.month == 12 else value.month + 1
    return month_end(year, month)


def month_range(start: date, end: date):
    current = month_end(start.year, start.month)
    while current <= end:
        yield current
        current = following_month(current)


def parse_return_file(path: Path, required: list[str]) -> dict[date, dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        missing = set(required + ["date"]) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing columns: {sorted(missing)}")
        result: dict[date, dict[str, str]] = {}
        for row in reader:
            key = date.fromisoformat(row["date"])
            if key != month_end(key.year, key.month):
                raise ValueError(f"Non-month-end return date in {path}: {key}")
            if key in result:
                raise ValueError(f"Duplicate return month in {path}: {key}")
            result[key] = {column: row[column].strip() for column in required}
    return result


def parse_vix_daily(path: Path) -> tuple[dict[date, tuple[date, str]], int]:
    monthly: dict[date, tuple[date, str]] = {}
    rows = 0
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        missing = {"DATE", "CLOSE"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing columns: {sorted(missing)}")
        seen_dates: set[date] = set()
        for row in reader:
            observation = datetime.strptime(row["DATE"].strip(), "%m/%d/%Y").date()
            if observation in seen_dates:
                raise ValueError(f"Duplicate VIX observation date: {observation}")
            seen_dates.add(observation)
            close = row["CLOSE"].strip()
            if not close:
                continue
            float(close)
            rows += 1
            formation = month_end(observation.year, observation.month)
            if formation not in monthly or observation > monthly[formation][0]:
                monthly[formation] = (observation, close)
    return monthly, rows


def write_csv(path: Path, fieldnames: list[str], rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    for path in [VIX_DAILY, ASSETS, FACTORS]:
        if not path.exists():
            raise FileNotFoundError(path)

    assets = parse_return_file(ASSETS, ASSET_COLUMNS)
    factors = parse_return_file(FACTORS, FACTOR_COLUMNS)
    vix, vix_daily_rows = parse_vix_daily(VIX_DAILY)

    monthly_rows = [
        {
            "formation_month": formation.isoformat(),
            "observation_date": observation.isoformat(),
            "VIX": close,
            "source": "CBOE VIX_History.csv",
        }
        for formation, (observation, close) in sorted(vix.items())
    ]
    write_csv(
        VIX_MONTHLY,
        ["formation_month", "observation_date", "VIX", "source"],
        monthly_rows,
    )

    first_return = max(min(assets), min(factors), following_month(min(vix)))
    last_return = min(max(assets), max(factors), following_month(max(vix)))
    calendar_rows = []
    aligned_rows = []
    missing_rows = []
    for return_month in month_range(first_return, last_return):
        formation_month = month_end(
            return_month.year - (return_month.month == 1),
            12 if return_month.month == 1 else return_month.month - 1,
        )
        asset_row = assets.get(return_month, {})
        factor_row = factors.get(return_month, {})
        vix_row = vix.get(formation_month)
        missing_assets = [c for c in ASSET_COLUMNS if not asset_row.get(c, "")]
        missing_factors = [c for c in FACTOR_COLUMNS if not factor_row.get(c, "")]
        missing_vix = vix_row is None
        complete = not missing_assets and not missing_factors and not missing_vix
        audit_row = {
            "formation_month": formation_month.isoformat(),
            "return_month": return_month.isoformat(),
            "assets_row_present": return_month in assets,
            "factors_row_present": return_month in factors,
            "vix_month_present": not missing_vix,
            "missing_asset_count": len(missing_assets),
            "missing_factor_count": len(missing_factors),
            "complete_case": complete,
        }
        calendar_rows.append(audit_row)
        if not complete:
            missing_rows.append(
                {
                    **audit_row,
                    "missing_assets": "|".join(missing_assets),
                    "missing_factors": "|".join(missing_factors),
                    "missing_vix": missing_vix,
                }
            )
            continue
        observation, close = vix_row
        aligned_rows.append(
            {
                "formation_month": formation_month.isoformat(),
                "vix_observation_date": observation.isoformat(),
                "VIX": close,
                "return_month": return_month.isoformat(),
                **{column: asset_row[column] for column in ASSET_COLUMNS},
                **{column: factor_row[column] for column in FACTOR_COLUMNS},
            }
        )

    train_count = int(len(aligned_rows) * 2 / 3)
    for index, row in enumerate(aligned_rows):
        row["proposed_split"] = "train" if index < train_count else "holdout"

    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_csv(
        OUTPUT / "alignment_calendar.csv",
        list(calendar_rows[0]),
        calendar_rows,
    )
    write_csv(
        OUTPUT / "missing_months.csv",
        list(missing_rows[0]) if missing_rows else ["formation_month", "return_month"],
        missing_rows,
    )
    aligned_fields = [
        "formation_month", "vix_observation_date", "VIX", "return_month",
        *ASSET_COLUMNS, *FACTOR_COLUMNS, "proposed_split",
    ]
    write_csv(OUTPUT / "aligned_panel.csv", aligned_fields, aligned_rows)

    summary_rows = [
        {"stage": "asset_source", "months": len(assets), "start": min(assets), "end": max(assets)},
        {"stage": "factor_source", "months": len(factors), "start": min(factors), "end": max(factors)},
        {"stage": "vix_monthly_source", "months": len(vix), "start": min(vix), "end": max(vix)},
        {"stage": "candidate_overlap_calendar", "months": len(calendar_rows), "start": first_return, "end": last_return},
        {"stage": "complete_aligned", "months": len(aligned_rows), "start": aligned_rows[0]["return_month"], "end": aligned_rows[-1]["return_month"]},
        {"stage": "proposed_train", "months": train_count, "start": aligned_rows[0]["return_month"], "end": aligned_rows[train_count - 1]["return_month"]},
        {"stage": "proposed_holdout", "months": len(aligned_rows) - train_count, "start": aligned_rows[train_count]["return_month"], "end": aligned_rows[-1]["return_month"]},
    ]
    write_csv(OUTPUT / "sample_audit.csv", ["stage", "months", "start", "end"], summary_rows)

    missing_asset_months = sum(row["missing_asset_count"] > 0 for row in calendar_rows)
    missing_factor_months = sum(row["missing_factor_count"] > 0 for row in calendar_rows)
    missing_vix_months = sum(not row["vix_month_present"] for row in calendar_rows)
    input_audit = {
        "return_definition": "same-futures-contract month-end price return; portfolio weighted sum",
        "return_units": "decimal (0.01 = 1%)",
        "asset_path": str(ASSETS.relative_to(ROOT)),
        "factor_path": str(FACTORS.relative_to(ROOT)),
        "vix_daily_path": str(VIX_DAILY.relative_to(ROOT)),
        "vix_monthly_path": str(VIX_MONTHLY.relative_to(ROOT)),
        "vix_source_url": "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
        "vix_daily_sha256": hashlib.sha256(VIX_DAILY.read_bytes()).hexdigest(),
        "vix_daily_rows": vix_daily_rows,
        "candidate_calendar_months": len(calendar_rows),
        "complete_aligned_months": len(aligned_rows),
        "months_missing_any_asset": missing_asset_months,
        "months_missing_any_factor": missing_factor_months,
        "months_missing_lagged_vix": missing_vix_months,
        "common_mask_rule": "all 12 assets + AVG/CARRY/CMOM + prior-calendar-month VIX",
        "vix_alignment_rule": "last observed trading day in formation month mapped to next calendar return month",
    }
    (OUTPUT / "input_audit.json").write_text(
        json.dumps(input_audit, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(input_audit, indent=2))
    print(f"aligned return months: {aligned_rows[0]['return_month']} to {aligned_rows[-1]['return_month']}")
    print(f"proposed train/holdout: {train_count}/{len(aligned_rows) - train_count}")


if __name__ == "__main__":
    main()
