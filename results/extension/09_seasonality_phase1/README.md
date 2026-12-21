# Phase 1 · Seasonality-adjusted commodity carry

## Findings

Subtracting each commodity's own trailing median accounts for most of the decline in the P2−P1 signed pricing error in the previously identified rejection episode. Conditioning the median on formation month reduces the error further in that episode. Its incremental benefit is imprecise over the full history.

| Sample | Matched raw | All-month median | Same-month median | Same minus all |
|---|---:|---:|---:|---:|
| 120-month windows ending Sep 2003–Feb 2014 | 159.91 | 58.31 | 37.37 | −20.94 |
| 180-month windows ending Sep 2003–Feb 2014 | 146.32 | 46.93 | 28.17 | −18.76 |
| Paper period, 352 matched months | 89.38 | 44.53 | 47.26 | +2.73 |
| Extended period, 522 matched months | 65.88 | 46.81 | 30.95 | −15.87 |

Values are basis points per month. The episode rows equally weight 11 overlapping original windows of each length. All original months in these windows survive matching. Restricting the commodity universe for the raw sort alone lowers the original episode spreads from 171.50 and 155.49 bp to 159.91 and 146.32 bp. Relative to all-month centering, same-month centering lowers the absolute spread in 10/11 ten-year and 11/11 fifteen-year windows. In the ten-year windows, P1 goes from −31.79 to −2.54 bp while P2 goes from +26.52 to +34.83 bp. The incremental narrowing is concentrated in P1.

The extended matched sample retains 522 of 597 original months. On the original universe the spread is 38.08 bp using all 597 months and 75.64 bp using the 522 dates alone. The paired same-minus-all differences have conditional HAC p-values of 0.909 in the paper period and 0.402 in the extended period. The data-selected, overlapping episode windows provide descriptive evidence only.

## Membership

Across 12,179 eligible commodity-months in the extended matched sample, all-month centering changes negative-signal eligibility for 26.2% and same-month centering for 31.1%. Among original P1/P2 positions on the matched universe, 29.3% and 36.9% respectively change bucket or exit. Average P1/P2 constituent counts are 3.86/3.34 for raw, 6.52/6.01 for all-month and 6.59/6.09 for same-month. Mean monthly P1/P2 HHI is 0.332/0.410, 0.175/0.196 and 0.174/0.200 respectively. Both adjustments diversify the portfolios. Their similar average HHIs leave room for composition to matter and do not identify a causal mechanism.

## Construction

The signal is the project's unannualized log ratio of second to front settlement at formation. Histories use verified slope observations in the project's commodity-specific sample dates, on a complete monthly calendar. The trailing 120 calendar months exclude the current observation. At least five previous observations from the same calendar month are required for membership in all three matched sorts. All-month and same-month medians use that same ten-year span. For each signal the negative group is split into two equal-weight halves, with ties resolved by commodity code and the extra member assigned to P1. Negative adjusted values indicate below-baseline slopes.

The original two-step, 12-asset three-factor SDF is restored on each original sample before evaluating any new portfolio. No SDF is fitted to adjusted assets. A missing selected return invalidates that leg-month. Monthly matched observations require all compared legs. HAC standard errors use calendar-lag Bartlett products conditional on the original fitted SDF. Original full-sample and rolling P2−P1 errors are checked against the previous phase. The analysis measures signed pricing errors and does not assess joint rejection or identify scarcity shocks.

[Pricing errors and paired HAC comparisons](pricing_errors.csv) · [Membership and HHI](sort_diagnostics.csv) · [Monthly coverage](monthly_coverage.csv)
