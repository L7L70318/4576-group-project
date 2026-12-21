# Extension 1: Commodity speculation and momentum in both directions

**Winners' noncommercial long share rises relative to losers' during formation, peaks around weeks 2–3 and falls substantially by week 8. Published positioning changes do not significantly predict subsequent winner returns, winner-minus-loser returns or next-month CMOM. Reverse prediction has some in-sample and subperiod support, sensitive to the metric and release timing.**

## Research question and published benchmark

Bakshi, Gao and Rossi (2019), §6.2, Table 10 Panel A regresses CMOM and its two legs on contemporaneous speculative innovations. Slopes are 0.996 (p = 0.02) for CMOM, 0.941 (p = 0.01) for winners and 0.055 (p = 0.86) for signed short losers. The authors also ask whether past winners attract speculative participation using commodity-level noncommercial longs and shorts. Panel B tests whether the innovation prices momentum-sorted portfolios. [Original paper](https://doi.org/10.1287/mnsc.2017.2840)

We examine two questions.

1. **Market-level prediction.** Do published positioning changes help forecast next-month CMOM? Does past CMOM help forecast subsequent positioning changes?
2. **Commodity-level adjustment.** Does winners' noncommercial long share rise relative to losers' during formation and into the following month? Is the pattern stronger among commodities with higher initial speculative participation?

CMOM is the next-month return difference between the five winners and five losers ranked on six-month returns. The market signal equally weights each commodity's noncommercial participation share. The primary innovation is its recursive AR(1) forecast error. Working’s T and the first difference of participation are robustness metrics. Commodity long share divides noncommercial longs by twice open interest. Short share uses the same denominator.

## 1. Market-level prediction in both directions

On 298 common formation months, HAC p-values are **0.272, 0.914 and 0.159** for contemporaneous association, speculation predicting next-month CMOM and CMOM predicting next-month speculation. All remain above 5% after adding AVG, CARRY and log VIX. Forward out-of-sample R² is negative at lags 1, 3 and 6 for the primary metric.

The three-lag reverse joint test gives a two-direction Holm p-value of 0.0062, or 0.0449 with risk controls. Adding seven days to the CFTC release buffer with controls raises it to 0.122. Full-period reverse out-of-sample R² is +0.41% and about −0.78% with the buffer. The three cross-lag coefficients have mixed signs. The joint test measures incremental forecast information and does not establish monotonic trend chasing.

Following Table 10 Panel A, regress each return leg on the same months. The baseline contemporaneous winner slope is **+0.894 (p = 0.0095)**, with p = 0.106 under the release buffer. Full-period contemporaneous CMOM has slope +0.614 (p = 0.204), and the one-month lagged innovation slope is −0.081 (p = 0.875). Our comparison uses the local post-2000 sample, recursive innovations and fixed HAC(6). The paper uses 1986–2011 and automatic Newey–West bandwidth. This extension compares the winner leg and excludes Table 10 Panel B cross-sectional pricing.

## 2. Reverse prediction by subperiod

Split at the September 2011 paper endpoint. The table reports out-of-sample R² against an own-AR benchmark with the same lag order. Positive values indicate lower squared forecast error after adding the other variable.

| Forecast direction | Through September 2011 | From October 2011 | Wald p for equal cross-lag coefficients |
|---|---:|---:|---:|
| Speculation → CMOM, 1 lag | −1.68% | −0.42% | 0.994 |
| Speculation → CMOM, 3 lags | +2.52% | −3.45% | 0.188 |
| CMOM → speculation, 1 lag | −1.52% | +0.44% | 0.829 |
| CMOM → speculation, 3 lags | −2.30% | **+1.86%** | 0.716 |

The later reverse three-lag R² of +1.86% uses 158 forecasts (one-sided Clark–West Holm p = 0.034). With seven extra days it is +1.77% (adjusted p = 0.245). The early forward three-lag R² of +2.52% becomes −0.85% with the buffer. **Later reverse forecast gains describe that sample. Evidence for a 2011 coefficient break remains weak.** Rolling coefficients and rolling out-of-sample R² are descriptive.

## 3. Tracking positions for fixed winners and losers

Fix the five highest- and five lowest-momentum commodities. Compare matched long-share changes from the prior month-end to formation and from formation to the next month-end. Baseline and seven-day-buffer comparisons have 296 and 293 complete formation months. Double sorts first split on speculative participation visible one month before formation, then take two winners and two losers in each group.

| Noncommercial long-share change (percentage points) | Baseline | Holm p | Extra 7 days | Holm p |
|---|---:|---:|---:|---:|
| Formation month: winners minus losers | **+0.248** | 0.0033 | **+0.229** | 0.0136 |
| Following month: winners minus losers | −0.353 | <0.001 | −0.087 | 0.536 |
| Following-month gap less formation gap | **−0.601** | <0.001 | **−0.315** | <0.001 |
| Following-month winner-minus-loser gap: high minus low speculation | −0.376 | 0.0122 | −0.375 | 0.0311 |

The most robust pattern is a **decline in the winner-minus-loser gap for the same commodities from formation to the following month**. Baseline winners' own long share rises 0.127 percentage points at formation (unadjusted p = 0.058). In the 2000–September 2011 overlap this rise is 0.010 points (p = 0.911). The finding concerns **relative long-share changes in the extended sample**. The contemporaneous winner-minus-loser gap in total speculative share is negative, so combining longs and shorts obscures directional differences.

The overall negative following-month gap loses significance under delayed release. A universal reversal is unsupported. The following-month gap is lower in the high-participation group, contrary to the hypothesis of stronger trend chasing there. Earlier median splits provide an alternative grouping. The main analysis uses paired M5 extremes.

**Weekly tracking.** With fixed monthly groups, the relative long-share path peaks around weeks 2–3. By week 8 it has fallen 0.924 percentage points from formation, or 0.595 with delayed release. Relative long-contract counts drive the decline, partly offset by open interest. [Weekly positioning tests](extension1_weekly_positioning.md)

**Weekly returns.** Published long-share changes between formation and week 2 do not significantly predict winner or winner-minus-loser returns over the subsequent 1, 2 or 4 weeks. [Weekly return tests](extension1_weekly_price_feedback.md)

## Interpretation

> We extend Bakshi, Gao, and Rossi (2019) by tracking speculative positioning around commodity momentum formation and testing its predictive content. Winners display a relative increase in noncommercial long share in the formation month. The weekly winner–loser positioning differential peaks about two to three weeks after formation and declines by week eight under both release calendars. The relative decline is driven primarily by changes in long contract counts. Published positioning changes do not significantly predict subsequent one-, two-, or four-week winner or momentum-spread returns in our exploratory tests. The monthly analysis likewise finds little robust evidence that speculative innovations predict future CMOM. Lagged CMOM offers some predictive information about subsequent positioning, particularly after 2011 in the baseline specification, but the evidence is sensitive to the measure and release calendar.

Formation-month position changes overlap the six-month momentum signal. They measure contemporaneous association. Long share depends on long contracts and open interest, so a falling share alone does not establish selling. The CFTC release calendar is partly reconstructed and historical first-release vintages are incomplete. The evidence distinguishes **contemporaneous relative positioning** from **next-month predictive ability**. It cannot identify a causal price effect.

## Results and reproduction

| Purpose | Methods and results | Script |
|---|---|---|
| Original forward prediction and positioning portfolio | [Initial design](extension1_design.md) · [Results](../results/extension/extension1_20261102/key_results.csv) | [10_extension1.py](../scripts/10_extension1.py) |
| Bidirectional prediction, Granger tests, local projections and forecasts | [Methods](extension1_directionality_design.md) · [Results](../results/extension/extension1_directionality_20261102/README.md) | [11_extension1_directionality.py](../scripts/11_extension1_directionality.py) |
| Subperiod and rolling tests | [Methods](extension1_time_stability.md) · [Subperiods](../results/extension/extension1_time_stability/oos_by_period.csv) · [Rolling figure](../results/extension/extension1_time_stability/time_stability.png) | [13_extension1_time_stability.py](../scripts/13_extension1_time_stability.py) |
| Median-split trend-chasing comparison | [Methods](extension1_trend_chasing.md) · [Results](../results/extension/extension1_trend_chasing/contrasts.csv) | [14_extension1_trend_chasing.py](../scripts/14_extension1_trend_chasing.py) |
| Extreme groups and leg regressions following the paper | [Methods](extension1_paper_mechanism.md) · [Positioning](../results/extension/extension1_paper_mechanism/positioning_tests.csv) · [Leg tests](../results/extension/extension1_paper_mechanism/factor_leg_tests.csv) | [15_extension1_paper_mechanism.py](../scripts/15_extension1_paper_mechanism.py) |
| Weekly paths and contract-count decomposition | [Methods](extension1_weekly_positioning.md) · [Intervals](../results/extension/extension1_weekly_positioning/weekly_intervals.csv) | [16_extension1_weekly_positioning.py](../scripts/16_extension1_weekly_positioning.py) |
| Weekly positions and subsequent returns | [Methods](extension1_weekly_price_feedback.md) · [Regression results](../results/extension/extension1_weekly_price_feedback/weekly_return_tests.csv) | [17_extension1_weekly_price_feedback.py](../scripts/17_extension1_weekly_price_feedback.py) |

Run these scripts from the project root. Scripts 13–15 use the monthly signals or forecast records from script 11. Script 17 uses weekly membership and positioning outputs from script 16. Script 10 runs the separate initial analysis.
