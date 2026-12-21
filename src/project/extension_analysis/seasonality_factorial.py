"""Separate commodity-level eligibility and ranking in centered slope sorts."""

import numpy as np
import pandas as pd
from scipy.stats import norm

from project.asset_pricing import FACTORS, PAPER_END, TEST_ASSETS
from project.extension_analysis.decomposition import exact_gmm
from project.extension_analysis.portfolio_audit import extended_inputs
from project.extension_analysis.seasonality_phase1 import (
    METHODS,
    history_signals,
    paired_se,
    sort_portfolios,
)
from project.paths import EXTENSION_TABLES, ROOT

OUT = ROOT / "results/extension/10_seasonality_factorial"
ADJUSTMENTS = METHODS[1:]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data, assets, factors, _ = extended_inputs()
    signals = history_signals(data[data.mapping_status.eq("verified")])
    eligible = signals[signals.selected_futcode.notna()].dropna(subset=METHODS)
    series, sizes = {}, {}
    for method in ADJUSTMENTS:
        labels = {}
        for cell, gate, ranking in [
            ("A", "raw", "raw"),
            ("B", "raw", method),
            ("C", method, "raw"),
            ("D", method, method),
        ]:
            bucket, returns = sort_portfolios(eligible, ranking, gate)
            labels[cell] = bucket.sort_index()
            members = bucket[bucket.ne("outside")]
            sizes[method, cell] = members.groupby(["date", members]).size().unstack()
            series[method, cell] = returns.assign(spread=returns.P2 - returns.P1)
        for left, right in [("A", "B"), ("C", "D")]:
            pd.testing.assert_series_equal(labels[left].eq("outside"), labels[right].eq("outside"))
            pd.testing.assert_frame_equal(sizes[method, left], sizes[method, right])
    all_returns = pd.concat(series, axis=1)
    original = assets[TEST_ASSETS].join(factors[FACTORS]).dropna()
    windows = pd.read_csv(
        EXTENSION_TABLES / "01_instability/rolling_gmm_j_tests.csv", parse_dates=["start", "end"]
    )
    samples = [("paper", 0, original.loc[:PAPER_END]), ("extended", 0, original)]
    samples.extend(
        ("rolling", r.window_months, original.loc[r.start : r.end]) for r in windows.itertuples()
    )
    rows, concentration = [], []
    for sample, months, frame in samples:
        fit = exact_gmm(frame)
        sdf = 1 - (frame[FACTORS] - fit["factor_mean"]).dot(fit["b"])
        dates = all_returns.reindex(frame.index).dropna().index
        matched = all_returns.loc[dates].mul(10000 * sdf.loc[dates], axis=0)
        info = {
            "sample": sample,
            "window": months,
            "start": frame.index.min(),
            "end": frame.index.max(),
            "original_n": len(frame),
            "matched_n": len(dates),
        }
        by_method = {}
        for method in ADJUSTMENTS:
            a, b, c, d = (matched[method, cell] for cell in "ABCD")
            by_method[method] = {
                "A": a,
                "B": b,
                "C": c,
                "D": d,
                "rank_raw_gate": b - a,
                "gate_raw_rank": c - a,
                "rank_adjusted_gate": d - c,
                "gate_adjusted_rank": d - b,
                "interaction": d - b - c + a,
                "total": d - a,
            }
            for cell in "ABCD":
                counts = sizes[method, cell].loc[dates]
                concentration.append(
                    dict(
                        **info,
                        method=method,
                        cell=cell,
                        p1_count=counts.P1.mean(),
                        p2_count=counts.P2.mean(),
                        p1_hhi=(1 / counts.P1).mean(),
                        p2_hhi=(1 / counts.P2).mean(),
                    )
                )
        by_method["same_minus_all"] = {
            k: v - by_method["all_months"][k] for k, v in by_method["same_month"].items()
        }
        for method, effects in by_method.items():
            for effect, values in effects.items():
                for asset, x in values.items():
                    se = paired_se(x)
                    mean = x.mean()
                    rows.append(
                        dict(
                            **info,
                            method=method,
                            effect=effect,
                            asset=asset,
                            mean_bp=mean,
                            hac_se_bp=se,
                            ci_low_bp=mean - 1.96 * se,
                            ci_high_bp=mean + 1.96 * se,
                            hac_p=2 * norm.sf(abs(mean / se)) if se else np.nan,
                        )
                    )
    pd.DataFrame(rows).to_csv(OUT / "factorial_pricing.csv", index=False)
    pd.DataFrame(concentration).to_csv(OUT / "holdings.csv", index=False)


if __name__ == "__main__":
    main()
