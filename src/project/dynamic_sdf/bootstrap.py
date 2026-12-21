"""Circular-block bootstrap of one-step VIX-SDF holdout improvements."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from project.dynamic_sdf.estimation import conditional_arrays

from project.paths import ROOT
from project.paths import study_settings

SETTINGS = study_settings("bootstrap")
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
BLOCK_LENGTHS = SETTINGS["block_lengths"]
N_DRAWS = SETTINGS["n_draws"]
SEED = SETTINGS["seed"]


def circular_indices(size: int, block_length: int, rng: np.random.Generator) -> np.ndarray:
    block_count = int(np.ceil(size / block_length))
    starts = rng.integers(0, size, size=block_count)
    offsets = np.arange(block_length)
    return ((starts[:, None] + offsets) % size).ravel()[:size]


def one_step(q: np.ndarray, h: np.ndarray) -> np.ndarray:
    d_bar = np.einsum("ti,tj->ij", q, h) / len(q)
    return np.linalg.lstsq(d_bar, q.mean(axis=0), rcond=1e-10)[0]


def pricing_rmse(errors: np.ndarray, mask: np.ndarray) -> float:
    means = errors[mask].mean(axis=0)
    return float(np.sqrt(np.mean(means**2)) * 10_000)


def main(input_path=DEFAULT_INPUT, output=DEFAULT_OUTPUT):

    output.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(input_path)
    train = data[data.proposed_split.eq("train")]
    holdout = data[data.proposed_split.eq("holdout")]
    train_returns = train[ASSETS].to_numpy(float)
    train_factors = train[FACTORS].to_numpy(float)
    train_vix = train.VIX.to_numpy(float)
    holdout_returns = holdout[ASSETS].to_numpy(float)
    holdout_factors = holdout[FACTORS].to_numpy(float)
    holdout_vix = holdout.VIX.to_numpy(float)
    rng = np.random.default_rng(SEED)
    rows = []

    for block_length in BLOCK_LENGTHS:
        for draw in range(N_DRAWS):
            train_index = circular_indices(len(train), block_length, rng)
            holdout_index = circular_indices(len(holdout), block_length, rng)
            r_train = train_returns[train_index]
            f_train = train_factors[train_index]
            v_train = train_vix[train_index]
            r_holdout = holdout_returns[holdout_index]
            f_holdout = holdout_factors[holdout_index]
            v_holdout = holdout_vix[holdout_index]

            mu = f_train.mean(axis=0)
            vix_mean = v_train.mean()
            vix_std = v_train.std(ddof=0)
            threshold = np.median(v_train)
            if vix_std <= 0:
                continue
            x_train = f_train - mu
            z_train = (v_train - vix_mean) / vix_std
            x_holdout = f_holdout - mu
            z_holdout = (v_holdout - vix_mean) / vix_std

            b_constant = one_step(r_train, x_train)
            q_dynamic, h_dynamic = conditional_arrays(r_train, x_train, z_train)
            b_dynamic = one_step(q_dynamic, h_dynamic)
            m_constant = 1 - x_holdout @ b_constant
            m_dynamic = 1 - np.column_stack([x_holdout, z_holdout[:, None] * x_holdout]) @ b_dynamic
            errors_constant = r_holdout * m_constant[:, None]
            errors_dynamic = r_holdout * m_dynamic[:, None]
            high = v_holdout > threshold
            for state, mask in {
                "all": np.ones(len(holdout), dtype=bool),
                "high": high,
                "low": ~high,
            }.items():
                if not mask.any():
                    continue
                constant_rmse = pricing_rmse(errors_constant, mask)
                dynamic_rmse = pricing_rmse(errors_dynamic, mask)
                rows.append(
                    {
                        "block_length": block_length,
                        "draw": draw,
                        "state": state,
                        "state_months": int(mask.sum()),
                        "constant_rmse_bps": constant_rmse,
                        "dynamic_rmse_bps": dynamic_rmse,
                        "rmse_improvement_bps": constant_rmse - dynamic_rmse,
                        "b1_AVG": b_dynamic[3],
                        "b1_CARRY": b_dynamic[4],
                        "b1_CMOM": b_dynamic[5],
                    }
                )

    draws = pd.DataFrame(rows)
    summary = (
        draws.groupby(["block_length", "state"])
        .agg(
            valid_draws=("draw", "size"),
            mean_improvement_bps=("rmse_improvement_bps", "mean"),
            median_improvement_bps=("rmse_improvement_bps", "median"),
            improvement_ci_2_5=("rmse_improvement_bps", lambda x: x.quantile(0.025)),
            improvement_ci_97_5=("rmse_improvement_bps", lambda x: x.quantile(0.975)),
            share_draws_improved=("rmse_improvement_bps", lambda x: (x > 0).mean()),
            median_state_months=("state_months", "median"),
        )
        .reset_index()
    )
    b1_summary = (
        draws[draws.state.eq("all")]
        .groupby("block_length")
        .agg(
            b1_AVG_median=("b1_AVG", "median"),
            b1_AVG_2_5=("b1_AVG", lambda x: x.quantile(0.025)),
            b1_AVG_97_5=("b1_AVG", lambda x: x.quantile(0.975)),
            b1_CARRY_median=("b1_CARRY", "median"),
            b1_CARRY_2_5=("b1_CARRY", lambda x: x.quantile(0.025)),
            b1_CARRY_97_5=("b1_CARRY", lambda x: x.quantile(0.975)),
            b1_CMOM_median=("b1_CMOM", "median"),
            b1_CMOM_2_5=("b1_CMOM", lambda x: x.quantile(0.025)),
            b1_CMOM_97_5=("b1_CMOM", lambda x: x.quantile(0.975)),
        )
        .reset_index()
    )
    draws.to_csv(output / "bootstrap_draws.csv", index=False)
    summary.to_csv(output / "bootstrap_comparison.csv", index=False)
    b1_summary.to_csv(output / "bootstrap_b1.csv", index=False)
    print(summary.to_string(index=False))
    print("\nB1 COEFFICIENTS")
    print(b1_summary.to_string(index=False))


if __name__ == "__main__":
    main()
