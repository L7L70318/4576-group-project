# Extension 3: Incremental pricing value of the CFTC positioning factor

POSITION uses the saved Extension 1 returns. Rank commodities by month-end changes in available CFTC net noncommercial share, defined as noncommercial longs less shorts divided by open interest. Equally weight the five largest increases long and the five smallest short and measure next-month futures excess returns. Compare the baseline availability calendar and an extra seven-day delay.

Compare the AVG/CARRY/CMOM linear SDF with a fourth POSITION factor, using strict-sign C5 and 12 test assets. Models and calendars share complete months. Training covers January 2000–September 2011 (90 months), evaluation October 2011–October 2025 (150 months). First fit all assets and evaluate later. Then fit P1–P4 and Q1–Q5 and evaluate only held-out agriculture, livestock and metals portfolios in later months. Factors and held-out portfolios may share underlying commodities.

Estimate the SDF by minimizing the sum of squared training mean discounted excess returns with identity weights. Freeze factor centers and loadings and apply them to realized evaluation-period factor returns. Annualize each asset's mean discounted excess return linearly and compute cross-asset RMSE in annualized percentage points.

| Evaluation assets | Three factors | Four factors, baseline | Four factors, extra seven days |
|---|---:|---:|---:|
| 12 test assets | 3.79 | 5.32 | 4.28 |
| 3 held-out sectors | 2.99 | 5.37 | 3.71 |

For 12 assets, four-factor minus three-factor RMSE is +1.52 and +0.48, with 95% moving-block intervals [−0.89, 5.62] and [−1.24, 2.10]. For held-out sectors, differences are +2.38 and +0.72, with intervals [−1.80, 11.25] and [−2.11, 6.29]. Paired 12-calendar-month blocks condition on the training estimates and exclude uncertainty in those parameters.

POSITION lowers training pricing error but raises every evaluation RMSE point estimate, with intervals spanning zero. Evaluation-period three-factor annualized time-series alpha is −1.64 percentage points (HAC p = 0.724), or −1.20 with delay (p = 0.789). This factor and historical split offer little support for adding POSITION to the benchmark.

Run `python scripts/19_extension3_positioning_factor.py` from the project root using the commodity panel and Extension 1 outputs. See [pricing errors](../results/extension/extension3_positioning_factor/pricing_summary.csv), [asset-level errors](../results/extension/extension3_positioning_factor/pricing_errors.csv) and [factor alpha](../results/extension/extension3_positioning_factor/factor_spanning.csv).
