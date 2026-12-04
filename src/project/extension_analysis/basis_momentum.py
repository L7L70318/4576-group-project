"""Basis-momentum (Boons and Prado, 2019) as a rival to CARRY and CMOM.

Basis-momentum is the past return of the first-held contract minus the past
return of the next contract on the same curve. It measures how the slope of the
futures curve has been changing, while CARRY measures its current level.

Contract mapping to this project's conventions:

- N1 is the contract the replication already holds: the first contract from
  rank two onward that stays safe through the next month end.
- N2 is the next contract after N1 that passes the same safety rules.

Both are held from one month end to the next with the same futcode, so the
returns use the same quote-age and price filters as the replication. The signal
for return month t uses returns from months t-L to t-1 only, and needs all L of
them. The factor is long the K highest-signal commodities and short the K lowest,
and its return is the N1 return, as for CARRY and CMOM.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from project.asset_pricing import (
    FACTORS,
    _pvalues,
    automatic_nw_lags,
    estimate_gmm,
    fama_macbeth,
    long_run_covariance,
    time_series_table,
)
from project.extension_analysis import table_robustness
from project.paths import EXTENSION_TABLES, ROOT, load_config

TABLES = EXTENSION_TABLES / "06_basis_momentum"
PAPER_END = pd.Timestamp("2011-09-30")
# (specification, lookback months, commodities per leg). The first row is the
# primary specification; the others are robustness checks.
SPECIFICATIONS = [
    ("bm12_k5", 12, 5),
    ("bm12_k3", 12, 3),
    ("bm6_k5", 6, 5),
]


def next_contract_returns(snapshot, panel, max_quote_age):
    """Hold N1 and N2 for one month using the replication's safety rules."""
    used = panel[["paper_code", "contrcode", "formation_date"]].drop_duplicates()
    rows = []
    for (code, date), quotes in snapshot.groupby(["contrcode", "date"], sort=True):
        quotes = quotes[
            quotes.maturity.notna()
            & quotes.expiry.gt(date)
            & quotes.settlement.gt(0)
            & quotes.quote_age_days.le(max_quote_age)
        ].sort_values(["maturity", "futcode"])
        exit_date = date + pd.offsets.MonthEnd(1)
        later = quotes.iloc[1:]
        safe = later[later.notice_cutoff.gt(exit_date) & later.expiry.gt(exit_date)]
        if len(quotes) < 2 or safe.empty:
            continue
        row = {
            "contrcode": int(code),
            "formation_date": date,
            "date": exit_date,
            "n1_futcode": int(safe.futcode.iloc[0]),
            "n1_entry": safe.settlement.iloc[0],
            "n2_futcode": np.nan,
            "n2_entry": np.nan,
        }
        if len(safe) > 1:
            row.update(n2_futcode=int(safe.futcode.iloc[1]), n2_entry=safe.settlement.iloc[1])
        rows.append(row)
    held = pd.DataFrame(rows).merge(used, on=["contrcode", "formation_date"], validate="one_to_one")
    exits = snapshot.loc[
        snapshot.settlement.gt(0) & snapshot.quote_age_days.le(max_quote_age),
        ["futcode", "date", "settlement"],
    ]
    for leg in ["n1", "n2"]:
        leg_exits = exits.rename(columns={"futcode": f"{leg}_futcode", "settlement": f"{leg}_exit"})
        held = held.merge(leg_exits, on=[f"{leg}_futcode", "date"], how="left", validate="many_to_one")
        held[f"{leg}_return"] = held[f"{leg}_exit"] / held[f"{leg}_entry"] - 1
    return held


def basis_momentum_signal(held, lookback):
    """Signal by return month, from the previous `lookback` complete months."""
    signals = []
    for leg in ["n1", "n2"]:
        wide = held.pivot(index="date", columns="paper_code", values=f"{leg}_return")
        wide = wide.reindex(pd.date_range(wide.index.min(), wide.index.max(), freq="ME"))
        cumulative = (1 + wide).shift(1).rolling(lookback, min_periods=lookback).apply(
            np.prod, raw=True
        )
        signals.append(cumulative - 1)
    return signals[0] - signals[1]


def long_short_factor(panel, signal, leg_size):
    """Long the highest-signal commodities, short the lowest; never reweighted."""
    universe = panel[panel.mapping_status.eq("verified") & panel.selected_futcode.notna()]
    rows = []
    for date, group in universe.groupby("date"):
        if date not in signal.index:
            continue
        ranked = group.assign(signal=group.paper_code.map(signal.loc[date]))
        ranked = ranked.dropna(subset=["signal"]).sort_values(["signal", "paper_code"])
        if len(ranked) < 2 * leg_size:
            continue
        short, long = ranked.head(leg_size), ranked.tail(leg_size)
        value = long.excess_return.mean(skipna=False) - short.excess_return.mean(skipna=False)
        rows.append({"date": date, "BM": value, "universe": len(ranked)})
    return pd.DataFrame(rows, columns=["date", "BM", "universe"]).set_index("date")


def spanning_row(frame):
    table, _ = time_series_table(frame[["BM"]], frame[FACTORS], "BM_on_three_factors")
    row = table.iloc[0].to_dict()
    values = frame.BM.to_numpy(float)
    variance = long_run_covariance(values, automatic_nw_lags(len(values))) / len(values)
    row["mean_monthly"] = values.mean()
    row["mean_nw_pvalue"] = float(_pvalues(np.array([values.mean()]), variance)[0])
    row["annualized_sharpe"] = values.mean() / values.std(ddof=1) * np.sqrt(12)
    return row


def model_rows(frame, names, labels):
    """Compare the three-factor SDF with and without BM on identical months."""
    rows = []
    for model, factor_names in [("three_factor", FACTORS), ("plus_BM", [*FACTORS, "BM"])]:
        fmb = fama_macbeth(frame[names], frame[factor_names])
        _, gmm = estimate_gmm(frame[names], frame[factor_names])
        row = {
            **labels,
            "model": model,
            "n_months": len(frame),
            "start": frame.index.min(),
            "end": frame.index.max(),
            "r2_ols_percent": fmb.r2_ols * 100,
            "r2_gls_percent": fmb.r2_gls * 100,
            "gmm_j": gmm.j_statistic,
            "gmm_j_asymptotic_pvalue": gmm.j_pvalue,
            "b_BM": np.nan,
            "b_BM_pvalue": np.nan,
            "lambda_BM": np.nan,
            "lambda_BM_shanken_pvalue": np.nan,
            "gmm_converged": gmm.converged,
        }
        if model == "plus_BM":
            row["b_BM"] = gmm.b[-1]
            row["b_BM_pvalue"] = _pvalues(gmm.b, gmm.covariance_b)[-1]
            row["lambda_BM"] = fmb.lambda_estimate[-1]
            row["lambda_BM_shanken_pvalue"] = _pvalues(
                fmb.lambda_estimate, fmb.covariance_shanken
            )[-1]
        rows.append(row)
    return rows


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    max_quote_age = load_config()["data_preparation"]["max_quote_age_days"]
    snapshot = pd.read_parquet(ROOT / "data/interim/wrds_month_end_contracts.parquet")
    panel = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    held = next_contract_returns(snapshot, panel, max_quote_age)

    check = held.merge(
        panel[["paper_code", "date", "selected_futcode", "excess_return"]],
        on=["paper_code", "date"],
        validate="one_to_one",
    )
    audit = pd.DataFrame(
        [
            {
                "rows": len(check),
                "n1_equals_replication_contract": check.n1_futcode.eq(check.selected_futcode).mean(),
                "n1_return_max_abs_difference": (check.n1_return - check.excess_return).abs().max(),
                "n2_available_share": check.n2_return.notna().mean(),
            }
        ]
    )
    audit.to_csv(TABLES / "contract_audit.csv", index=False)
    print(audit.to_string(index=False))

    spanning, models, series = [], [], []
    for extended, sample_name in [(False, "paper_sample"), (True, "extended_sample")]:
        sample = table_robustness.construct_sample(extended)
        for specification, lookback, leg_size in SPECIFICATIONS:
            signal = basis_momentum_signal(held, lookback)
            factor = long_short_factor(sample["data"], signal, leg_size)
            labels = {"sample": sample_name, "spec": specification}
            series.append(factor.reset_index().assign(**labels))
            joined = sample["factors"][FACTORS].join(factor.BM, how="inner").dropna()
            subsamples = [(sample_name, joined)]
            if extended:
                subsamples.append(("post_paper", joined.loc[joined.index > PAPER_END]))
            for subsample_name, frame in subsamples:
                spanning.append(
                    {
                        "sample": subsample_name,
                        "spec": specification,
                        "start": frame.index.min(),
                        "end": frame.index.max(),
                        **spanning_row(frame),
                    }
                )
            for design, names in [
                ("original", sample["original_names"]),
                ("quartile", sample["quartile_names"]),
            ]:
                frame = sample[design].join(factor.BM, how="inner").dropna()
                models += model_rows(frame, names, {**labels, "asset_design": design})

    outputs = {
        "bm_factor_returns": pd.concat(series),
        "bm_spanning": pd.DataFrame(spanning),
        "bm_model_comparison": pd.DataFrame(models),
    }
    for name, table in outputs.items():
        table.to_csv(TABLES / f"{name}.csv", index=False)
        if name != "bm_factor_returns":
            print(f"\n{name}\n{table.to_string(index=False)}")


if __name__ == "__main__":
    main()
