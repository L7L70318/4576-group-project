import numpy as np

from project.dynamic_sdf.estimation import (
    conditional_arrays,
    linear_gmm,
    long_run_covariance,
    moment_values,
)


def test_conditional_moment_identity():
    rng = np.random.default_rng(4576)
    returns = rng.normal(size=(30, 4))
    factors = rng.normal(size=(30, 3))
    z = rng.normal(size=30)
    theta = rng.normal(size=6)
    q, h = conditional_arrays(returns, factors, z)
    actual = moment_values(q, h, theta)
    sdf = 1 - factors @ theta[:3] - (z[:, None] * factors) @ theta[3:]
    expected = np.column_stack([returns * sdf[:, None], z[:, None] * returns * sdf[:, None]])
    assert np.allclose(actual, expected)


def test_hac_is_symmetric_and_nearly_positive_semidefinite():
    rng = np.random.default_rng(8)
    covariance = long_run_covariance(rng.normal(size=(200, 9)), nlags=6)
    assert np.allclose(covariance, covariance.T)
    assert np.linalg.eigvalsh(covariance).min() > -1e-10


def test_linear_gmm_recovers_identified_coefficients():
    rng = np.random.default_rng(9)
    nobs, nmoments, nparameters = 20_000, 10, 3
    h = rng.uniform(-0.5, 0.5, size=(nobs, nparameters))
    loadings = rng.normal(size=(nmoments, nparameters))
    residuals = h @ loadings.T + rng.normal(scale=0.3, size=(nobs, nmoments))
    residuals -= residuals.mean(axis=0)
    # Construct moments with an exact known SDF coefficient through rescaling.
    target = np.array([0.15, -0.10, 0.08])
    scale = 1 - h @ target
    q = residuals / scale[:, None]
    result = linear_gmm(q, h, nlags=0)
    assert result.identification_rank == nparameters
    assert np.allclose(result.theta_one_step, target, atol=0.03)


def test_dynamic_restriction_matches_constant_sdf():
    rng = np.random.default_rng(10)
    x = rng.normal(size=(50, 3))
    z = rng.normal(size=50)
    b = rng.normal(size=3)
    dynamic = 1 - np.column_stack([x, z[:, None] * x]) @ np.r_[b, np.zeros(3)]
    constant = 1 - x @ b
    assert np.allclose(dynamic, constant)
