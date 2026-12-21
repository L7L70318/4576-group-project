"""Phase 1 maturity attribution on the original 12-asset GMM samples."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from project.asset_pricing import (
    FACTORS,
    PAPER_END,
    TEST_ASSETS,
    automatic_nw_lags,
    long_run_covariance,
)
from project.extension_analysis.decomposition import exact_gmm
from project.extension_analysis.portfolio_audit import extended_inputs
from project.paths import EXTENSION_TABLES, ROOT, load_config

OUT = ROOT / "results/extension/08_maturity_phase1"
EPISODE = (pd.Timestamp("2003-09-30"), pd.Timestamp("2014-02-28"))


from .basis_momentum import next_contract_returns


def portfolio_legs(panel, weights, original):
    snapshot = pd.read_parquet(ROOT / "data/interim/wrds_month_end_contracts.parquet")
    held = next_contract_returns(
        snapshot, panel, load_config()["data_preparation"]["max_quote_age_days"]
    )
    keys = ["date", "paper_code"]
    contracts = panel[keys + ["selected_futcode", "excess_return"]].merge(
        held, on=keys, how="left", validate="one_to_one"
    )
    members = (
        weights[weights.portfolio.isin(["P1", "P2", "C5"])]
        .merge(contracts, on=keys, how="left", validate="many_to_one")
        .replace({"portfolio": {"C5": "CARRY"}})
    )
    assert members.selected_futcode.eq(members.n1_futcode).all()
    np.testing.assert_allclose(members.excess_return, members.n1_return, atol=1e-12)
    members["spread"] = members.n1_return - members.n2_return
    legs = members.rename(columns={"n1_return": "near", "n2_return": "far"})
    names = ["near", "far", "spread"]
    legs[names] = legs[names].mul(legs.weight, axis=0)
    groups = legs.groupby(["portfolio", "date"])
    sums = groups[names].sum().where(groups[names].count().eq(groups.size(), axis=0))
    returns = {}
    audit = []
    for asset in original:
        r = sums.loc[asset].reindex(original.index)
        np.testing.assert_allclose(r.near, original[asset], atol=1e-12)
        sub = members[members.portfolio.eq(asset)]
        missing = sub[sub.n2_return.isna() & sub.date.isin(r.near.dropna().index)]
        audit.append(
            {
                "asset": asset,
                "holdings": len(sub),
                "missing_far_holdings": sub.n2_return.isna().sum(),
                "original_months": r.near.count(),
                "matched_months": r.dropna().shape[0],
                "missing_far_by_commodity": missing.paper_code.value_counts().to_json(),
                "lost_dates": " ".join(
                    missing.date.dt.strftime("%Y-%m").drop_duplicates().sort_values()
                ),
                "max_near_replication_error": (r.near - original[asset]).abs().max(),
                "max_return_identity_error": (r.near - r.far - r.spread).abs().max(),
            }
        )
        returns[asset] = r
    return returns, pd.DataFrame(audit)


def pricing(sample, legs, label, window=0, rejected=None, saved=None):
    # The archived coefficients omit the jointly fitted factor means. Recover them
    # on the original sample before restricting dates for the maturity comparison.
    fit = exact_gmm(sample)
    b = fit["b"]
    if saved is not None:
        original_b = saved[[f"b_{f}" for f in FACTORS]].to_numpy(float)
        np.testing.assert_allclose(b, original_b, rtol=2e-3, atol=5e-4)
        b = original_b
    sdf = 1 - (sample[FACTORS] - fit["factor_mean"]).dot(b)
    pair = {a: legs[a].loc[sample.index].mul(sdf, axis=0) for a in ["P1", "P2"]}
    pair["P2-P1"] = pair["P2"] - pair["P1"]
    dates = pair["P2-P1"].dropna().index
    rows = []
    for asset, moments in pair.items():
        matched = moments.loc[dates]
        residual = (matched.near - matched.far - matched.spread).abs().max()
        assert residual < 1e-12
        se = np.sqrt(np.diag(long_run_covariance(matched)) / len(matched)) * 1e4
        rows.append(
            dict(
                sample=label,
                window=window,
                start=sample.index.min(),
                end=sample.index.max(),
                original_reject_5pct=rejected,
                asset=asset,
                original_n=len(sample),
                matched_n=len(dates),
                original_near_bp=moments.near.mean() * 1e4,
                **{col + "_bp": matched[col].mean() * 1e4 for col in matched},
                **{col + "_hac_se_bp": value for col, value in zip(matched, se)},
                max_moment_identity_error=residual,
            )
        )
    return rows


def carry_exposure(legs):
    shock = pd.read_parquet(ROOT / "data/processed/equity_volatility_monthly.parquet")[
        "delta_vol_equity_g20_proxy"
    ].rename("shock")
    data = legs.join(shock)
    rows = []
    for period, frame in [("paper", data.loc[:PAPER_END]), ("extended", data)]:
        matched = frame.dropna()
        results = {}
        for label, d, col in [
            ("original_near", frame.dropna(subset=["near", "shock"]), "near"),
            *((leg, matched, leg) for leg in ["near", "far", "spread"]),
        ]:
            lags = automatic_nw_lags(len(d))
            fit = sm.OLS(d[col], sm.add_constant(d.shock)).fit(
                cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": False}
            )
            results[label] = fit.params
            rows.append(
                {
                    "sample": period,
                    "component": label,
                    "start": d.index.min(),
                    "end": d.index.max(),
                    "months": len(d),
                    "beta": fit.params.shock,
                    "hac_se": fit.bse.shock,
                    "ci_low": fit.conf_int().loc["shock", 0],
                    "ci_high": fit.conf_int().loc["shock", 1],
                    "hac_p": fit.pvalues.shock,
                    "lags": lags,
                }
            )
        np.testing.assert_allclose(results["near"], results["far"] + results["spread"], atol=1e-12)
    return pd.DataFrame(rows)


def plot(table):
    fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True, sharey=True)
    for window, ax in zip([120, 180], axes):
        d = table[(table.window == window) & (table.asset == "P2-P1")]
        ax.axvspan(*EPISODE, color="#ebe6d7", label="Previously identified episode")
        ax.axhline(0, color="#999999", lw=0.8)
        for col, name, color in [
            ("near_bp", "Near (matched)", "#152e43"),
            ("far_bp", "Next contract", "#207e75"),
            ("spread_bp", "Near minus next", "#b05d32"),
        ]:
            ax.plot(d.end, d[col], label=name, color=color)
        ax.set_title(f"{window}-month window", loc="left")
        ax.set_ylabel("bp per month")
    axes[0].legend(ncol=2, fontsize=8)
    axes[1].set_xlabel("Window end")
    fig.suptitle("Signed P2 minus P1 pricing error by maturity")
    fig.tight_layout()
    fig.savefig(OUT / "rolling_p2_p1.png", dpi=180)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    panel, assets, factors, weights = extended_inputs()
    original = assets[["P1", "P2"]].join(factors.CARRY)
    legs, audit = portfolio_legs(panel, weights, original)
    common = assets[TEST_ASSETS].join(factors[FACTORS]).dropna()
    source = EXTENSION_TABLES / "02_source"
    ext = (
        pd.read_csv(source / "p1_p2_exclusion_full_sample.csv")
        .query("model == 'all_12_assets'")
        .iloc[0]
    )
    paper_parameters = (
        pd.read_csv(
            ROOT / "results/replication/tables/asset_pricing/table3_parameter_estimates.csv"
        )
        .query("model == 'three_factor' and method == 'two_step_optimal'")
        .set_index("parameter")
    )
    rows = pricing(common.loc[:PAPER_END], legs, "paper", saved=paper_parameters.estimate_monthly)
    rows += pricing(common, legs, "extended", saved=ext)
    rolling = pd.read_csv(source / "p1_p2_exclusion_rolling_j.csv", parse_dates=["start", "end"])
    for _, row in rolling.query("model == 'all_12_assets'").iterrows():
        sample = common.loc[row.start : row.end]
        assert len(sample) == row.window_months
        rows += pricing(sample, legs, "rolling", row.window_months, row.reject_5_percent, row)
    table = pd.DataFrame(rows)
    prior = pd.read_csv(source / "rejection_region_asset_errors.csv", parse_dates=["window_end"])
    check = prior[prior.asset.isin(["P1", "P2"])].merge(
        table.query("window == 120"),
        left_on=["window_end", "asset"],
        right_on=["end", "asset"],
        validate="one_to_one",
    )
    assert len(check) == len(prior[prior.asset.isin(["P1", "P2"])])
    np.testing.assert_allclose(check.pricing_error_bps, check.original_near_bp, atol=0.05)
    audit["max_discounted_identity_error"] = audit.asset.map(
        table.groupby("asset").max_moment_identity_error.max()
    )
    audit["max_archived_episode_error_diff_bp"] = audit.asset.map(
        (check.pricing_error_bps - check.original_near_bp).abs().groupby(check.asset).max()
    )
    np.testing.assert_array_less(audit.max_return_identity_error, 1e-12)
    audit.to_csv(OUT / "contract_coverage_identity.csv", index=False)
    table.to_csv(OUT / "pricing_error_decomposition.csv", index=False)
    carry_exposure(legs["CARRY"]).to_csv(OUT / "carry_volatility_exposure.csv", index=False)
    plot(table)


if __name__ == "__main__":
    main()
