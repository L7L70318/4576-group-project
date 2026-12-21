"""Trader positioning as a candidate risk source for the commodity SDF.

Two questions, both using public CFTC Legacy reports:

1. Is a hedging-pressure factor (HP) spanned by AVG, CARRY and CMOM, and does
   the SDF need it once those three factors are included?
2. Does aggregate positioning predict the three factors?

Release dates are not reconstructed. Instead, the return in month t only uses
reports dated in month t-REPORT_LAG or earlier. Positions for month t are formed
at the end of month t-1, so a lag of two leaves a full calendar month between the
last report month and formation, which covers the normal Friday release. Returns
formed while reports were delayed by a government shutdown are dropped.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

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
from project.paths import EXTENSION_TABLES, ROOT

from project.paths import study_settings

SETTINGS = study_settings("positioning_factor")
TABLES = EXTENSION_TABLES / "06_positioning"
REPORT_LAG = SETTINGS["report_lag"]
LEG_SIZE = SETTINGS["leg_size"]
# (specification, months averaged in the sort signal, report lag in months).
# The first row is the primary specification; the others are robustness checks.
SPECIFICATIONS = SETTINGS["specifications"]
PREDICTORS = ["hedging_pressure", "noncommercial_share_proposal", "workings_t"]
# Return months whose formation fell in a shutdown backlog of CFTC releases.
SHUTDOWN_RETURN_MONTHS = pd.to_datetime(
    ["2013-11-30", "2019-01-31", "2019-02-28", "2019-03-31", "2025-11-30", "2025-12-31"]
)


def monthly_positioning():
    path = ROOT / "data/processed/cftc_commodity_monthly_report_date.parquet"
    frame = pd.read_parquet(path)
    return frame[["paper_code", "month", *PREDICTORS]]


def lagged_signal(positioning, column, average_months, lag):
    """Signal by return month and commodity. Missing months are never filled."""
    wide = positioning.pivot(index="month", columns="paper_code", values=column)
    calendar = pd.date_range(
        wide.index.min(), wide.index.max() + pd.offsets.MonthEnd(lag), freq="ME"
    )
    wide = wide.reindex(calendar)
    return wide.rolling(average_months, min_periods=average_months).mean().shift(lag)


def hedging_pressure_factor(panel, signal, leg_size=LEG_SIZE):
    """Long commodities with the most net-short hedgers, short the least.

    Membership depends only on formation-time information. A missing return in
    either leg makes the month missing; legs are never reweighted.
    """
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
        rows.append({"date": date, "HP": value, "universe": len(ranked)})
    return pd.DataFrame(rows, columns=["date", "HP", "universe"]).set_index("date")


def drop_shutdowns(frame):
    return frame[~frame.index.isin(SHUTDOWN_RETURN_MONTHS)]


def spanning_row(frame):
    table, _ = time_series_table(frame[["HP"]], frame[FACTORS], "HP_on_three_factors")
    row = table.iloc[0].to_dict()
    values = frame.HP.to_numpy(float)
    variance = long_run_covariance(values, automatic_nw_lags(len(values))) / len(values)
    row["mean_monthly"] = values.mean()
    row["mean_nw_pvalue"] = float(_pvalues(np.array([values.mean()]), variance)[0])
    row["annualized_sharpe"] = values.mean() / values.std(ddof=1) * np.sqrt(12)
    return row


def model_rows(frame, names, labels):
    """Compare the three-factor SDF with and without HP on identical months."""
    rows = []
    for model, factor_names in [("three_factor", FACTORS), ("plus_HP", [*FACTORS, "HP"])]:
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
            "b_HP": np.nan,
            "b_HP_pvalue": np.nan,
            "lambda_HP": np.nan,
            "lambda_HP_shanken_pvalue": np.nan,
            "gmm_converged": gmm.converged,
        }
        if model == "plus_HP":
            row["b_HP"] = gmm.b[-1]
            row["b_HP_pvalue"] = _pvalues(gmm.b, gmm.covariance_b)[-1]
            row["lambda_HP"] = fmb.lambda_estimate[-1]
            row["lambda_HP_shanken_pvalue"] = _pvalues(
                fmb.lambda_estimate, fmb.covariance_shanken
            )[-1]
        rows.append(row)
    return rows


def holm(pvalues):
    """Holm step-down adjusted p-values."""
    values = np.asarray(pvalues, dtype=float)
    order = np.argsort(values)
    scaled = values[order] * (len(values) - np.arange(len(values)))
    adjusted = np.empty_like(values)
    adjusted[order] = np.minimum(np.maximum.accumulate(scaled), 1)
    return adjusted


def predictive_regressions(factors, positioning):
    """Factor return in month t on standardized positioning dated t-REPORT_LAG."""
    aggregate = positioning.groupby("month")[PREDICTORS].mean()
    calendar = pd.date_range(
        aggregate.index.min(),
        aggregate.index.max() + pd.offsets.MonthEnd(REPORT_LAG),
        freq="ME",
    )
    lagged = aggregate.reindex(calendar).shift(REPORT_LAG)
    rows = []
    for predictor in PREDICTORS:
        for factor in FACTORS:
            frame = drop_shutdowns(
                pd.concat([factors[factor], lagged[predictor]], axis=1).dropna()
            )
            x = frame[predictor].to_numpy(float)
            x = (x - x.mean()) / x.std(ddof=0)
            y = frame[factor].to_numpy(float)
            design = np.column_stack([np.ones(len(x)), x])
            beta = np.linalg.lstsq(design, y, rcond=None)[0]
            residual = y - design @ beta
            bread = np.linalg.inv(design.T @ design / len(x))
            lags = automatic_nw_lags(len(x))
            covariance = (
                bread @ long_run_covariance(design * residual[:, None], lags) @ bread / len(x)
            )
            statistic = beta[1] / np.sqrt(covariance[1, 1])
            rows.append(
                {
                    "predictor": predictor,
                    "factor": factor,
                    "n_months": len(x),
                    "start": frame.index.min(),
                    "end": frame.index.max(),
                    "slope_per_sd": beta[1],
                    "nw_t": statistic,
                    "nw_pvalue": 2 * stats.norm.sf(abs(statistic)),
                    "r2_percent": 100 * (1 - residual @ residual / np.sum((y - y.mean()) ** 2)),
                }
            )
    result = pd.DataFrame(rows)
    result["holm_pvalue"] = holm(result.nw_pvalue)
    return result


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    positioning = monthly_positioning()
    spanning, models, series, predictive = [], [], [], []
    for extended, sample_name in [(False, "paper_sample"), (True, "extended_sample")]:
        sample = table_robustness.construct_sample(extended)
        for specification, average_months, lag in SPECIFICATIONS:
            signal = lagged_signal(positioning, "hedging_pressure", average_months, lag)
            factor = drop_shutdowns(hedging_pressure_factor(sample["data"], signal))
            labels = {"sample": sample_name, "spec": specification}
            series.append(factor.reset_index().assign(**labels))
            joined = sample["factors"][FACTORS].join(factor.HP, how="inner").dropna()
            spanning.append(
                {
                    **labels,
                    "start": joined.index.min(),
                    "end": joined.index.max(),
                    **spanning_row(joined),
                }
            )
            for design, names in [
                ("original", sample["original_names"]),
                ("quartile", sample["quartile_names"]),
            ]:
                frame = sample[design].join(factor.HP, how="inner").dropna()
                models += model_rows(frame, names, {**labels, "asset_design": design})
        predictive.append(
            predictive_regressions(sample["factors"], positioning).assign(sample=sample_name)
        )

    outputs = {
        "hp_factor_returns": pd.concat(series),
        "hp_spanning": pd.DataFrame(spanning),
        "hp_model_comparison": pd.DataFrame(models),
        "predictive_regressions": pd.concat(predictive),
    }
    for name, table in outputs.items():
        table.to_csv(TABLES / f"{name}.csv", index=False)
        if name != "hp_factor_returns":
            print(f"\n{name}\n{table.to_string(index=False)}")


if __name__ == "__main__":
    main()
