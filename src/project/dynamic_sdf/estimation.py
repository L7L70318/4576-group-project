"""VIX-conditioned commodity SDF estimation and evaluation utilities."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats


def long_run_covariance(values: np.ndarray, nlags: int = 3) -> np.ndarray:
    """Bartlett-kernel HAC long-run covariance of a T by M array."""
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    centered = values - values.mean(axis=0)
    nobs = len(centered)
    if not 0 <= nlags < nobs:
        raise ValueError("nlags must be between zero and T-1")
    covariance = centered.T @ centered / nobs
    for lag in range(1, nlags + 1):
        weight = 1 - lag / (nlags + 1)
        gamma = centered[lag:].T @ centered[:-lag] / nobs
        covariance += weight * (gamma + gamma.T)
    return (covariance + covariance.T) / 2


def conditional_arrays(
    returns: np.ndarray,
    centered_factors: np.ndarray,
    z: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Return q and h for E[(r,zr) * (1-theta'(x,zx))] = 0."""
    returns = np.asarray(returns, dtype=float)
    centered_factors = np.asarray(centered_factors, dtype=float)
    z = np.asarray(z, dtype=float)
    q = np.column_stack([returns, z[:, None] * returns])
    h = np.column_stack([centered_factors, z[:, None] * centered_factors])
    return q, h


def moment_values(q: np.ndarray, h: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """Monthly linear GMM moments q_t * (1 - h_t' theta)."""
    sdf = 1 - h @ theta
    return q * sdf[:, None]


def _matrix_diagnostics(matrix: np.ndarray, tolerance: float) -> dict[str, float | int]:
    singular = np.linalg.svd(matrix, compute_uv=False)
    threshold = tolerance * singular.max() if singular.size else 0.0
    positive = singular[singular > threshold]
    return {
        "rank": int((singular > threshold).sum()),
        "smallest_singular": float(singular.min()) if singular.size else np.nan,
        "condition_number": (float(positive.max() / positive.min()) if positive.size else np.inf),
    }


@dataclass
class LinearGMMResult:
    theta_one_step: np.ndarray
    theta_two_step: np.ndarray
    covariance_one_step: np.ndarray
    covariance_two_step: np.ndarray
    moments_one_step: np.ndarray
    moments_two_step: np.ndarray
    weight_two_step: np.ndarray
    identification_rank: int
    identification_condition: float
    identification_smallest_singular: float
    moment_covariance_rank: int
    moment_covariance_condition: float
    j_statistic: float
    j_df: int
    j_pvalue: float
    nw_lags: int


def linear_gmm(
    q: np.ndarray,
    h: np.ndarray,
    nlags: int = 3,
    tolerance: float = 1e-10,
) -> LinearGMMResult:
    """Fit identity and two-step linear GMM without nonlinear optimization."""
    q = np.asarray(q, dtype=float)
    h = np.asarray(h, dtype=float)
    if q.ndim != 2 or h.ndim != 2 or len(q) != len(h):
        raise ValueError("q and h must be two-dimensional with equal row counts")
    nobs, moment_count = q.shape
    parameter_count = h.shape[1]
    d_values = np.einsum("ti,tj->tij", q, h)
    d_bar = d_values.mean(axis=0)
    q_bar = q.mean(axis=0)
    identity = np.eye(moment_count)

    theta_one = np.linalg.lstsq(d_bar, q_bar, rcond=tolerance)[0]
    moments_one = q - np.einsum("tij,j->ti", d_values, theta_one)
    s_one = long_run_covariance(moments_one, nlags)
    weight = np.linalg.pinv(s_one, rcond=tolerance, hermitian=True)
    weight = (weight + weight.T) / 2

    eigenvalues, eigenvectors = np.linalg.eigh(weight)
    largest = max(float(eigenvalues.max()), 0.0)
    keep = eigenvalues > tolerance * largest
    if not keep.any():
        raise np.linalg.LinAlgError("Two-step weight matrix has zero numerical rank")
    square_root_weight = np.sqrt(eigenvalues[keep])[:, None] * eigenvectors[:, keep].T
    theta_two = np.linalg.lstsq(
        square_root_weight @ d_bar,
        square_root_weight @ q_bar,
        rcond=tolerance,
    )[0]
    moments_two = q - np.einsum("tij,j->ti", d_values, theta_two)

    def covariance_for(theta_moments: np.ndarray, estimation_weight: np.ndarray):
        meat = long_run_covariance(theta_moments, nlags)
        middle = d_bar.T @ estimation_weight @ d_bar
        bread = np.linalg.pinv(middle, rcond=tolerance, hermitian=True)
        return bread @ d_bar.T @ estimation_weight @ meat @ estimation_weight @ d_bar @ bread / nobs

    covariance_one = covariance_for(moments_one, identity)
    covariance_two = covariance_for(moments_two, weight)
    identification = _matrix_diagnostics(d_bar, tolerance)
    covariance_diagnostics = _matrix_diagnostics(s_one, tolerance)
    mean_two = moments_two.mean(axis=0)
    full_rank = (
        identification["rank"] == parameter_count
        and covariance_diagnostics["rank"] == moment_count
        and moment_count > parameter_count
    )
    j_statistic = float(nobs * mean_two @ weight @ mean_two) if full_rank else np.nan
    j_df = moment_count - parameter_count if full_rank else 0
    j_pvalue = float(stats.chi2.sf(j_statistic, j_df)) if full_rank else np.nan

    return LinearGMMResult(
        theta_one_step=theta_one,
        theta_two_step=theta_two,
        covariance_one_step=covariance_one,
        covariance_two_step=covariance_two,
        moments_one_step=moments_one,
        moments_two_step=moments_two,
        weight_two_step=weight,
        identification_rank=int(identification["rank"]),
        identification_condition=float(identification["condition_number"]),
        identification_smallest_singular=float(identification["smallest_singular"]),
        moment_covariance_rank=int(covariance_diagnostics["rank"]),
        moment_covariance_condition=float(covariance_diagnostics["condition_number"]),
        j_statistic=j_statistic,
        j_df=j_df,
        j_pvalue=j_pvalue,
        nw_lags=nlags,
    )


def wald_last_parameters(
    theta: np.ndarray,
    covariance: np.ndarray,
    count: int,
    tolerance: float = 1e-10,
) -> tuple[float, int, float]:
    """Wald test that the final ``count`` parameters jointly equal zero."""
    selected = theta[-count:]
    selected_covariance = covariance[-count:, -count:]
    diagnostics = _matrix_diagnostics(selected_covariance, tolerance)
    if diagnostics["rank"] != count:
        return np.nan, 0, np.nan
    statistic = float(
        selected @ np.linalg.pinv(selected_covariance, rcond=tolerance, hermitian=True) @ selected
    )
    return statistic, count, float(stats.chi2.sf(statistic, count))


def fixed_parameter_state_test(
    pricing_errors: np.ndarray,
    high: np.ndarray,
    nlags: int = 3,
    tolerance: float = 1e-10,
) -> tuple[float, int, float, int, float]:
    """HAC joint test of fixed-parameter H*u and L*u holdout moments."""
    high = np.asarray(high, dtype=bool)
    moments = np.column_stack([pricing_errors * high[:, None], pricing_errors * (~high)[:, None]])
    covariance = long_run_covariance(moments, nlags)
    diagnostics = _matrix_diagnostics(covariance, tolerance)
    rank = int(diagnostics["rank"])
    if rank != moments.shape[1]:
        return np.nan, 0, np.nan, rank, float(diagnostics["condition_number"])
    mean = moments.mean(axis=0)
    statistic = float(
        len(moments) * mean @ np.linalg.pinv(covariance, rcond=tolerance, hermitian=True) @ mean
    )
    return (
        statistic,
        rank,
        float(stats.chi2.sf(statistic, rank)),
        rank,
        float(diagnostics["condition_number"]),
    )
