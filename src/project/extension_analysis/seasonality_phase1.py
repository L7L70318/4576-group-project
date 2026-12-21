"""Compare three prespecified carry sorts using the original fitted commodity SDF."""

import numpy as np
import pandas as pd
from scipy.stats import norm

from project.asset_pricing import FACTORS, PAPER_END, TEST_ASSETS, automatic_nw_lags
from project.extension_analysis.decomposition import exact_gmm
from project.extension_analysis.portfolio_audit import extended_inputs
from project.paths import EXTENSION_TABLES, ROOT

from project.paths import study_settings

SETTINGS = study_settings("seasonality_phase1")

OUT = ROOT / "results/extension/09_seasonality_phase1"
METHODS = ["raw", "all_months", "same_month"]


def history_signals(panel):
    slope = panel.pivot(index="formation_date", columns="paper_code", values="slope")
    dates = pd.date_range(slope.index.min(), slope.index.max(), freq="ME", name="formation_date")
    slope = slope.reindex(dates)
    prior = slope.shift(1).rolling(12 * SETTINGS["history_years"], min_periods=SETTINGS["minimum_history"]).median()
    seasonal = slope.groupby(slope.index.month).transform(
        lambda x: x.shift(1).rolling(SETTINGS["history_years"], min_periods=SETTINGS["minimum_history"]).median()
    )
    baseline = pd.concat(
        [
            (slope - prior).stack().rename("all_months"),
            (slope - seasonal).stack().rename("same_month"),
        ],
        axis=1,
    )
    return panel.join(baseline, on=["formation_date", "paper_code"]).rename(
        columns={"slope": "raw"}
    )


def sort_portfolios(universe, signal, eligibility=None):
    # Match make_portfolios: split each sign independently, with the extra member in P1.
    ranked = universe.sort_values(["date", signal, "paper_code"]).copy()
    ranked["bucket"] = "outside"
    negative = ranked[ranked[eligibility or signal] < 0].groupby("date")
    position = negative.cumcount()
    cutoff = (negative[signal].transform("size") + 1) // 2
    ranked.loc[position.index, "bucket"] = np.where(position < cutoff, "P1", "P2")
    members = ranked[ranked.bucket.ne("outside")]
    g = members.groupby(["date", "bucket"]).excess_return
    returns = g.mean().where(g.count().eq(g.size())).unstack()
    return ranked.set_index(["date", "paper_code"]).bucket, returns


def summarize_members(members, dates):
    d = members[members.index.get_level_values("date").isin(dates)]
    rows = []
    for method in METHODS:
        b = d[method]
        valid = b.ne("outside")
        n = valid[valid].groupby([pd.Grouper(level="date"), b[valid]]).size().unstack()
        rows.append(
            {
                "method": method,
                "months": len(n),
                "commodity_months": len(d),
                "changed_bucket_fraction": b.ne(d.raw).mean(),
                "changed_negative_status_fraction": valid.ne(d.raw.ne("outside")).mean(),
                "original_p1p2_reassigned_fraction": b[d.raw.ne("outside")]
                .ne(d.raw[d.raw.ne("outside")])
                .mean(),
                "p1_members": n.P1.mean(),
                "p2_members": n.P2.mean(),
                "p1_hhi": (1 / n.P1).mean(),
                "p2_hhi": (1 / n.P2).mean(),
            }
        )
    return rows


def paired_se(x):
    # Missing months stay at their calendar positions in the HAC lag products.
    centered = x - x.mean()
    z = (
        centered.reindex(pd.date_range(x.index.min(), x.index.max(), freq="ME"))
        .fillna(0)
        .to_numpy()
    )
    lags = automatic_nw_lags(len(x))
    total = z @ z
    for lag in range(1, lags + 1):
        total += 2 * (1 - lag / (lags + 1)) * (z[lag:] @ z[:-lag])
    return np.sqrt(max(0, total)) / len(x)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data, assets, factors, _ = extended_inputs()
    panel = history_signals(data[data.mapping_status.eq("verified")])
    universe = panel[panel.selected_futcode.notna() & panel.raw.notna()]
    _, full = sort_portfolios(universe, "raw")
    np.testing.assert_allclose(
        full.reindex(assets.index)[["P1", "P2"]], assets[["P1", "P2"]], atol=1e-12
    )
    eligible = universe.dropna(subset=METHODS)
    buckets, series = {}, {"original": full}
    for method in METHODS:
        buckets[method], series[method] = sort_portfolios(eligible, method)
    members = pd.DataFrame(buckets)
    returns = pd.concat(series, axis=1)
    common = assets[TEST_ASSETS].join(factors[FACTORS]).dropna()
    rolling = pd.read_csv(
        EXTENSION_TABLES / "01_instability/rolling_gmm_j_tests.csv", parse_dates=["start", "end"]
    )
    periods = [("paper", 0, common.loc[:PAPER_END]), ("extended", 0, common)]
    for w in rolling.itertuples():
        sample = common.loc[w.start : w.end]
        assert len(sample) == w.window_months
        periods.append(("rolling", w.window_months, sample))
    pricing, diagnostics = [], []
    for kind, window, sample in periods:
        fit = exact_gmm(sample)  # Restore the original fit including its jointly estimated means.
        sdf = 1 - (sample[FACTORS] - fit["factor_mean"]).dot(fit["b"])
        observed = returns.reindex(sample.index).mul(sdf, axis=0) * 10000
        matched = observed.dropna()
        info = {
            "sample": kind,
            "window": window,
            "start": sample.index.min(),
            "end": sample.index.max(),
            "original_n": len(sample),
            "matched_n": len(matched),
        }
        for method in ["original_full", "original", *METHODS]:
            x = observed.original if method == "original_full" else matched[method]
            diff = x.P2 - x.P1
            pricing.append(
                dict(
                    **info,
                    method=method,
                    p1_bp=x.P1.mean(),
                    p2_bp=x.P2.mean(),
                    p2_p1_bp=diff.mean(),
                    hac_se_bp=paired_se(diff),
                )
            )
        contrast = (matched.same_month.P2 - matched.same_month.P1) - (
            matched.all_months.P2 - matched.all_months.P1
        )
        se = paired_se(contrast)
        pricing.append(
            dict(
                **info,
                method="same_minus_all",
                p1_bp=(matched.same_month.P1 - matched.all_months.P1).mean(),
                p2_bp=(matched.same_month.P2 - matched.all_months.P2).mean(),
                p2_p1_bp=contrast.mean(),
                hac_se_bp=se,
                paired_hac_p=2 * norm.sf(abs(contrast.mean() / se)),
            )
        )
        for row in summarize_members(members, matched.index):
            diagnostics.append({**info, **row})
    pricing = pd.DataFrame(pricing)
    archived = pd.read_csv(
        ROOT / "results/extension/08_maturity_phase1/pricing_error_decomposition.csv",
        parse_dates=["start", "end"],
    )
    comparison = pricing.query("method=='original_full'").merge(
        archived.query("asset=='P2-P1'"),
        on=["sample", "window", "start", "end"],
        validate="one_to_one",
    )
    assert len(comparison) == len(periods)
    np.testing.assert_allclose(comparison.p2_p1_bp, comparison.original_near_bp, atol=0.05)
    pricing.to_csv(OUT / "pricing_errors.csv", index=False)
    pd.DataFrame(diagnostics).to_csv(OUT / "sort_diagnostics.csv", index=False)
    coverage = pd.concat(
        [
            universe.groupby("date").size().rename("raw_eligible"),
            eligible.groupby("date").size().rename("history_eligible"),
        ],
        axis=1,
    ).fillna(0)
    coverage["original_sdf_sample"] = coverage.index.isin(common.index)
    coverage["all_sorts_observed"] = coverage.index.isin(returns.dropna().index)
    coverage.to_csv(OUT / "monthly_coverage.csv")


if __name__ == "__main__":
    main()
