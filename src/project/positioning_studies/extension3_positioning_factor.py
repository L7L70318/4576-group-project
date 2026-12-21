"""Compare the three-factor SDF with a CFTC positioning return factor."""
from pathlib import Path

import numpy as np
import pandas as pd

from project.paths import ROOT
from project.asset_pricing import TEST_ASSETS, FACTORS, construct_baseline_returns
from project.extension1 import calendar_hac_fit
from project.portfolios import make_portfolios

from project.paths import study_settings

SETTINGS = study_settings("extension3_positioning_factor")

SPLIT = pd.Timestamp(SETTINGS["training_end"])
OUT = ROOT / "results/extension/extension3_positioning_factor"


def strict_baseline_returns(panel):
    """Keep the replication assets and use the extension's strict-sign C5."""
    assets, factors, _ = construct_baseline_returns(panel)
    strict_returns, _ = make_portfolios(panel, carry_policy="strict")
    return assets, factors.assign(CARRY=strict_returns["C5"])


def fit_sdf(train, assets, factors):
    center = train[factors].mean()
    loading_matrix = train[assets].to_numpy().T @ (train[factors] - center).to_numpy()
    loading_matrix /= len(train)
    loading, _, rank, _ = np.linalg.lstsq(loading_matrix, train[assets].mean(), rcond=None)
    if rank != len(factors):
        raise ValueError("Pricing moments do not identify every loading")
    return center, pd.Series(loading, index=factors)


def interval(base, augmented):
    """Paired 12-calendar-month moving-block CI, conditional on fitted SDFs."""
    calendar = pd.date_range(base.index.min(), base.index.max(), freq="ME")
    left, right = [x.reindex(calendar).to_numpy() for x in (base, augmented)]
    rng = np.random.default_rng(SETTINGS["seed"])
    block = SETTINGS["block_months"]
    starts = rng.integers(0, len(calendar)-block+1, size=(SETTINGS["bootstrap_draws"], int(np.ceil(len(calendar)/block))))
    idx = (starts[:, :, None] + np.arange(block)).reshape(len(starts), -1)[:, :len(calendar)]
    errors = [1200*np.sqrt(np.mean(np.nanmean(values[idx], axis=1)**2, axis=1))
              for values in (left, right)]
    return np.quantile(errors[1]-errors[0], [.025, .975])


def evaluate(data, case, carry_policy, extra_factor="POSITION"):
    train, test = data.loc[:SPLIT], data.loc[data.index > SPLIT]
    rows, errors, params = [], [], []
    for design, fitting, evaluation in [
        ("future_all", TEST_ASSETS, TEST_ASSETS),
        ("future_held_out_sectors", TEST_ASSETS[:9], TEST_ASSETS[9:]),
    ]:
        moments, comparisons = [], []
        for model, factors in [("three", FACTORS), ("four", [*FACTORS, extra_factor])]:
            center, loading = fit_sdf(train, fitting, factors)
            for factor in factors:
                params.append(dict(case=case, carry=carry_policy, design=design, model=model,
                                   factor=factor, b=loading[factor], train_mean=center[factor]))
            for period, sample, assets in [("train_fit", train, fitting), ("future", test, evaluation)]:
                discount = 1 - (sample[factors]-center) @ loading
                discounted = sample[assets].mul(discount, axis=0)
                mean = discounted.mean()*1200
                row = dict(case=case, carry=carry_policy, design=design, model=model,
                           period=period, months=len(sample), start=sample.index.min(),
                           end=sample.index.max(), assets=len(assets),
                           rmse_ann_pp=np.sqrt(np.mean(mean**2)), mae_ann_pp=mean.abs().mean())
                rows.append(row)
                if period == "future":
                    moments.append(discounted)
                    comparisons.append(row)
                    errors.extend(dict(case=case, carry=carry_policy, design=design, model=model,
                                       asset=asset, error_ann_pp=value) for asset, value in mean.items())
        lo, hi = interval(*moments)
        comparisons[1].update(delta_rmse= comparisons[1]["rmse_ann_pp"]-comparisons[0]["rmse_ann_pp"],
                              delta_ci_low=lo, delta_ci_high=hi)
    return rows, errors, params


def run():
    panel = pd.read_parquet(ROOT / "data/processed/commodity_monthly.parquet")
    assets, factors = strict_baseline_returns(panel.loc[panel.date.ge("1999-01-31")])
    combined = assets.join(factors)
    # Use the baseline study's strict C5 consistently across both release calendars.
    rows, errors, params, alphas = [], [], [], []
    samples = {}
    for case in ["baseline", "release_buffer_7d"]:
        position = pd.read_parquet(ROOT / f"results/extension/extension1_20261102/{case}/positioning_returns.parquet")
        samples[case] = combined.join(
            position.positioning_ls.rename("POSITION")).dropna()
    common = samples["baseline"].index.intersection(samples["release_buffer_7d"].index)
    for case, frame in samples.items():
        data = frame.loc[common]
        for period, sample in [("train", data.loc[:SPLIT]), ("future", data.loc[data.index > SPLIT])]:
            fit = calendar_hac_fit(sample, "POSITION", FACTORS, 6).iloc[0]
            alphas.append(dict(case=case, period=period, months=fit.nobs,
                               alpha_ann_pp=1200*fit.estimate, p=fit.p_two_sided))
        summary, detail, coefficients = evaluate(data, case, "strict")
        rows.extend(summary)
        errors.extend(detail)
        params.extend(coefficients)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, records in [("pricing_summary", rows), ("pricing_errors", errors),
                          ("sdf_loadings", params), ("factor_spanning", alphas)]:
        pd.DataFrame(records).to_csv(OUT / f"{name}.csv", index=False)


def main():
    run()


if __name__ == "__main__":
    main()
