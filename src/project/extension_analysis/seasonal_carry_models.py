"""Price fixed original assets with three investable carry factors on shared dates."""

import numpy as np
import pandas as pd
from scipy.stats import chi2

from project.asset_pricing import (
    PAPER_END,
    TEST_ASSETS,
    table8_equity_volatility_results,
    time_series_table,
)
from project.extension_analysis.decomposition import exact_gmm
from project.extension_analysis.portfolio_audit import extended_inputs
from project.extension_analysis.seasonality_phase1 import METHODS, history_signals
from project.paths import EXTENSION_TABLES, ROOT

from project.paths import study_settings

SETTINGS = study_settings("seasonal_carry_models")

OUT = ROOT / "results/extension/11_seasonal_carry_models"
NAMES = ["raw", "historical", "seasonal"]


def factor_legs(universe, signal):
    ordered = universe.sort_values(["date", signal, "paper_code"])
    groups = ordered.groupby("date")
    position = groups.cumcount()
    count = groups[signal].transform("size")

    leg_size = SETTINGS["leg_size"]

    def leg(mask):
        returns = ordered.loc[mask & (count >= 2 * leg_size)].groupby("date").excess_return
        return returns.mean().where(returns.count() == leg_size)

    long = leg(position < leg_size)
    short = -leg(position >= count - leg_size)
    return pd.DataFrame({"C5": long + short, "C5_long": long, "C5_short": short})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data, assets, factors, _ = extended_inputs()
    panel = history_signals(data[data.mapping_status.eq("verified")])
    universe = panel[panel.selected_futcode.notna() & panel.raw.notna()]
    old = factor_legs(universe, "raw").reindex(factors.index)
    np.testing.assert_allclose(old.C5, factors.CARRY, atol=1e-12)
    eligible = universe.dropna(subset=METHODS)
    legs = {name: factor_legs(eligible, signal) for name, signal in zip(NAMES, METHODS)}
    equity = pd.read_parquet(ROOT / "data/processed/equity_volatility_monthly.parquet")
    audit = table8_equity_volatility_results(
        assets.loc[:PAPER_END], factors.loc[:PAPER_END], old.loc[:PAPER_END], equity
    )
    rep = ROOT / "results/replication/tables/equity_volatility"
    for key, file, cols in [
        ("panel_a", "table8_panel_a_time_series", ["n_months", "beta_DELTA_VOL_EQUITY"]),
        (
            "panel_b_model",
            "table8_panel_b_cross_sectional_model",
            ["n_months", "lambda_DELTA_VOL_EQUITY_monthly", "r2_ols_percent"],
        ),
    ]:
        np.testing.assert_allclose(
            audit[key][cols], pd.read_csv(rep / (file + ".csv"))[cols], atol=1e-8
        )
    carry = pd.DataFrame({k: v.C5 for k, v in legs.items()})
    carry.to_csv(OUT / "carry_returns.csv")
    shared = assets[TEST_ASSETS].join(factors[["AVG", "CMOM"]]).join(carry).dropna()
    windows = pd.read_csv(
        EXTENSION_TABLES / "01_instability/rolling_gmm_j_tests.csv", parse_dates=["start", "end"]
    )
    episode = windows[windows.end.between("2003-09-30", "2014-02-28")]
    samples = [("paper", shared.loc[:PAPER_END]), ("extended", shared)]
    samples.extend(
        (f"episode_{w.window_months}", shared.loc[w.start : w.end]) for w in episode.itertuples()
    )
    pricing, details = [], []
    for period, d in samples:
        for name in NAMES:
            fit = exact_gmm(d.assign(CARRY=d[name]))
            errors = pd.Series(
                fit["moments"][:, : len(TEST_ASSETS)].mean(axis=0) * 10000, index=TEST_ASSETS
            )
            info = {"sample": period, "model": name, "n": len(d), "start": d.index.min(), "end": d.index.max()}
            pricing.append(
                dict(
                    **info,
                    p1_bp=errors.P1,
                    p2_bp=errors.P2,
                    spread_bp=errors.P2 - errors.P1,
                    rmse_bp=np.sqrt(np.mean(errors**2)),
                    j=fit["j_statistic"],
                    j_asymptotic_p=chi2.sf(fit["j_statistic"], len(TEST_ASSETS) - 3),
                )
            )
            details.extend(dict(**info, asset=a, error_bp=x) for a, x in errors.items())
    pd.DataFrame(pricing).to_csv(OUT / "model_comparison.csv", index=False)
    pd.DataFrame(details).to_csv(OUT / "asset_pricing_errors.csv", index=False)
    a_rows, b_rows, b_errors, spanning = [], [], [], []
    for period, d in samples[:2]:
        dates = d.index.intersection(equity.delta_vol_equity_g20_proxy.dropna().index)
        idx = {"sample": period, "start": dates.min(), "end": dates.max()}
        base = table8_equity_volatility_results(
            assets.loc[dates], factors.loc[dates], legs["raw"].loc[dates], equity.loc[dates]
        )
        b_rows.append(base["panel_b_model"].assign(sample=period))
        b_errors.append(base["panel_b_pricing"].assign(sample=period))
        shock = equity.loc[dates, ["delta_vol_equity_g20_proxy"]].rename(
            columns={"delta_vol_equity_g20_proxy": "shock"}
        )
        for name, leg in {
            **legs,
            "seasonal_minus_historical": legs["seasonal"] - legs["historical"],
        }.items():
            reg, _ = time_series_table(leg.loc[dates], shock, name)
            assert abs(reg.beta_shock.iloc[0] - reg.beta_shock.iloc[1:].sum()) < 1e-10
            a_rows.append(reg.assign(**idx))
        span, _ = time_series_table(
            d[["seasonal"]], d[["AVG", "historical", "CMOM"]], "seasonal_spanning"
        )
        spanning.append(
            span.assign(
                sample=period,
                start=d.index.min(),
                end=d.index.max(),
                correlation_historical=d.seasonal.corr(d.historical),
            )
        )
    for rows, name in [
        (a_rows, "table8_panel_a"),
        (b_rows, "table8_panel_b"),
        (b_errors, "table8_panel_b_errors"),
        (spanning, "spanning"),
    ]:
        pd.concat(rows, ignore_index=True).to_csv(OUT / (name + ".csv"), index=False)


if __name__ == "__main__":
    main()
