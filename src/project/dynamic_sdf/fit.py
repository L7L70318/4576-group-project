"""Estimate and evaluate the VIX-conditioned commodity SDF extension."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from project.dynamic_sdf.estimation import (
    conditional_arrays,
    fixed_parameter_state_test,
    linear_gmm,
    wald_last_parameters,
)

from project.paths import ROOT
from project.paths import study_settings

SETTINGS = study_settings("fit")
DEFAULT_INPUT = ROOT / "results/extension/dynamic_sdf/paper/aligned_panel.csv"
DEFAULT_OUTPUT = ROOT / "results/extension/dynamic_sdf/paper"
ASSETS = [
    "P1",
    "P2",
    "P3",
    "P4",
    "Q1",
    "Q2",
    "Q3",
    "Q4",
    "Q5",
    "Agriculture",
    "Livestock",
    "Metal",
]
FACTORS = ["AVG", "CARRY", "CMOM"]
HAC_LAGS = SETTINGS["hac_lags"]
HEADLINE_LAG = SETTINGS["headline_lag"]


def state_outputs(model, step, sample, dates, errors, sdf, high):
    asset_rows, aggregate_rows = [], []
    states = {"all": np.ones(len(errors), dtype=bool), "high": high, "low": ~high}
    for state, mask in states.items():
        means = errors[mask].mean(axis=0)
        for asset, value in zip(ASSETS, means):
            asset_rows.append(
                {
                    "model": model,
                    "step": step,
                    "sample": sample,
                    "state": state,
                    "asset": asset,
                    "months": int(mask.sum()),
                    "pricing_error_decimal": value,
                    "pricing_error_bps": value * 10_000,
                }
            )
        aggregate_rows.append(
            {
                "model": model,
                "step": step,
                "sample": sample,
                "state": state,
                "months": int(mask.sum()),
                "start": dates[mask].min(),
                "end": dates[mask].max(),
                "mae_bps": np.abs(means).mean() * 10_000,
                "rmse_bps": np.sqrt(np.mean(means**2)) * 10_000,
                "max_abs_bps": np.abs(means).max() * 10_000,
                "sdf_mean": sdf[mask].mean(),
                "sdf_std": sdf[mask].std(ddof=0),
                "sdf_min": sdf[mask].min(),
                "sdf_max": sdf[mask].max(),
                "sdf_negative_percent": (sdf[mask] < 0).mean() * 100,
            }
        )
    return asset_rows, aggregate_rows


def coefficient_rows(model, result, names, nlags):
    rows = []
    for step, theta, covariance in [
        ("one_step_identity", result.theta_one_step, result.covariance_one_step),
        ("two_step_hac", result.theta_two_step, result.covariance_two_step),
    ]:
        standard_errors = np.sqrt(np.clip(np.diag(covariance), 0, None))
        t_statistics = np.divide(
            theta,
            standard_errors,
            out=np.full_like(theta, np.nan),
            where=standard_errors > 0,
        )
        for name, estimate, standard_error, statistic in zip(
            names, theta, standard_errors, t_statistics
        ):
            rows.append(
                {
                    "model": model,
                    "step": step,
                    "nw_lags": nlags,
                    "parameter": name,
                    "estimate": estimate,
                    "approx_hac_standard_error": standard_error,
                    "approx_t_statistic": statistic,
                    "approx_normal_pvalue": 2 * stats.norm.sf(abs(statistic)),
                    "inference_note": "factor mean and VIX normalization treated as fixed",
                }
            )
    return rows


def diagnostic_row(model, result, nlags, moment_count, parameter_count):
    return {
        "model": model,
        "nw_lags": nlags,
        "moment_count": moment_count,
        "parameter_count": parameter_count,
        "identification_rank": result.identification_rank,
        "identification_condition": result.identification_condition,
        "identification_smallest_singular": result.identification_smallest_singular,
        "moment_covariance_rank": result.moment_covariance_rank,
        "moment_covariance_condition": result.moment_covariance_condition,
        "two_step_j_statistic": result.j_statistic,
        "two_step_j_df": result.j_df,
        "two_step_j_pvalue": result.j_pvalue,
    }


def main(input_path=DEFAULT_INPUT, output=DEFAULT_OUTPUT):

    output.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(
        input_path,
        parse_dates=["formation_month", "vix_observation_date", "return_month"],
    )
    required = [*ASSETS, *FACTORS, "VIX"]
    if data[required].isna().any().any():
        raise ValueError("Aligned panel is not a common complete-case sample")
    if data.return_month.duplicated().any():
        raise ValueError("Duplicate return months")
    train_mask = data.proposed_split.eq("train").to_numpy()
    holdout_mask = ~train_mask
    if not np.all(np.flatnonzero(train_mask) < np.flatnonzero(holdout_mask).min()):
        raise ValueError("Split is not strictly chronological")

    factor_values = data[FACTORS].to_numpy(float)
    returns = data[ASSETS].to_numpy(float)
    vix = data.VIX.to_numpy(float)
    mu = factor_values[train_mask].mean(axis=0)
    vix_mean = vix[train_mask].mean()
    vix_std = vix[train_mask].std(ddof=0)
    vix_median = np.median(vix[train_mask])
    if vix_std <= 0:
        raise ValueError("Training VIX standard deviation is zero")
    x = factor_values - mu
    z = (vix - vix_mean) / vix_std
    high = vix > vix_median

    coefficient_table = []
    diagnostics = []
    sensitivity_rows = []
    headline = None
    for nlags in HAC_LAGS:
        constant = linear_gmm(returns[train_mask], x[train_mask], nlags=nlags)
        q_dynamic, h_dynamic = conditional_arrays(returns[train_mask], x[train_mask], z[train_mask])
        dynamic = linear_gmm(q_dynamic, h_dynamic, nlags=nlags)
        coefficient_table.extend(
            coefficient_rows("constant", constant, [f"b_{x}" for x in FACTORS], nlags)
        )
        coefficient_table.extend(
            coefficient_rows(
                "dynamic",
                dynamic,
                [*[f"b0_{x}" for x in FACTORS], *[f"b1_{x}" for x in FACTORS]],
                nlags,
            )
        )
        diagnostics.extend(
            [
                diagnostic_row("constant", constant, nlags, len(ASSETS), len(FACTORS)),
                diagnostic_row("dynamic", dynamic, nlags, 2 * len(ASSETS), 2 * len(FACTORS)),
            ]
        )
        for step, theta, covariance in [
            ("one_step_identity", dynamic.theta_one_step, dynamic.covariance_one_step),
            ("two_step_hac", dynamic.theta_two_step, dynamic.covariance_two_step),
        ]:
            wald, wald_df, wald_pvalue = wald_last_parameters(theta, covariance, len(FACTORS))
            dynamic_sdf_holdout = (
                1
                - np.column_stack([x[holdout_mask], z[holdout_mask, None] * x[holdout_mask]])
                @ theta
            )
            dynamic_errors_holdout = returns[holdout_mask] * dynamic_sdf_holdout[:, None]
            for state, mask in {
                "all": np.ones(holdout_mask.sum(), dtype=bool),
                "high": high[holdout_mask],
                "low": ~high[holdout_mask],
            }.items():
                means = dynamic_errors_holdout[mask].mean(axis=0)
                sensitivity_rows.append(
                    {
                        "nw_lags": nlags,
                        "step": step,
                        "state": state,
                        "months": int(mask.sum()),
                        "dynamic_holdout_mae_bps": np.abs(means).mean() * 10_000,
                        "dynamic_holdout_rmse_bps": np.sqrt(np.mean(means**2)) * 10_000,
                        "dynamic_sdf_min": dynamic_sdf_holdout[mask].min(),
                        "dynamic_sdf_max": dynamic_sdf_holdout[mask].max(),
                        "b1_joint_wald": wald,
                        "b1_joint_df": wald_df,
                        "b1_joint_pvalue_approx": wald_pvalue,
                    }
                )
        if nlags == HEADLINE_LAG:
            headline = (constant, dynamic, wald, wald_df, wald_pvalue)

    constant, dynamic, wald, wald_df, wald_pvalue = headline
    all_asset_rows, all_aggregate_rows = [], []
    holdout_tests = []
    for step, constant_theta, dynamic_theta in [
        ("one_step_identity", constant.theta_one_step, dynamic.theta_one_step),
        ("two_step_hac", constant.theta_two_step, dynamic.theta_two_step),
    ]:
        for sample, mask in [("train", train_mask), ("holdout", holdout_mask)]:
            constant_sdf = 1 - x[mask] @ constant_theta
            dynamic_h = np.column_stack([x[mask], z[mask, None] * x[mask]])
            dynamic_sdf = 1 - dynamic_h @ dynamic_theta
            for model, sdf in [("constant", constant_sdf), ("dynamic", dynamic_sdf)]:
                errors = returns[mask] * sdf[:, None]
                asset_rows, aggregate_rows = state_outputs(
                    model,
                    step,
                    sample,
                    data.loc[mask, "return_month"].to_numpy(),
                    errors,
                    sdf,
                    high[mask],
                )
                all_asset_rows.extend(asset_rows)
                all_aggregate_rows.extend(aggregate_rows)
                if sample == "holdout":
                    statistic, degrees, pvalue, rank, condition = fixed_parameter_state_test(
                        errors, high[mask], nlags=HEADLINE_LAG
                    )
                    holdout_tests.append(
                        {
                            "model": model,
                            "step": step,
                            "test": "fixed_training_parameter_high_low_state_moments",
                            "statistic": statistic,
                            "df": degrees,
                            "pvalue": pvalue,
                            "moment_covariance_rank": rank,
                            "moment_covariance_condition": condition,
                            "caveat": "does not include training coefficient uncertainty",
                        }
                    )

    metrics = pd.DataFrame(all_aggregate_rows)
    comparison = metrics.pivot_table(
        index=["step", "sample", "state", "months", "start", "end"],
        columns="model",
        values=["mae_bps", "rmse_bps"],
    ).reset_index()
    comparison.columns = [
        "_".join(str(value) for value in column if str(value))
        if isinstance(column, tuple)
        else column
        for column in comparison.columns
    ]
    comparison["mae_improvement_bps"] = (
        comparison["mae_bps_constant"] - comparison["mae_bps_dynamic"]
    )
    comparison["rmse_improvement_bps"] = (
        comparison["rmse_bps_constant"] - comparison["rmse_bps_dynamic"]
    )
    comparison["rmse_dynamic_to_constant_ratio"] = (
        comparison["rmse_bps_dynamic"] / comparison["rmse_bps_constant"]
    )

    pd.DataFrame(coefficient_table).to_csv(output / "coefficients.csv", index=False)
    pd.DataFrame(diagnostics).to_csv(output / "gmm_diagnostics.csv", index=False)
    pd.DataFrame(all_asset_rows).to_csv(output / "asset_state_pricing_errors.csv", index=False)
    metrics.to_csv(output / "state_metrics.csv", index=False)
    comparison.to_csv(output / "model_comparison.csv", index=False)
    pd.DataFrame(holdout_tests).to_csv(output / "holdout_state_tests.csv", index=False)
    pd.DataFrame(sensitivity_rows).to_csv(output / "hac_sensitivity.csv", index=False)

    preprocessing = {
        "train_months": int(train_mask.sum()),
        "holdout_months": int(holdout_mask.sum()),
        "factor_means_train": dict(zip(FACTORS, mu.tolist())),
        "vix_mean_train": vix_mean,
        "vix_std_train_ddof0": vix_std,
        "vix_median_train": vix_median,
        "train_high_months": int(high[train_mask].sum()),
        "train_low_months": int((~high[train_mask]).sum()),
        "holdout_high_months": int(high[holdout_mask].sum()),
        "holdout_low_months": int((~high[holdout_mask]).sum()),
        "headline_nw_lags": HEADLINE_LAG,
    }
    (output / "preprocessing.json").write_text(
        json.dumps(preprocessing, indent=2) + "\n", encoding="utf-8"
    )

    print(json.dumps(preprocessing, indent=2))
    print("\nHEADLINE COEFFICIENTS")
    print("constant", constant.theta_two_step)
    print("dynamic", dynamic.theta_two_step)
    print("b1 Wald", wald, "df", wald_df, "p", wald_pvalue)
    print("\nGMM DIAGNOSTICS")
    print(pd.DataFrame(diagnostics).query("nw_lags == @HEADLINE_LAG").to_string(index=False))
    print("\nMODEL COMPARISON")
    print(comparison.to_string(index=False))
    print("\nHOLDOUT STATE TESTS")
    print(pd.DataFrame(holdout_tests).to_string(index=False))


if __name__ == "__main__":
    main()
