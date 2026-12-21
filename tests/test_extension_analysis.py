import numpy as np
import pandas as pd

from project.extension_analysis import hhi_shrinkage, slope_screen, table_robustness, vix_states


def test_full_slope_paper_sample_is_paired_and_diversified():
    sample = table_robustness.construct_sample(False)
    assert len(sample["original"]) == len(sample["quartile"]) == 427
    assert sample["original"].index.equals(sample["quartile"].index)

    original_hhi, quartile_hhi = table_robustness.hhi_frames(sample)
    paired_dates = sample["original"].index
    original_values = original_hhi.reindex(paired_dates).to_numpy()
    quartile_values = quartile_hhi.reindex(paired_dates).to_numpy()
    assert np.nanmean(quartile_values) < np.nanmean(original_values)
    assert np.isfinite(quartile_values).all()


def test_vix_uses_formation_month_for_next_month_return():
    vix = vix_states.vix_series().reset_index()
    expected = vix["formation_month"] + pd.offsets.MonthEnd(1)
    assert expected.equals(vix["return_month"])
    assert vix["VIX"].notna().all()


def test_hhi_pca_target_is_positive_definite_and_uses_hhi():
    rng = np.random.default_rng(4576)
    moments = rng.normal(size=(180, 8))
    hhi = np.full((180, 4), 0.2)
    hhi[:, 0] = np.linspace(0.1, 1.0, 180)
    moments[:, 0] *= 1 + 3 * hhi[:, 0]
    hac = hhi_shrinkage.positive_definite(np.cov(moments, rowvar=False))

    target, beta = hhi_shrinkage.hhi_pca_target(hac, moments, hhi, nassets=4)

    assert np.linalg.eigvalsh(target).min() > 0
    assert np.isfinite(target).all()
    assert beta > 0


def test_basis_momentum_signal_uses_trailing_near_minus_deferred_returns():
    dates = pd.date_range("2000-01-31", periods=13, freq="ME")
    strategies = pd.DataFrame(
        {
            "contrcode": 1,
            "return_date": dates,
            "near_return": 0.02,
            "deferred_return": 0.01,
        }
    )

    signal = slope_screen.basis_momentum_signal(strategies)

    assert len(signal) == 2
    expected = (1.02**12 - 1) - (1.01**12 - 1)
    assert np.allclose(signal.basis_momentum, expected)
