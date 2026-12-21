"""Extension 1: test time stability in the saved Directionality study."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from project.paths import ROOT
from project.extension1 import calendar_hac_fit
from project.extension1_directionality import granger_design

from project.paths import study_settings

SETTINGS = study_settings("extension1_time_stability")
CUTOFF = pd.Timestamp("2011-09-30")
MAIN = "share_ar_innovation"
DIRECTIONS = [("forward", "m", "s"), ("reverse", "s", "m")]
HAC = SETTINGS["hac"]


def breaks(data, order, controlled):
    design, regressors = granger_design(data, order, controlled)
    design = design.copy()
    post = design.index > CUTOFF
    design["post"] = post.astype(float)
    interactions = [f"post_{name}" for name in regressors]
    design[interactions] = design[regressors].mul(design.post, axis=0)
    columns = [*regressors, "post", *interactions]
    rows = []
    for direction, outcome, cause in DIRECTIONS:
        fit, covariance = calendar_hac_fit(design, outcome, columns, HAC, return_cov=True)
        indices = [fit.term.tolist().index(f"{cause}_lag{i}") for i in range(1, order + 1)]
        changes = [fit.term.tolist().index(f"post_{cause}_lag{i}") for i in range(1, order + 1)]
        estimates = fit.estimate.to_numpy()
        identity = np.eye(len(fit))
        for period, contrast, nobs in [
            ("through_2011_09", identity[indices], (~post).sum()),
            ("from_2011_10", identity[indices] + identity[changes], post.sum()),
            ("change", identity[changes], len(design)),
        ]:
            beta = contrast @ estimates
            cov = contrast @ covariance @ contrast.T
            if np.linalg.matrix_rank(cov) != order:
                raise ValueError("Singular covariance for break-test contrast")
            wald = beta @ np.linalg.solve(cov, beta)
            sum_se = np.sqrt(cov.sum())
            rows.append(dict(direction=direction, order=order, controlled=controlled,
                             period=period, nobs=nobs, coefficient_sum=beta.sum(),
                             ci_low=beta.sum()-1.96*sum_se, ci_high=beta.sum()+1.96*sum_se,
                             wald=wald, df=order, p=stats.chi2.sf(wald, order)))
    return rows


def rolling_coefficients(data):
    design, columns = granger_design(data, 1)
    rows = []
    for end in pd.date_range(design.index.min() + pd.offsets.MonthEnd(119),
                             design.index.max(), freq="ME"):
        start = end - pd.offsets.MonthEnd(119)
        sample = design.loc[start:end]
        if len(sample) < 100:
            continue
        for direction, outcome, cause in DIRECTIONS:
            fit = calendar_hac_fit(sample, outcome, columns, HAC).set_index("term")
            term = fit.loc[f"{cause}_lag1"]
            rows.append(dict(direction=direction, window_start=start, window_end=end,
                             nobs=len(sample), beta=term.estimate,
                             low=term.estimate-1.96*term.se, high=term.estimate+1.96*term.se))
    return pd.DataFrame(rows)


def assess_forecasts(predictions):
    if not (predictions.train_last_target <= predictions.formation_date).all():
        raise ValueError("Saved forecasts use unavailable training outcomes")
    if not (predictions.target_date == predictions.formation_date + pd.offsets.MonthEnd(1)).all():
        raise ValueError("Saved forecasts must target the next calendar month")
    rows, paths = [], []
    for (direction, order), group in predictions.groupby(["direction", "lag_order"]):
        group = group.set_index("target_date").sort_index()
        group["benchmark_loss"] = (group.actual - group.own_ar)**2
        group["augmented_loss"] = (group.actual - group.augmented)**2
        group["loss_gain"] = group.benchmark_loss - group.augmented_loss
        group["cw_loss_gain"] = group.loss_gain + (group.own_ar - group.augmented)**2
        post = group.index > CUTOFF
        for period, sample in [("all", group), ("through_2011_09", group.loc[~post]),
                               ("from_2011_10", group.loc[post])]:
            cw = calendar_hac_fit(sample, "cw_loss_gain", [], HAC).iloc[0]
            rows.append(dict(direction=direction, order=order, period=period, nobs=len(sample),
                             start=sample.index.min(), end=sample.index.max(),
                             r2_oos_pct=100*sample.loss_gain.sum()/sample.benchmark_loss.sum(),
                             cw_p=stats.norm.sf(cw.t)))
        group["cumulative_loss_gain"] = group.loss_gain.cumsum()
        calendar = group[["loss_gain", "benchmark_loss"]].asfreq("ME")
        totals = calendar.rolling(60, min_periods=48).sum()
        group["trailing_60m_r2_pct"] = 100*(totals.loss_gain/totals.benchmark_loss).reindex(group.index)
        paths.append(group.reset_index())
    return rows, pd.concat(paths, ignore_index=True)


def plot_results(rolling, paths, output):
    fig, axes = plt.subplots(3, 2, figsize=(12, 8), layout="constrained")
    for col, (direction, _, _) in enumerate(DIRECTIONS):
        slope = rolling.loc[rolling.direction.eq(direction)]
        ax = axes[0, col]
        ax.plot(slope.window_end, slope.beta, color="#124b74")
        ax.fill_between(slope.window_end, slope.low, slope.high, color="#124b74", alpha=.18)
        ax.set_title("Speculation to CMOM" if col == 0 else "CMOM to speculation")
        for order, color in [(1, "#124b74"), (3, "#ac5125")]:
            part = paths.loc[paths.direction.eq(direction) & paths.lag_order.eq(order)]
            # Express cumulative gains in average benchmark-loss units.
            axes[1, col].plot(part.target_date,
                              part.cumulative_loss_gain / part.benchmark_loss.mean(),
                              label=f"AR({order})", color=color)
            axes[2, col].plot(part.target_date, part.trailing_60m_r2_pct, color=color)
        axes[1, col].legend(frameon=False)
        for ax in axes[:, col]:
            ax.axhline(0, color=".45", linewidth=.8)
            ax.axvline(CUTOFF, color=".45", linestyle="--", linewidth=.8)
            ax.grid(axis="y", alpha=.18)
    axes[0, 0].set_ylabel("120-month slope\npointwise 95% HAC CI")
    axes[1, 0].set_ylabel("Cumulative loss gain\nbenchmark-loss units")
    axes[2, 0].set_ylabel("Trailing 60-month\nOOS R² (%)")
    fig.savefig(output, dpi=180)
    plt.close(fig)


def run(source, output):
    coefficients, forecast_summary, forecast_paths = [], [], []
    for case in ("baseline", "release_buffer_7d"):
        signals = pd.read_parquet(source / case / "monthly_signals.parquet").sort_index()
        for metric in (MAIN, "working_t_ar_innovation", "share_first_difference"):
            data = signals.assign(s=signals[metric])
            for order in (1, 3):
                for controlled in (False, True):
                    coefficients.extend(dict(row, case=case, metric=metric)
                                        for row in breaks(data, order, controlled))
            predictions = pd.read_parquet(
                source / case / metric / "bidirectional_oos_predictions.parquet")
            rows, paths = assess_forecasts(predictions.loc[predictions.lag_order.isin([1, 3])])
            forecast_summary.extend(dict(row, case=case, metric=metric) for row in rows)
            forecast_paths.append(paths.assign(case=case, metric=metric))
            if case == "baseline" and metric == MAIN:
                rolling = rolling_coefficients(data)
                main_paths = paths

    coefficients = pd.DataFrame(coefficients)
    change = coefficients.period.eq("change")
    for _, family in coefficients.loc[change].groupby(["case", "metric", "controlled"]):
        coefficients.loc[family.index, "p_holm_break_four"] = multipletests(
            family.p, method="holm")[1]
    forecasts = pd.DataFrame(forecast_summary)
    split = forecasts.period.ne("all")
    for _, family in forecasts.loc[split].groupby(["case", "metric"]):
        forecasts.loc[family.index, "cw_p_holm_eight"] = multipletests(
            family.cw_p, method="holm")[1]

    output.mkdir(parents=True, exist_ok=True)
    coefficients.to_csv(output / "coefficient_stability.csv", index=False)
    rolling.to_csv(output / "rolling_coefficients.csv", index=False)
    forecasts.to_csv(output / "oos_by_period.csv", index=False)
    pd.concat(forecast_paths, ignore_index=True).to_csv(output / "oos_forecast_paths.csv", index=False)
    plot_results(rolling, main_paths, output / "time_stability.png")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path,
                        default=ROOT / "results/extension/extension1_directionality_20261102")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "results/extension/extension1_time_stability")
    args = parser.parse_args(argv)
    run(args.source_dir, args.output_dir)


if __name__ == "__main__":
    main()
