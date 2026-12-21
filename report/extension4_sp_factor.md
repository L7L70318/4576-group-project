# Extension 4: CFTC spreading pressure (SP)

Following Gong, Gozluklu and Kim, [Spreading Pressure and the Commodity Futures Risk Premium](https://warwick.ac.uk/fac/soc/wbs/subjects/finance/phd/candidates/yujinggong_jmp.pdf), weekly SP divides Legacy CFTC noncommercial spreading positions by total open interest. Monthly SP equally weights published weekly observations in the 52 calendar weeks before formation. Require at least 45 reports and latest-report age of at most 35 days. The cutoff is the earlier of the last weekday of the month and the contract entry quote date. Exclude same-day releases. Repeat with a seven-day buffer using the project's reconstructed historical release calendar.

Each month hold the five lowest-SP commodities long and the five highest short, equally weighted for the next month. Rank using only published positions and contracts selected at formation. Missing returns for any selected leg member invalidate the month. CFTC spreading positions provide the ranking signal for commodity futures returns.

Use strict-sign C5, identity-weighted pricing moments and the September 2011 split. Three factors alone, plus SP and plus POSITION share 90 training and 150 evaluation months. Freeze training factor centers and SDF loadings. The second design trains on nine sorted portfolios and evaluates the held-out agriculture, livestock and metals portfolios later.

| Out-of-sample pricing RMSE (annualized percentage points) | Three factors | Plus SP | Plus POSITION |
|---|---:|---:|---:|
| 12 assets, baseline | 3.79 | 4.61 | 5.32 |
| 12 assets, extra 7 days | 3.79 | 4.57 | 4.28 |
| 3 held-out sectors, baseline | 2.99 | 6.19 | 5.37 |
| 3 held-out sectors, extra 7 days | 2.99 | 6.74 | 3.71 |

Four-factor minus three-factor RMSE for SP is +0.82 and +0.77 percentage points across all assets and +3.20 and +3.75 across held-out sectors. All paired 12-calendar-month block bootstrap 95% intervals conditional on the training fit include zero.

Evaluation-period SP earns an arithmetic annualized mean of 4.90% (5.09% with delay) and annualized Sharpe of 0.24 (0.25). Annualized three-factor alpha is 5.46 percentage points (HAC p = 0.306), or 5.65 with delay (p = 0.294). The positive mean did not translate into improved out-of-sample pricing. Returns are gross of trading costs.

Run `python scripts/20_extension4_sp_factor.py` from the project root. The POSITION comparator uses Extension 1 outputs. See [pricing results](../results/extension/extension4_sp_factor/pricing_summary.csv) and [factor returns and alpha](../results/extension/extension4_sp_factor/factor_profiles.csv). The local signal-date audit is generated at `results/extension/extension4_sp_factor/signal_audit.parquet`.
