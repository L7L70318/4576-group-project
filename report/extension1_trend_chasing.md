# Extension 1: Momentum ranks and subsequent speculative positioning

This analysis tests whether the noncommercial long share rises in commodity winners, whether it rises more than in losers, and whether that winner–loser contrast is more positive among commodities with higher initial speculative participation. The earlier aggregate CMOM regression and the original positioning sort used different predictors and outcomes.

Rank commodities at month-end by their compounded futures returns over the six months ending at formation. Give equal weight to commodities within each group and to valid months in each estimate. Split the available cross section into winners and losers at the midpoint, dropping the middle observation in an odd group. For the double sort, split by initial speculative participation first, then rank momentum within each half. Ties use commodity code. The long share is noncommercial longs divided by twice open interest, so both the long share and the participation measure use the all-long plus all-short denominator. Participation includes both noncommercial longs and shorts.

Fix membership before matching the next month's positioning. Both endpoint observations use the existing reconstructed CFTC release calendar, with a seven-day delay as a sensitivity check. Require a newer report at the next endpoint. Each reported leg uses at least two observed commodities. The overall contrasts use months with both legs observed, and the stratified contrasts use months with all four legs observed. A separate sensitivity uses the previous month's participation for ranking. That timing reduces direct overlap between the sorting variable and the baseline used to calculate the change, though persistent differences and mean reversion can still matter.

| Baseline monthly contrast | Percentage points | Holm-adjusted p-value |
|---|---:|---:|
| Winner long share change | −0.146 | 0.00307 |
| Winner minus loser change | −0.329 | 0.00000343 |
| High-participation spread minus low-participation spread | −0.528 | 0.000155 |

The baseline uses 305 target months. Inference uses two-sided calendar HAC(6) tests and Holm adjustment across the three primary contrasts within each specification. The loser-group change is +0.183 percentage points. The winner–loser spreads are −0.599 and −0.071 percentage points in the high- and low-participation halves, respectively.

With the seven-day buffer, the overall winner and winner–loser changes shrink to −0.027 and −0.099 percentage points, respectively, with Holm-adjusted p-values of 0.580 and 0.225. The difference between the high- and low-participation spreads remains negative with the seven-day buffer (−0.419, adjusted p = 0.000730) and when the participation sort uses the previous month with that buffer (−0.370, adjusted p = 0.0100).

The results provide no evidence that month-ahead winner long-share increases are concentrated in the high-participation group. The negative spread difference is an association. Existing positioning can mean revert, and the long share can fall when open interest grows even if the long position count does not fall. The estimates describe changes in positioning shares given the timing and market coverage of the available reports.

Run `python scripts/14_extension1_trend_chasing.py` from the project directory after running Directionality. Outputs are saved in `results/extension/extension1_trend_chasing`.
