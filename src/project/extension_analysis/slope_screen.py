"""Low-cost screens for nonlinear, conditional, and curve-dynamics explanations.

These are diagnostics rather than final specification tests.  They deliberately
reuse the existing commodity panel and keep the original 12 test assets fixed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from project.asset_pricing import (
    FACTORS,
    TEST_ASSETS,
    automatic_nw_lags,
    estimate_gmm,
    long_run_covariance,
)
from project.extension_analysis import concentration
from project.paths import EXTENSION_TABLES, ROOT, load_config

TABLES = EXTENSION_TABLES / "07_slope_screen"
REGION_START = pd.Timestamp("2003-01-31")
REGION_END = pd.Timestamp("2014-12-31")


def hac_mean_test(values: np.ndarray) -> dict[str, float]:
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if len(values) < 12:
        return {
            "estimate": np.nan,
            "hac_standard_error": np.nan,
            "t_statistic": np.nan,
            "pvalue": np.nan,
            "months": len(values),
            "nw_lags": np.nan,
        }
    nlags = automatic_nw_lags(len(values))
    variance = float(long_run_covariance(values[:, None], nlags)[0, 0] / len(values))
    standard_error = np.sqrt(max(variance, 0.0))
    estimate = float(values.mean())
    statistic = estimate / standard_error if standard_error > 0 else np.nan
    return {
        "estimate": estimate,
        "hac_standard_error": standard_error,
        "t_statistic": statistic,
        "pvalue": float(2 * stats.norm.sf(abs(statistic))),
        "months": len(values),
        "nw_lags": nlags,
    }


def fixed_sdf(common: pd.DataFrame, factors: list[str]) -> tuple[pd.Series, object]:
    _, result = estimate_gmm(common[TEST_ASSETS], common[factors])
    centered = common[factors] - common[factors].mean()
    sdf = pd.Series(1 - centered.to_numpy(float) @ result.b, index=common.index, name="sdf")
    return sdf, result


def commodity_moment_panel(data: pd.DataFrame, common: pd.DataFrame) -> pd.DataFrame:
    sdf, _ = fixed_sdf(common, FACTORS)
    sample = data[
        data.mapping_status.eq("verified")
        & data.selected_futcode.notna()
        & data.slope.notna()
        & data.excess_return.notna()
    ][["date", "paper_code", "sector", "slope", "excess_return"]].copy()
    sample = sample.merge(sdf.rename_axis("date").reset_index(), on="date", how="inner")
    sample["pricing_moment"] = sample.excess_return * sample.sdf
    return sample


def _cross_sectional_coefficients(panel: pd.DataFrame, outcome: str, specification: str):
    rows = []
    for date, group in panel.groupby("date"):
        group = group.dropna(subset=[outcome, "slope"])
        if len(group) < 10 or group.slope.std(ddof=0) <= 0:
            continue
        z = (group.slope.to_numpy(float) - group.slope.mean()) / group.slope.std(ddof=0)
        if specification == "quadratic":
            nonlinear = z**2 - np.mean(z**2)
        elif specification == "extreme_backwardation_hinge":
            nonlinear = np.minimum(z + 0.67448975, 0.0)
        else:
            raise ValueError(specification)
        design = np.column_stack([np.ones(len(group)), z, nonlinear])
        if np.linalg.matrix_rank(design) < design.shape[1]:
            continue
        coefficients = np.linalg.lstsq(design, group[outcome].to_numpy(float), rcond=None)[0]
        rows.append(
            {
                "date": date,
                "linear_slope": coefficients[1],
                "nonlinear_term": coefficients[2],
                "observations": len(group),
            }
        )
    return pd.DataFrame(rows)


def nonlinearity_screen(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    tests = []
    periods = {
        "full": panel,
        "rejection_region_2003_2014": panel[panel.date.between(REGION_START, REGION_END)],
    }
    for period, sample in periods.items():
        for outcome in ["excess_return", "pricing_moment"]:
            for specification in ["quadratic", "extreme_backwardation_hinge"]:
                monthly = _cross_sectional_coefficients(sample, outcome, specification)
                for coefficient in ["linear_slope", "nonlinear_term"]:
                    result = hac_mean_test(monthly[coefficient].to_numpy(float))
                    tests.append(
                        {
                            "period": period,
                            "outcome": outcome,
                            "specification": specification,
                            "coefficient": coefficient,
                            **result,
                            "estimate_bp": result["estimate"] * 10_000,
                            "mean_commodities_per_month": monthly.observations.mean(),
                        }
                    )

    binned = panel.copy()
    binned["slope_bin"] = binned.groupby("date").slope.transform(
        lambda values: np.ceil(values.rank(method="first", pct=True) * 5).clip(1, 5)
    )
    monthly_bins = (
        binned.groupby(["date", "slope_bin"])[["slope", "excess_return", "pricing_moment"]]
        .mean()
        .reset_index()
    )
    rows = []
    for slope_bin, group in monthly_bins.groupby("slope_bin"):
        row = {
            "slope_bin": int(slope_bin),
            "interpretation": "most_backwardated" if slope_bin == 1 else (
                "most_contango" if slope_bin == 5 else "intermediate"
            ),
            "mean_slope": group.slope.mean(),
        }
        for outcome in ["excess_return", "pricing_moment"]:
            result = hac_mean_test(group[outcome].to_numpy(float))
            row[f"{outcome}_mean_bp"] = result["estimate"] * 10_000
            row[f"{outcome}_pvalue"] = result["pvalue"]
            row[f"{outcome}_months"] = result["months"]
        rows.append(row)
    return pd.DataFrame(tests), pd.DataFrame(rows)


def formation_states(data: pd.DataFrame) -> pd.DataFrame:
    universe = data[
        data.mapping_status.eq("verified")
        & data.selected_futcode.notna()
        & data.slope.notna()
    ][["date", "slope"]]
    rows = []
    for date, group in universe.groupby("date"):
        slopes = np.sort(group.slope.to_numpy(float))
        negative = slopes[slopes < 0]
        gap = np.nan
        if len(negative) >= 2:
            lower, upper = np.array_split(negative, 2)
            gap = float(upper.mean() - lower.mean())
        rows.append(
            {
                "date": date,
                "backwardation_fraction": np.mean(slopes < 0),
                "slope_dispersion": np.std(slopes, ddof=0),
                "negative_slope_gap": gap,
                "commodities": len(slopes),
            }
        )
    return pd.DataFrame(rows).set_index("date")


def _joint_mean_test(values: np.ndarray) -> dict[str, float]:
    values = np.asarray(values, float)
    valid = np.isfinite(values).all(axis=1)
    values = values[valid]
    nobs = len(values)
    nlags = automatic_nw_lags(nobs)
    mean = values.mean(axis=0)
    covariance = long_run_covariance(values, nlags) / nobs
    rank = int(np.linalg.matrix_rank(covariance, tol=1e-12))
    statistic = float(mean @ np.linalg.pinv(covariance, rcond=1e-10) @ mean)
    return {
        "observations": nobs,
        "nw_lags": nlags,
        "statistic": statistic,
        "degrees_freedom": rank,
        "pvalue": float(stats.chi2.sf(statistic, rank)),
    }


def state_dependence_screen(common: pd.DataFrame, states: pd.DataFrame) -> pd.DataFrame:
    sdf, _ = fixed_sdf(common, FACTORS)
    moments = common[TEST_ASSETS].mul(sdf, axis=0)
    aligned_states = states.reindex(common.index)
    rows = []
    for state in ["backwardation_fraction", "slope_dispersion", "negative_slope_gap"]:
        z = aligned_states[state]
        z = (z - z.mean()) / z.std(ddof=0)
        conditional = moments.mul(z, axis=0)
        for assets, label in [(TEST_ASSETS, "all_12_assets"), (["P1", "P2"], "P1_P2")]:
            result = _joint_mean_test(conditional[assets].to_numpy(float))
            rows.append({"state": state, "test": label, "statistic_type": "chi_square", **result})
        differential = (moments.P1 - moments.P2) * z
        result = hac_mean_test(differential.to_numpy(float))
        rows.append(
            {
                "state": state,
                "test": "P1_minus_P2_interaction",
                "statistic_type": "z",
                "observations": result["months"],
                "nw_lags": result["nw_lags"],
                "statistic": result["t_statistic"],
                "degrees_freedom": 1,
                "pvalue": result["pvalue"],
                "estimate_bp": result["estimate"] * 10_000,
                "hac_standard_error_bp": result["hac_standard_error"] * 10_000,
            }
        )
    return pd.DataFrame(rows)


def safe_curve_strategy_returns(data: pd.DataFrame) -> pd.DataFrame:
    """Return adjacent, hold-safe near/deferred strategy returns.

    The raw first nearby contract survives to the next month in only about half
    of formation months.  For a clean quick screen, use the first two contracts
    after the front contract that are both safe through the next month.  This is
    near-versus-deferred basis momentum, but not an exact Boons--Prado replica.
    """
    snapshots = pd.read_parquet(ROOT / "data/interim/wrds_month_end_contracts.parquet")
    valid_codes = set(data.contrcode.unique())
    snapshots = snapshots[
        snapshots.contrcode.isin(valid_codes)
        & snapshots.date.between(data.formation_date.min(), data.date.max())
    ]
    max_quote_age = load_config()["data_preparation"]["max_quote_age_days"]
    rows = []
    for (contrcode, date), quotes in snapshots.groupby(["contrcode", "date"], sort=False):
        eligible = quotes[
            quotes.maturity.notna()
            & quotes.expiry.gt(date)
            & quotes.settlement.gt(0)
            & quotes.quote_age_days.le(max_quote_age)
        ].sort_values(["maturity", "futcode"])
        if len(eligible) < 3 or eligible.maturity.duplicated().any():
            continue
        return_date = date + pd.offsets.MonthEnd(1)
        safe = eligible.iloc[1:]
        safe = safe[safe.notice_cutoff.gt(return_date) & safe.expiry.gt(return_date)]
        if len(safe) < 2:
            continue
        near, deferred = safe.iloc[0], safe.iloc[1]
        rows.append(
            {
                "contrcode": contrcode,
                "formation_date": date,
                "return_date": return_date,
                "near_futcode": int(near.futcode),
                "deferred_futcode": int(deferred.futcode),
                "near_entry": near.settlement,
                "deferred_entry": deferred.settlement,
            }
        )
    strategies = pd.DataFrame(rows)
    exits = snapshots[["futcode", "date", "settlement"]].drop_duplicates(["futcode", "date"])
    for leg in ["near", "deferred"]:
        leg_exits = exits.rename(
            columns={
                "futcode": f"{leg}_futcode",
                "date": "return_date",
                "settlement": f"{leg}_exit",
            }
        )
        strategies = strategies.merge(
            leg_exits, on=[f"{leg}_futcode", "return_date"], how="left", validate="many_to_one"
        )
        strategies[f"{leg}_return"] = (
            strategies[f"{leg}_exit"] / strategies[f"{leg}_entry"] - 1
        )
    return strategies


def basis_momentum_signal(strategies: pd.DataFrame) -> pd.DataFrame:
    signals = []
    for contrcode, group in strategies.groupby("contrcode"):
        group = group.set_index("return_date").sort_index()
        calendar = pd.date_range(group.index.min(), group.index.max(), freq="ME")
        returns = group[["near_return", "deferred_return"]].reindex(calendar)
        near_momentum = (1 + returns.near_return).rolling(12, min_periods=12).apply(np.prod) - 1
        deferred_momentum = (
            (1 + returns.deferred_return).rolling(12, min_periods=12).apply(np.prod) - 1
        )
        signal = (near_momentum - deferred_momentum).rename("basis_momentum")
        frame = signal.dropna().rename_axis("formation_date").reset_index()
        frame["contrcode"] = contrcode
        signals.append(frame)
    return pd.concat(signals, ignore_index=True)


def basis_momentum_factor(data: pd.DataFrame, signal: pd.DataFrame):
    sample = data.merge(signal, on=["contrcode", "formation_date"], how="left")
    sample = sample[
        sample.mapping_status.eq("verified")
        & sample.selected_futcode.notna()
        & sample.excess_return.notna()
        & sample.basis_momentum.notna()
    ]
    rows = []
    memberships = []
    for date, group in sample.groupby("date"):
        group = group.sort_values(["basis_momentum", "paper_code"])
        if len(group) < 10:
            continue
        short, long = group.head(5), group.tail(5)
        value = long.excess_return.mean() - short.excess_return.mean()
        rows.append({"date": date, "BM": value, "signal_commodities": len(group)})
        for side, selected, weight in [("short", short, -0.2), ("long", long, 0.2)]:
            for item in selected.itertuples(index=False):
                memberships.append(
                    {
                        "date": date,
                        "side": side,
                        "paper_code": item.paper_code,
                        "basis_momentum": item.basis_momentum,
                        "weight": weight,
                    }
                )
    return pd.DataFrame(rows).set_index("date"), pd.DataFrame(memberships)


def spanning_regression(factor: pd.Series, factors: pd.DataFrame) -> pd.DataFrame:
    sample = pd.concat([factor.rename("BM"), factors[FACTORS]], axis=1).dropna()
    y = sample.BM.to_numpy(float)
    x = np.column_stack([np.ones(len(sample)), sample[FACTORS].to_numpy(float)])
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    residual = y - x @ beta
    bread = np.linalg.pinv(x.T @ x / len(x))
    nlags = automatic_nw_lags(len(x))
    covariance = bread @ long_run_covariance(x * residual[:, None], nlags) @ bread / len(x)
    standard_errors = np.sqrt(np.clip(np.diag(covariance), 0, None))
    t_statistics = beta / standard_errors
    pvalues = 2 * stats.norm.sf(np.abs(t_statistics))
    r2 = 1 - residual @ residual / ((y - y.mean()) @ (y - y.mean()))
    return pd.DataFrame(
        {
            "parameter": ["alpha", *[f"beta_{name}" for name in FACTORS]],
            "estimate": beta,
            "alpha_annualized_percent": np.r_[beta[0] * 1200, [np.nan] * len(FACTORS)],
            "hac_standard_error": standard_errors,
            "t_statistic": t_statistics,
            "pvalue": pvalues,
            "observations": len(sample),
            "nw_lags": nlags,
            "r_squared": r2,
        }
    )


def model_comparison(assets: pd.DataFrame, factors: pd.DataFrame, bm: pd.Series):
    combined = pd.concat([assets[TEST_ASSETS], factors[FACTORS], bm.rename("BM")], axis=1).dropna()
    periods = {
        "full_common_basis_momentum_sample": combined,
        "rejection_region_2003_2014": combined.loc[REGION_START:REGION_END],
    }
    model_rows, error_rows = [], []
    for period, sample in periods.items():
        for model, names in [("three_factor", FACTORS), ("plus_basis_momentum", [*FACTORS, "BM"])]:
            sdf, result = fixed_sdf(sample, names)
            moments = sample[TEST_ASSETS].mul(sdf, axis=0)
            model_rows.append(
                {
                    "period": period,
                    "model": model,
                    "observations": len(sample),
                    "start": sample.index.min(),
                    "end": sample.index.max(),
                    "j_statistic": result.j_statistic,
                    "j_degrees_freedom": result.j_df,
                    "j_pvalue": result.j_pvalue,
                    "p1_error_bp": moments.P1.mean() * 10_000,
                    "p2_error_bp": moments.P2.mean() * 10_000,
                    "p1_minus_p2_error_bp": (moments.P1.mean() - moments.P2.mean()) * 10_000,
                }
            )
            for asset in TEST_ASSETS:
                error_rows.append(
                    {
                        "period": period,
                        "model": model,
                        "asset": asset,
                        "mean_pricing_moment_bp": moments[asset].mean() * 10_000,
                    }
                )
    return pd.DataFrame(model_rows), pd.DataFrame(error_rows)


def coverage_summary(strategies, signal, bm_factor, memberships):
    valid_returns = strategies[["near_return", "deferred_return"]].notna().all(axis=1)
    return pd.DataFrame(
        [
            {
                "safe_curve_pairs": len(strategies),
                "pairs_with_both_next_month_returns": int(valid_returns.sum()),
                "pair_return_coverage": valid_returns.mean(),
                "commodity_month_signals_after_12_month_history": len(signal),
                "factor_months": len(bm_factor),
                "factor_start": bm_factor.index.min(),
                "factor_end": bm_factor.index.max(),
                "mean_signal_commodities_per_factor_month": bm_factor.signal_commodities.mean(),
                "membership_rows": len(memberships),
            }
        ]
    )


def write_readme(nonlinearity, state_tests, spanning, comparison, coverage):
    nonlinear_key = nonlinearity[
        (nonlinearity.period == "rejection_region_2003_2014")
        & (nonlinearity.outcome == "pricing_moment")
        & (nonlinearity.coefficient == "nonlinear_term")
    ][["specification", "estimate_bp", "pvalue"]]
    state_key = state_tests[
        state_tests.test.eq("P1_minus_P2_interaction")
    ][["state", "estimate_bp", "pvalue"]]
    alpha = spanning[spanning.parameter.eq("alpha")].iloc[0]
    compare = comparison[comparison.period.eq("rejection_region_2003_2014")]
    lines = [
        "# Short slope-pricing screen",
        "",
        "These are low-cost diagnostics, not final specification tests. The original 12 test",
        "assets and three-factor SDF are unchanged unless the comparison explicitly adds BM.",
        "",
        "## Nonlinearity in formation slope",
        "",
        "The nonlinear coefficient is estimated month by month across individual commodities;",
        "the reported mean uses Newey--West inference over time.",
        "",
        nonlinear_key.to_markdown(index=False),
        "",
        "## State dependence",
        "",
        "States are formation-date backwardation share, slope dispersion, and the gap between",
        "the two halves of negative-slope commodities. Reported interactions use fixed-SDF",
        "P1-minus-P2 pricing moments. They ignore generated-SDF parameter uncertainty and are",
        "therefore screening statistics.",
        "",
        state_key.to_markdown(index=False),
        "",
        "## Basis momentum",
        "",
        "Because the raw first nearby contract survives to the following month in only about",
        "half of formation months, BM uses the first two adjacent contracts after the front",
        "that are both safe through the next month. The signal is twelve-month safe-near",
        "momentum minus safe-deferred momentum. It is economically aligned with basis momentum",
        "but is not an exact Boons--Prado replication.",
        "",
        f"Coverage: {int(coverage.factor_months.iloc[0])} factor months; spanning alpha = ",
        f"{alpha.estimate * 10_000:.2f} bp/month (HAC p={alpha.pvalue:.3f}), ",
        f"spanning R-squared = {alpha.r_squared:.3f}.",
        "",
        compare.to_markdown(index=False),
        "",
        "Regularized/bootstrap rolling inference is deliberately not part of this first screen.",
        "A promising signal should next be tested chronologically and with the existing",
        "null-imposing rolling bootstrap.",
    ]
    (TABLES / "README.md").write_text("\n".join(lines) + "\n")


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    data, assets, factors, _ = concentration.extended_inputs()
    common = pd.concat([assets[TEST_ASSETS], factors[FACTORS]], axis=1).dropna()

    commodity_panel = commodity_moment_panel(data, common)
    nonlinearity, slope_bins = nonlinearity_screen(commodity_panel)
    states = formation_states(data)
    state_tests = state_dependence_screen(common, states)

    strategies = safe_curve_strategy_returns(data)
    signal = basis_momentum_signal(strategies)
    bm_factor, memberships = basis_momentum_factor(data, signal)
    spanning = spanning_regression(bm_factor.BM, factors)
    comparison, pricing_errors = model_comparison(assets, factors, bm_factor.BM)
    coverage = coverage_summary(strategies, signal, bm_factor, memberships)

    nonlinearity.to_csv(TABLES / "nonlinearity_tests.csv", index=False)
    slope_bins.to_csv(TABLES / "slope_bin_diagnostics.csv", index=False)
    states.reset_index().to_csv(TABLES / "formation_states.csv", index=False)
    state_tests.to_csv(TABLES / "conditional_moment_tests.csv", index=False)
    strategies.to_csv(TABLES / "safe_curve_strategy_returns.csv", index=False)
    signal.to_csv(TABLES / "basis_momentum_signals.csv", index=False)
    bm_factor.reset_index().to_csv(TABLES / "basis_momentum_factor.csv", index=False)
    memberships.to_csv(TABLES / "basis_momentum_memberships.csv", index=False)
    spanning.to_csv(TABLES / "basis_momentum_spanning.csv", index=False)
    comparison.to_csv(TABLES / "basis_momentum_model_comparison.csv", index=False)
    pricing_errors.to_csv(TABLES / "basis_momentum_pricing_errors.csv", index=False)
    coverage.to_csv(TABLES / "basis_momentum_coverage.csv", index=False)
    write_readme(nonlinearity, state_tests, spanning, comparison, coverage)
    print(f"Wrote short slope-pricing screen to {TABLES}")


if __name__ == "__main__":
    main()
