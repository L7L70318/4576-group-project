"""HHI-informed shrinkage of the two-step GMM long-run covariance matrix.

The concentration signal is used only to structure the variance of the asset
pricing moments.  It never changes the SDF moment restrictions themselves.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import optimize

from project.asset_pricing import (
    FACTORS,
    TEST_ASSETS,
    _gmm_moments,
    _pack,
    _unpack,
    automatic_nw_lags,
    long_run_covariance,
)
from project.extension_analysis import concentration
from project.paths import EXTENSION_TABLES

from project.paths import study_settings

SETTINGS = study_settings("hhi_shrinkage")
TABLES = EXTENSION_TABLES / "06_hhi_shrinkage"
LAMBDAS = SETTINGS["lambdas"]
PCA_COMPONENTS = SETTINGS["pca_components"]
ROLLING_WINDOWS = SETTINGS["rolling_windows"]
ROLLING_STEP = SETTINGS["rolling_step"]
BOOTSTRAP_DRAWS = SETTINGS["bootstrap_draws"]
BOOTSTRAP_BLOCK = SETTINGS["bootstrap_block"]
SIMULTANEOUS_DRAWS = SETTINGS["simultaneous_draws"]
POWER_DRAWS = SETTINGS["power_draws"]
SEED = SETTINGS["seed"]


@dataclass
class ShrinkageFit:
    method: str
    shrinkage: float
    theta: np.ndarray
    moments: np.ndarray
    covariance: np.ndarray
    weight: np.ndarray
    j_statistic: float
    condition_number: float
    minimum_eigenvalue: float
    hhi_beta: float


def positive_definite(matrix: np.ndarray, floor_ratio: float = 1e-8) -> np.ndarray:
    """Symmetrize a matrix and floor its eigenvalues before inversion."""
    symmetric = (np.asarray(matrix, float) + np.asarray(matrix, float).T) / 2
    values, vectors = np.linalg.eigh(symmetric)
    ceiling = max(float(values.max()), np.finfo(float).eps)
    values = np.maximum(values, floor_ratio * ceiling)
    return (vectors * values) @ vectors.T


def pca_covariance_target(covariance: np.ndarray, components: int = PCA_COMPONENTS) -> np.ndarray:
    """Low-rank correlation target with asset-specific residual variances."""
    covariance = positive_definite(covariance)
    scale = np.sqrt(np.diag(covariance))
    correlation = covariance / np.outer(scale, scale)
    values, vectors = np.linalg.eigh((correlation + correlation.T) / 2)
    order = np.argsort(values)[::-1][: min(components, len(values))]
    common = (vectors[:, order] * np.maximum(values[order], 0)) @ vectors[:, order].T
    target = common + np.diag(np.maximum(1 - np.diag(common), 1e-8))
    target_scale = np.sqrt(np.diag(target))
    target = target / np.outer(target_scale, target_scale)
    return positive_definite(target * np.outer(scale, scale))


def hhi_variance_fit(pricing_moments: np.ndarray, hhi: np.ndarray) -> tuple[np.ndarray, float]:
    """Pool log-variance information across assets with asset fixed effects."""
    moments = np.asarray(pricing_moments, float)
    hhi = np.asarray(hhi, float)
    if moments.shape != hhi.shape or np.any(hhi <= 0):
        raise ValueError("pricing moments and positive HHI must have identical shapes")
    observations, assets = moments.shape
    floor = max(float(np.nanmedian(moments**2)) * 1e-8, 1e-16)
    y = np.log(np.maximum(moments**2, floor)).ravel()
    log_hhi = np.log(hhi).ravel()
    asset_ids = np.tile(np.arange(assets), observations)
    fixed_effects = np.eye(assets)[asset_ids]
    design = np.column_stack([fixed_effects, log_hhi])
    coefficients = np.linalg.lstsq(design, y, rcond=None)[0]
    fitted = (design @ coefficients).reshape(observations, assets)
    # Smearing correction prevents systematic underprediction after exponentiation.
    residual = y - design @ coefficients
    smearing = float(np.mean(np.exp(np.clip(residual, -30, 30))))
    predicted = np.exp(fitted) * smearing
    return predicted.mean(axis=0), float(coefficients[-1])


def hhi_pca_target(
    hac: np.ndarray,
    moments: np.ndarray,
    hhi: np.ndarray,
    nassets: int,
    components: int = PCA_COMPONENTS,
) -> tuple[np.ndarray, float]:
    """Combine an HHI variance model with a PCA correlation target."""
    hac = positive_definite(hac)
    target = pca_covariance_target(hac, components)
    predicted, beta = hhi_variance_fit(moments[:, :nassets], hhi)
    contemporaneous = np.var(moments[:, :nassets], axis=0, ddof=0)
    autocorrelation_multiplier = np.median(
        np.diag(hac)[:nassets] / np.maximum(contemporaneous, 1e-16)
    )
    desired = np.diag(hac).copy()
    desired[:nassets] = predicted * max(float(autocorrelation_multiplier), 1e-8)
    current = np.diag(target)
    rescale = np.sqrt(np.maximum(desired, 1e-16) / np.maximum(current, 1e-16))
    return positive_definite(target * np.outer(rescale, rescale)), beta


def initial_theta(returns: np.ndarray, factors: np.ndarray) -> np.ndarray:
    """Paper-comparable starting values for the complete GMM system."""
    nobs = len(returns)
    factor_mean = factors.mean(axis=0)
    centered = factors - factor_mean
    factor_covariance = centered.T @ centered / nobs
    return_factor_covariance = returns.T @ centered / nobs
    b_start = np.linalg.pinv(return_factor_covariance) @ returns.mean(axis=0)
    return _pack(b_start, factor_mean, factor_covariance)


def fit_shrinkage_gmm(
    returns: np.ndarray,
    factors: np.ndarray,
    hhi: np.ndarray,
    method: str,
    shrinkage: float,
) -> ShrinkageFit:
    """Estimate the complete GMM system with a regularized second-step weight."""
    returns = np.asarray(returns, float)
    factors = np.asarray(factors, float)
    nassets = returns.shape[1]
    start = initial_theta(returns, factors)

    def mean_moments(theta):
        return _gmm_moments(theta, returns, factors).mean(axis=0)

    first = optimize.least_squares(mean_moments, start, max_nfev=20_000)
    first_moments = _gmm_moments(first.x, returns, factors)
    hac = positive_definite(long_run_covariance(first_moments, automatic_nw_lags(len(returns))))
    hhi_beta = np.nan
    if method == "hac":
        regularized = hac
    elif method == "diagonal":
        target = np.diag(np.diag(hac))
        regularized = (1 - shrinkage) * hac + shrinkage * target
    elif method == "pca":
        target = pca_covariance_target(hac)
        regularized = (1 - shrinkage) * hac + shrinkage * target
    elif method == "hhi_pca":
        target, hhi_beta = hhi_pca_target(hac, first_moments, hhi, nassets)
        regularized = (1 - shrinkage) * hac + shrinkage * target
    else:
        raise ValueError(f"Unknown shrinkage method: {method}")
    regularized = positive_definite(regularized)
    weight = np.linalg.inv(regularized)
    values, vectors = np.linalg.eigh(weight)
    root = np.sqrt(np.maximum(values, 0))[:, None] * vectors.T
    second = optimize.least_squares(lambda theta: root @ mean_moments(theta), first.x, max_nfev=20_000)
    moments = _gmm_moments(second.x, returns, factors)
    mean = moments.mean(axis=0)
    eigenvalues = np.linalg.eigvalsh(regularized)
    return ShrinkageFit(
        method=method,
        shrinkage=shrinkage,
        theta=second.x,
        moments=moments,
        covariance=regularized,
        weight=weight,
        j_statistic=float(len(returns) * mean @ weight @ mean),
        condition_number=float(eigenvalues.max() / eigenvalues.min()),
        minimum_eigenvalue=float(eigenvalues.min()),
        hhi_beta=hhi_beta,
    )


def inputs():
    data, assets, factors, weights = concentration.extended_inputs()
    characteristics = concentration.test_asset_characteristics(data, weights)
    hhi = characteristics.pivot(index="date", columns="asset", values="hhi")
    common = pd.concat([assets[TEST_ASSETS], factors[FACTORS]], axis=1).dropna()
    hhi = hhi.reindex(index=common.index, columns=TEST_ASSETS)
    if hhi.isna().any().any():
        raise ValueError("Missing HHI in the common GMM sample")
    return common, hhi


def result_row(fit: ShrinkageFit, sample: pd.DataFrame, label: str) -> dict:
    nassets = len(TEST_ASSETS)
    b = fit.theta[: len(FACTORS)]
    pricing_errors = fit.moments[:, :nassets].mean(axis=0) * 10_000
    return {
        "sample": label,
        "start": sample.index.min(),
        "end": sample.index.max(),
        "months": len(sample),
        "method": fit.method,
        "shrinkage": fit.shrinkage,
        "pca_components": PCA_COMPONENTS if "pca" in fit.method else 0,
        "j_criterion": fit.j_statistic,
        "covariance_condition_number": fit.condition_number,
        "covariance_minimum_eigenvalue": fit.minimum_eigenvalue,
        "hhi_log_variance_beta": fit.hhi_beta,
        "pricing_error_rmse_bps": float(np.sqrt(np.mean(pricing_errors**2))),
        "pricing_error_mae_bps": float(np.mean(np.abs(pricing_errors))),
        **{f"b_{name}": value for name, value in zip(FACTORS, b)},
    }


def specifications():
    yield "hac", 0.0
    for method in ("diagonal", "pca", "hhi_pca"):
        for shrinkage in LAMBDAS:
            yield method, shrinkage


def full_sample(common, hhi):
    returns = common[TEST_ASSETS].to_numpy(float)
    factors = common[FACTORS].to_numpy(float)
    hhi_values = hhi.to_numpy(float)
    return pd.DataFrame(
        [
            result_row(
                fit_shrinkage_gmm(returns, factors, hhi_values, method, shrinkage),
                common,
                "full_1974_2025",
            )
            for method, shrinkage in specifications()
        ]
    )


def holdout_results(common, hhi, training_fraction: float = 0.7):
    """Fit weights and SDF parameters chronologically, then price untouched months."""
    split = int(np.floor(len(common) * training_fraction))
    training = common.iloc[:split]
    holdout = common.iloc[split:]
    training_hhi = hhi.loc[training.index].to_numpy(float)
    rows = []
    for method, shrinkage in specifications():
        fit = fit_shrinkage_gmm(
            training[TEST_ASSETS].to_numpy(float),
            training[FACTORS].to_numpy(float),
            training_hhi,
            method,
            shrinkage,
        )
        b, factor_mean, _ = _unpack(fit.theta, len(FACTORS))
        centered = holdout[FACTORS].to_numpy(float) - factor_mean
        sdf = 1 - centered @ b
        errors = (holdout[TEST_ASSETS].to_numpy(float) * sdf[:, None]).mean(axis=0)
        rows.append(
            {
                "training_start": training.index.min(),
                "training_end": training.index.max(),
                "training_months": len(training),
                "holdout_start": holdout.index.min(),
                "holdout_end": holdout.index.max(),
                "holdout_months": len(holdout),
                "method": method,
                "shrinkage": shrinkage,
                "training_condition_number": fit.condition_number,
                "training_hhi_log_variance_beta": fit.hhi_beta,
                "holdout_pricing_error_rmse_bps": float(
                    np.sqrt(np.mean((errors * 10_000) ** 2))
                ),
                "holdout_pricing_error_mae_bps": float(np.mean(np.abs(errors * 10_000))),
                **{f"b_{name}": value for name, value in zip(FACTORS, b)},
            }
        )
    return pd.DataFrame(rows)


def circular_indices(size: int, block: int, rng: np.random.Generator) -> np.ndarray:
    starts = rng.integers(0, size, size=int(np.ceil(size / block)))
    return ((starts[:, None] + np.arange(block)) % size).ravel()[:size]


def holdout_bootstrap(common, hhi, training_fraction: float = 0.7):
    """Re-estimate train weights and compare holdout RMSE in calendar blocks."""
    split = int(np.floor(len(common) * training_fraction))
    train_returns = common.iloc[:split][TEST_ASSETS].to_numpy(float)
    train_factors = common.iloc[:split][FACTORS].to_numpy(float)
    train_hhi = hhi.iloc[:split].to_numpy(float)
    test_returns = common.iloc[split:][TEST_ASSETS].to_numpy(float)
    test_factors = common.iloc[split:][FACTORS].to_numpy(float)
    rng = np.random.default_rng(SEED)
    methods = (("hac", 0.0), ("pca", 0.75), ("hhi_pca", 0.75))
    rows = []
    for draw in range(BOOTSTRAP_DRAWS):
        train_index = circular_indices(len(train_returns), BOOTSTRAP_BLOCK, rng)
        test_index = circular_indices(len(test_returns), BOOTSTRAP_BLOCK, rng)
        for method, shrinkage in methods:
            fit = fit_shrinkage_gmm(
                train_returns[train_index],
                train_factors[train_index],
                train_hhi[train_index],
                method,
                shrinkage,
            )
            b, factor_mean, _ = _unpack(fit.theta, len(FACTORS))
            sdf = 1 - (test_factors[test_index] - factor_mean) @ b
            errors = (test_returns[test_index] * sdf[:, None]).mean(axis=0) * 10_000
            rows.append(
                {
                    "draw": draw,
                    "block_months": BOOTSTRAP_BLOCK,
                    "method": method,
                    "shrinkage": shrinkage,
                    "holdout_rmse_bps": float(np.sqrt(np.mean(errors**2))),
                }
            )
    draws = pd.DataFrame(rows)
    wide = draws.pivot(index="draw", columns="method", values="holdout_rmse_bps")
    comparisons = []
    for candidate, benchmark in (("pca", "hac"), ("hhi_pca", "hac"), ("hhi_pca", "pca")):
        improvement = wide[benchmark] - wide[candidate]
        comparisons.append(
            {
                "candidate": candidate,
                "benchmark": benchmark,
                "draws": len(improvement),
                "mean_rmse_improvement_bps": improvement.mean(),
                "median_rmse_improvement_bps": improvement.median(),
                "improvement_ci_2_5_bps": improvement.quantile(0.025),
                "improvement_ci_97_5_bps": improvement.quantile(0.975),
                "share_draws_improved": improvement.gt(0).mean(),
            }
        )
    return draws, pd.DataFrame(comparisons)


def longest_run(values: np.ndarray) -> int:
    longest = current = 0
    for value in np.asarray(values, bool):
        current = current + 1 if value else 0
        longest = max(longest, current)
    return longest


def sequence_statistics(
    criteria: np.ndarray,
    critical_values: np.ndarray,
    region_mask: np.ndarray,
) -> dict[str, float]:
    """Statistics normalized by window-specific bootstrap critical values."""
    ratios = np.asarray(criteria, float) / np.asarray(critical_values, float)
    rejected = ratios > 1
    return {
        "max_critical_ratio": float(ratios.max()),
        "rejection_count": float(rejected.sum()),
        "longest_rejection_run": float(longest_run(rejected)),
        "sum_positive_excess_ratio": float(np.maximum(ratios - 1, 0).sum()),
        "region_sum_critical_ratio": float(ratios[region_mask].sum()),
        "region_rejection_count": float(rejected[region_mask].sum()),
    }


def impose_pricing_null(returns, factors, hhi, method, shrinkage):
    fit = fit_shrinkage_gmm(returns, factors, hhi, method, shrinkage)
    b, factor_mean, _ = _unpack(fit.theta, len(FACTORS))
    sdf = 1 - (factors - factor_mean) @ b
    pricing_errors = (returns * sdf[:, None]).mean(axis=0) / sdf.mean()
    null_returns = returns - pricing_errors
    assert np.abs((null_returns * sdf[:, None]).mean(axis=0)).max() < 1e-12
    return null_returns


def rolling_criteria(returns, factors, hhi, window, method, shrinkage):
    values = []
    for end in range(window, len(returns) + 1, ROLLING_STEP):
        fit = fit_shrinkage_gmm(
            returns[end - window : end],
            factors[end - window : end],
            hhi[end - window : end],
            method,
            shrinkage,
        )
        values.append(fit.j_statistic)
    return np.asarray(values)


def simultaneous_null_bootstrap(common, hhi, draws: int = SIMULTANEOUS_DRAWS):
    """Calibrate the complete rolling sequence for regularized GMM weights."""
    returns = common[TEST_ASSETS].to_numpy(float)
    factors = common[FACTORS].to_numpy(float)
    hhi_values = hhi.to_numpy(float)
    rng = np.random.default_rng(SEED + 2)
    bootstrap_indices = {
        window: np.asarray(
            [circular_indices(len(common), BOOTSTRAP_BLOCK, rng) for _ in range(draws)]
        )
        for window in ROLLING_WINDOWS
    }
    test_rows = []
    draw_rows = []
    local_rows = []
    for method, shrinkage in (
        ("hac", 0.0),
        ("diagonal", 0.75),
        ("pca", 0.75),
        ("hhi_pca", 0.75),
    ):
        null_returns = impose_pricing_null(returns, factors, hhi_values, method, shrinkage)
        for window in ROLLING_WINDOWS:
            observed = rolling_criteria(
                returns, factors, hhi_values, window, method, shrinkage
            )
            simulated = np.empty((draws, len(observed)))
            for draw in range(draws):
                indices = bootstrap_indices[window][draw]
                simulated[draw] = rolling_criteria(
                    null_returns[indices],
                    factors[indices],
                    hhi_values[indices],
                    window,
                    method,
                    shrinkage,
                )
            critical = np.quantile(simulated, 0.95, axis=0)
            ends = common.index[window - 1 :: ROLLING_STEP]
            region_mask = ends.to_series().between("2003-01-01", "2014-12-31").to_numpy()
            observed_statistics = sequence_statistics(observed, critical, region_mask)
            simulated_statistics = {
                name: np.asarray(
                    [sequence_statistics(row, critical, region_mask)[name] for row in simulated]
                )
                for name in observed_statistics
            }
            for index, (end, observed_value, local_critical) in enumerate(
                zip(ends, observed, critical)
            ):
                local_rows.append(
                    {
                        "method": method,
                        "shrinkage": shrinkage,
                        "window_months": window,
                        "end": end,
                        "observed_criterion": observed_value,
                        "bootstrap_95pct_critical": local_critical,
                        "bootstrap_pvalue": (1 + np.sum(simulated[:, index] >= observed_value))
                        / (draws + 1),
                        "bootstrap_reject_5pct": observed_value > local_critical,
                        "draws": draws,
                    }
                )
            for statistic, observed_value in observed_statistics.items():
                values = simulated_statistics[statistic]
                test_rows.append(
                    {
                        "method": method,
                        "shrinkage": shrinkage,
                        "window_months": window,
                        "statistic": statistic,
                        "observed_value": observed_value,
                        "null_mean": values.mean(),
                        "null_95pct_critical": np.quantile(values, 0.95),
                        "simultaneous_pvalue": (1 + np.sum(values >= observed_value))
                        / (draws + 1),
                        "draws": draws,
                        "block_months": BOOTSTRAP_BLOCK,
                    }
                )
                draw_rows.extend(
                    {
                        "method": method,
                        "window_months": window,
                        "draw": draw,
                        "statistic": statistic,
                        "value": value,
                    }
                    for draw, value in enumerate(values)
                )
    return pd.DataFrame(test_rows), pd.DataFrame(draw_rows), pd.DataFrame(local_rows)


def power_calibration(common, hhi, draws: int = POWER_DRAWS):
    """Power against opposite signed P1/P2 monthly pricing-error signals."""
    rng = np.random.default_rng(SEED + 3)
    methods = (
        ("hac", 0.0),
        ("diagonal", 0.75),
        ("pca", 0.75),
        ("hhi_pca", 0.75),
    )
    rows = []
    draw_rows = []
    target_end = pd.Timestamp("2014-02-28")
    end_position = common.index.get_loc(target_end) + 1
    for window in ROLLING_WINDOWS:
        sample = common.iloc[end_position - window : end_position]
        sample_hhi = hhi.loc[sample.index].to_numpy(float)
        returns = sample[TEST_ASSETS].to_numpy(float)
        factors = sample[FACTORS].to_numpy(float)
        bootstrap_indices = np.asarray(
            [circular_indices(window, BOOTSTRAP_BLOCK, rng) for _ in range(draws)]
        )
        for method, shrinkage in methods:
            null_returns = impose_pricing_null(
                returns, factors, sample_hhi, method, shrinkage
            )
            statistics = {"null": [], "p1_minus_50_p2_plus_50": [], "p1_minus_100_p2_plus_100": []}
            for draw, indices in enumerate(bootstrap_indices):
                draw_returns = null_returns[indices]
                draw_factors = factors[indices]
                draw_hhi = sample_hhi[indices]
                designs = {"null": draw_returns}
                for signal in (50, 100):
                    alternative = draw_returns.copy()
                    alternative[:, 0] -= signal / 10_000
                    alternative[:, 1] += signal / 10_000
                    designs[f"p1_minus_{signal}_p2_plus_{signal}"] = alternative
                for design, design_returns in designs.items():
                    statistic = fit_shrinkage_gmm(
                        design_returns,
                        draw_factors,
                        draw_hhi,
                        method,
                        shrinkage,
                    ).j_statistic
                    statistics[design].append(statistic)
                    draw_rows.append(
                        {
                            "method": method,
                            "shrinkage": shrinkage,
                            "window_months": window,
                            "draw": draw,
                            "design": design,
                            "criterion": statistic,
                        }
                    )
            critical = float(np.quantile(statistics["null"], 0.95))
            for signal in (50, 100):
                values = np.asarray(statistics[f"p1_minus_{signal}_p2_plus_{signal}"])
                rows.append(
                    {
                        "method": method,
                        "shrinkage": shrinkage,
                        "window_months": window,
                        "sample_start": sample.index.min(),
                        "sample_end": sample.index.max(),
                        "signal_pattern": f"P1_minus_{signal}bp_P2_plus_{signal}bp",
                        "signal_each_leg_bp": signal,
                        "draws": draws,
                        "bootstrap_5pct_critical": critical,
                        "empirical_power": float(np.mean(values > critical)),
                    }
                )
    return pd.DataFrame(rows), pd.DataFrame(draw_rows)


def rolling_results(common, hhi):
    rows = []
    methods = (("hac", 0.0), ("diagonal", 0.5), ("pca", 0.5), ("hhi_pca", 0.5))
    for window in ROLLING_WINDOWS:
        for end in range(window, len(common) + 1, ROLLING_STEP):
            sample = common.iloc[end - window : end]
            sample_hhi = hhi.loc[sample.index].to_numpy(float)
            for method, shrinkage in methods:
                fit = fit_shrinkage_gmm(
                    sample[TEST_ASSETS].to_numpy(float),
                    sample[FACTORS].to_numpy(float),
                    sample_hhi,
                    method,
                    shrinkage,
                )
                row = result_row(fit, sample, f"rolling_{window}")
                row["window_months"] = window
                rows.append(row)
    return pd.DataFrame(rows)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    common, hhi = inputs()
    full = full_sample(common, hhi)
    holdout = holdout_results(common, hhi)
    bootstrap_draws, bootstrap_summary = holdout_bootstrap(common, hhi)
    rolling = rolling_results(common, hhi)
    simultaneous, simultaneous_draws, local_calibration = simultaneous_null_bootstrap(
        common, hhi
    )
    power, power_draws = power_calibration(common, hhi)
    summary = (
        rolling.groupby(["window_months", "method", "shrinkage"])
        .agg(
            windows=("j_criterion", "size"),
            median_j=("j_criterion", "median"),
            median_condition_number=("covariance_condition_number", "median"),
            median_pricing_error_rmse_bps=("pricing_error_rmse_bps", "median"),
            median_hhi_beta=("hhi_log_variance_beta", "median"),
        )
        .reset_index()
    )
    full.to_csv(TABLES / "full_sample_comparison.csv", index=False)
    holdout.to_csv(TABLES / "chronological_holdout.csv", index=False)
    bootstrap_draws.to_csv(TABLES / "holdout_block_bootstrap_draws.csv", index=False)
    bootstrap_summary.to_csv(TABLES / "holdout_block_bootstrap_summary.csv", index=False)
    rolling.to_csv(TABLES / "rolling_comparison.csv", index=False)
    summary.to_csv(TABLES / "rolling_summary.csv", index=False)
    simultaneous.to_csv(TABLES / "simultaneous_bootstrap_tests.csv", index=False)
    simultaneous_draws.to_csv(TABLES / "simultaneous_bootstrap_draws.csv", index=False)
    local_calibration.to_csv(TABLES / "local_null_bootstrap.csv", index=False)
    comparison = (
        simultaneous[
            simultaneous.statistic.isin(
                ["max_critical_ratio", "longest_rejection_run", "rejection_count"]
            )
        ]
        .pivot(
            index=["method", "shrinkage", "window_months"],
            columns="statistic",
            values="simultaneous_pvalue",
        )
        .reset_index()
        .rename(
            columns={
                "max_critical_ratio": "max_j_pvalue",
                "longest_rejection_run": "longest_run_pvalue",
                "rejection_count": "rejection_count_pvalue",
            }
        )
    )
    comparison.to_csv(TABLES / "simultaneous_estimator_comparison.csv", index=False)
    power.to_csv(TABLES / "power_calibration.csv", index=False)
    power_draws.to_csv(TABLES / "power_calibration_draws.csv", index=False)
    print("\nFull-sample HHI shrinkage comparison:\n", full.to_string(index=False))
    print("\nChronological holdout:\n", holdout.to_string(index=False))
    print("\nHoldout block bootstrap:\n", bootstrap_summary.to_string(index=False))
    print("\nRolling summary:\n", summary.to_string(index=False))
    print("\nSimultaneous null bootstrap:\n", simultaneous.to_string(index=False))
    print("\nPower calibration:\n", power.to_string(index=False))


if __name__ == "__main__":
    main()
