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

Tests fixed before estimation (the primary specification unless noted):

- Out of sample: the paper's sample ends in 2011-09, and basis-momentum was first
  presented publicly in 2015, so 2016-01 onward is post-publication.
- Decay: the factor (and its alpha) regressed on a post-publication dummy.
- Volatility: following the paper's Table 8, the factor, its long and short legs
  and CARRY regressed on same-month innovations in the equity-volatility proxy
  and in VIX.
- Commodity volatility: following Boons and Prado (Section 4.2), the same
  regressions on innovations in aggregate commodity variance (squared daily
  returns of an equal-weighted index of the held contracts, summed over the
  month) and average commodity variance (each commodity's sum of squared daily
  returns, averaged across commodities). Both series are winsorized at 1% and
  99% and standardized before differencing. As their second test, the factor is
  also regressed on the previous month's variance level.
- Inference: Newey-West t-statistics, plus a studentized circular block
  bootstrap (12-month blocks, 999 draws) that imposes the null on the tested
  coefficient.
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
from project.paths import EXTENSION_TABLES, ROOT, load_config

from project.paths import study_settings

SETTINGS = study_settings("basis_momentum")
TABLES = EXTENSION_TABLES / "06_basis_momentum"
PAPER_END = pd.Timestamp(SETTINGS["paper_end"])
PUBLICATION_START = pd.Timestamp(SETTINGS["post_publication_start"])
BOOTSTRAP_DRAWS = SETTINGS["bootstrap_draws"]
BLOCK_MONTHS = SETTINGS["block_months"]
SEED = SETTINGS["seed"]
PERIODS = [
    ("paper_sample", None, PAPER_END),
    ("post_paper", PAPER_END + pd.offsets.MonthEnd(1), None),
    ("pre_publication", None, PUBLICATION_START - pd.offsets.MonthEnd(1)),
    ("post_publication", PUBLICATION_START, None),
]
# (specification, lookback months, commodities per leg). The first row is the
# primary specification; the others are robustness checks.
SPECIFICATIONS = SETTINGS["specifications"]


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
        long_leg = long.excess_return.mean(skipna=False)
        short_leg = -short.excess_return.mean(skipna=False)
        rows.append(
            {
                "date": date,
                "BM": long_leg + short_leg,
                "BM_long": long_leg,
                "BM_short": short_leg,
                "universe": len(ranked),
            }
        )
    columns = ["date", "BM", "BM_long", "BM_short", "universe"]
    return pd.DataFrame(rows, columns=columns).set_index("date")


def ols_nw(y, design):
    """OLS coefficients and Newey-West t-statistics."""
    nobs = len(y)
    beta = np.linalg.lstsq(design, y, rcond=None)[0]
    residual = y - design @ beta
    bread = np.linalg.pinv(design.T @ design / nobs)
    scores = design * residual[:, None]
    covariance = bread @ long_run_covariance(scores, automatic_nw_lags(nobs)) @ bread / nobs
    return beta, beta / np.sqrt(np.diag(covariance))


def bootstrap_pvalue(y, design, column, rng, draws=BOOTSTRAP_DRAWS, block=BLOCK_MONTHS):
    """Two-sided studentized block-bootstrap p-value for one coefficient.

    The tested coefficient is removed from y, so resampled data satisfy the
    null; whole rows are resampled in circular blocks to keep serial and
    cross-sectional dependence.
    """
    beta, t_values = ols_nw(y, design)
    null_y = y - design[:, column] * beta[column]
    nobs = len(y)
    exceed = 0
    for _ in range(draws):
        starts = rng.integers(0, nobs, size=int(np.ceil(nobs / block)))
        index = ((starts[:, None] + np.arange(block)) % nobs).ravel()[:nobs]
        _, t_star = ols_nw(null_y[index], design[index])
        exceed += abs(t_star[column]) >= abs(t_values[column])
    return (1 + exceed) / (draws + 1)


def coefficient_row(frame, outcome, regressors, tested, rng):
    """One regression, reporting the tested coefficient with both p-values."""
    y = frame[outcome].to_numpy(float)
    design = np.column_stack([np.ones(len(frame)), frame[regressors].to_numpy(float)])
    names = ["intercept", *regressors]
    column = names.index(tested)
    beta, t_values = ols_nw(y, design)
    return {
        "outcome": outcome,
        "regressors": "+".join(regressors) if regressors else "none",
        "tested": tested,
        "n_months": len(frame),
        "start": frame.index.min(),
        "end": frame.index.max(),
        "estimate": beta[column],
        "nw_t": t_values[column],
        "nw_pvalue": 2 * stats.norm.sf(abs(t_values[column])),
        "bootstrap_pvalue": bootstrap_pvalue(y, design, column, rng),
    }


def period_slice(frame, start, end):
    if start is not None:
        frame = frame[frame.index >= start]
    if end is not None:
        frame = frame[frame.index <= end]
    return frame


def out_of_sample_rows(joined, rng):
    """Premium and alpha in each period, then the change after publication."""
    rows = []
    for period, start, end in PERIODS:
        frame = period_slice(joined, start, end)
        for regressors, tested in [([], "intercept"), (FACTORS, "intercept")]:
            row = coefficient_row(frame, "BM", regressors, tested, rng)
            row["statistic"] = "alpha" if regressors else "mean"
            rows.append({"period": period, **row})
    decay = joined.assign(POST_PUBLICATION=(joined.index >= PUBLICATION_START).astype(float))
    for regressors, statistic in [
        (["POST_PUBLICATION"], "mean_change"),
        ([*FACTORS, "POST_PUBLICATION"], "alpha_change"),
    ]:
        row = coefficient_row(decay, "BM", regressors, "POST_PUBLICATION", rng)
        rows.append({"period": "full_extended", **row, "statistic": statistic})
    return rows


def volatility_rows(joined, volatility, rng):
    """Table 8 style: factor returns on same-month volatility innovations."""
    rows = []
    for innovation in volatility.columns:
        frame = joined.join(volatility[innovation], how="inner").dropna(
            subset=["BM", "BM_long", "BM_short", "CARRY", innovation]
        )
        for outcome in ["BM", "BM_long", "BM_short", "CARRY"]:
            row = coefficient_row(frame, outcome, [innovation], innovation, rng)
            row["shock_sd_matched"] = frame[innovation].std(ddof=1)
            row["shock_sd_calendar"] = volatility.loc[frame.index.min():frame.index.max(), innovation].std(ddof=1)
            rows.append(row)
    return rows


def load_daily_settlements():
    """Daily settlement prices of every downloaded contract."""
    sample = load_config()["sample"]
    folder = ROOT / "data/raw/wrds_contracts" / (
        f"{sample['download_start']}_{sample['proposed_wrds_end']}"
    )
    frames = [
        pd.read_parquet(path, columns=["futcode", "date", "settlement"])
        for path in sorted(folder.glob("contrcode=*.parquet"))
    ]
    if not frames:
        raise FileNotFoundError(f"No daily WRDS contract partitions found in {folder}")
    daily = pd.concat(frames, ignore_index=True)
    daily["date"] = pd.to_datetime(daily.date)
    return daily[daily.settlement.gt(0)].drop_duplicates(["futcode", "date"], keep="last")


def held_daily_returns(panel, daily):
    """Daily returns of the contract the replication holds in each month.

    The held futcode is fixed from the formation date to the month end, so the
    returns never span a roll. The first return is measured from the formation
    date's settlement.
    """
    held = panel.loc[
        panel.mapping_status.eq("verified") & panel.selected_futcode.notna(),
        ["paper_code", "formation_date", "date", "selected_futcode"],
    ].rename(columns={"date": "month", "selected_futcode": "futcode"})
    held["futcode"] = held.futcode.astype("int64")
    quotes = daily.merge(held, on="futcode")
    quotes = quotes[quotes.date.ge(quotes.formation_date) & quotes.date.le(quotes.month)]
    quotes = quotes.sort_values(["paper_code", "month", "date"])
    quotes["ret"] = quotes.groupby(["paper_code", "month"]).settlement.pct_change()
    return quotes.dropna(subset=["ret"])[["paper_code", "month", "date", "ret"]]


def commodity_variance(returns, min_days=10):
    """Monthly aggregate and average commodity variance, winsorized and standardized."""
    per = returns.assign(squared=returns.ret**2).groupby(["paper_code", "month"]).agg(
        days=("ret", "count"), variance=("squared", "sum")
    )
    per = per[per.days.ge(min_days)]
    kept = returns.set_index(["paper_code", "month"]).loc[per.index].reset_index()
    index_return = kept.groupby(["month", "date"]).ret.mean()
    levels = pd.DataFrame(
        {
            "VAR_COMMODITY_MKT": (index_return**2).groupby("month").sum(),
            "VAR_COMMODITY_AVG": per.variance.groupby("month").mean(),
        }
    )
    levels = levels.reindex(pd.date_range(levels.index.min(), levels.index.max(), freq="ME"))

    def standardize(series):
        clipped = series.clip(series.quantile(0.01), series.quantile(0.99))
        return (clipped - clipped.mean()) / clipped.std(ddof=1)

    return levels.apply(standardize)


def predictive_rows(joined, levels, rng):
    """Boons and Prado Table 8 Panel A at k = 1: return on last month's variance."""
    lagged = levels.shift(1)
    rows = []
    for level in lagged.columns:
        frame = joined.join(lagged[level], how="inner").dropna(subset=["BM", "CARRY", level])
        for outcome in ["BM", "CARRY"]:
            rows.append(coefficient_row(frame, outcome, [level], level, rng))
    return rows


def slide12_comparison(scaled, chart):
    """Compare slide values with the same regression under two disclosed SD masks."""
    primary = scaled[scaled.spec.eq("bm12_k5")].set_index(["sample", "tested", "outcome"])
    outcomes = {"Basis-momentum": "BM", "CARRY": "CARRY", "Long position": "BM_long",
                "Short position": "BM_short"}
    variances = {"Aggregate variance": "DELTA_VAR_COMMODITY_MKT",
                 "Average variance": "DELTA_VAR_COMMODITY_AVG"}
    rows = []
    for point in chart.itertuples():
        row = {"figure": point.figure, "series": point.series, "category": point.category,
               "slide_value": point.workbook_numeric_value, "units": point.units}
        if point.series == "Boons and Porras Prado":
            rows.append({**row, "source": "published comparison transcribed from slide"})
            continue
        if point.figure == 8:
            innovation = {"Commodity volatility": "DELTA_VAR_COMMODITY_MKT",
                          "Equity volatility": "DELTA_VOL_EQUITY"}[point.series]
            fitted = primary.loc["paper_sample", innovation, outcomes[point.category]]
            matched, calendar = fitted.return_change_monthly_pct, fitted.calendar_monthly_pct
            digits = 2
        else:
            sample = {"Ours, 1975–2011": "paper_sample", "Ours, 1975–2025": "extended_sample"}[point.series]
            fitted = primary.loc[sample, variances[point.category], "BM"]
            matched, calendar = fitted.return_change_annual_pct, fitted.calendar_annual_pct
            digits = 1
        rows.append({**row, "source": "re-estimated primary regression", "n_months": fitted.n_months,
                     "matched_sd_effect": matched, "calendar_sd_effect": calendar,
                     "calendar_matches_display": round(calendar, digits) == round(row["slide_value"], digits)})
    return pd.DataFrame(rows)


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

    equity = pd.read_parquet(ROOT / "data/processed/equity_volatility_monthly.parquet")
    vix = pd.read_parquet(ROOT / "data/processed/vix_monthly.parquet").set_index("date").vix
    volatility = pd.concat(
        [
            equity["delta_vol_equity_g20_proxy"].rename("DELTA_VOL_EQUITY"),
            vix.diff().rename("DELTA_VIX"),
        ],
        axis=1,
    )
    volatility.index = pd.to_datetime(volatility.index)
    levels = commodity_variance(held_daily_returns(panel, load_daily_settlements()))
    levels.rename_axis("date").reset_index().to_csv(
        TABLES / "commodity_variance_monthly.csv", index=False
    )
    volatility = volatility.join(levels.diff().add_prefix("DELTA_"), how="outer")

    rng = np.random.default_rng(SEED)
    spanning, models, series, out_of_sample, volatility_tests = [], [], [], [], []
    predictive = []
    for extended, sample_name in [(False, "paper_sample"), (True, "extended_sample")]:
        sample = table_robustness.construct_sample(extended)
        for specification, lookback, leg_size in SPECIFICATIONS:
            signal = basis_momentum_signal(held, lookback)
            factor = long_short_factor(sample["data"], signal, leg_size)
            labels = {"sample": sample_name, "spec": specification}
            series.append(factor.reset_index().assign(**labels))
            legs = sample["factors"][FACTORS].join(
                factor[["BM", "BM_long", "BM_short"]], how="inner"
            )
            for row in volatility_rows(legs, volatility, rng):
                volatility_tests.append({**labels, **row})
            for row in predictive_rows(legs, levels, rng):
                predictive.append({**labels, **row})
            joined = legs[[*FACTORS, "BM"]].dropna()
            if extended:
                for row in out_of_sample_rows(joined, rng):
                    out_of_sample.append({"spec": specification, **row})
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

    exposure = pd.DataFrame(volatility_tests)
    scaled = exposure.copy()
    scaled["return_change_monthly_pct"] = scaled.estimate * scaled.shock_sd_matched * 100
    scaled["return_change_annual_pct"] = scaled.return_change_monthly_pct * 12
    scaled["calendar_monthly_pct"] = scaled.estimate * scaled.shock_sd_calendar * 100
    scaled["calendar_annual_pct"] = scaled.calendar_monthly_pct * 12
    outputs = {
        "bm_factor_returns": pd.concat(series),
        "bm_spanning": pd.DataFrame(spanning),
        "bm_model_comparison": pd.DataFrame(models),
        "bm_out_of_sample": pd.DataFrame(out_of_sample),
        "bm_volatility_exposure": exposure.drop(columns=["shock_sd_matched", "shock_sd_calendar"]),
        "bm_volatility_shock_effects": scaled,
        "slide12_reconciliation": slide12_comparison(
            scaled, pd.read_csv(ROOT / "report/slide12_chart_inputs.csv")
        ),
        "bm_volatility_prediction": pd.DataFrame(predictive),
    }
    for name, table in outputs.items():
        table.to_csv(TABLES / f"{name}.csv", index=False)
        if name != "bm_factor_returns":
            print(f"\n{name}\n{table.to_string(index=False)}")


if __name__ == "__main__":
    main()
