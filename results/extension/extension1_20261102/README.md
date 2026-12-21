# Extension 1: predictive speculation

Proposal Section 6 tests use a partly reconstructed release calendar. This limits their interpretation as real-time trading evidence.

|Calendar|Eq9 δ|HAC t|Two-sided p|Annual portfolio mean|Monthly three-factor alpha|Alpha p|OOS R² vs mean|One-sided CW p|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|baseline|0.0613|0.111|0.9113|-1.04%|-0.264%|0.4169|-6.21%|0.4912|
|release_buffer_7d|-0.0301|-0.058|0.9534|-1.29%|-0.324%|0.2836|-7.79%|0.4314|

These results do not support H4. The CMOM predictive coefficient and positioning alpha are insignificant, and the augmented model has higher out-of-sample error than the historical mean. The inference depends on the stated signal, coverage and release assumptions.

Primary Eq9 uses 241 months, portfolio alpha uses 240, and common-sample forecasts cover 181 months. Each test uses the available subset of 312 target months. Eq8 also reports the largest sample available without C5.

## Results files

- `baseline/` uses the assumed release calendar and official delay notices. `release_buffer_7d/` adds one week.
- `factor_predictive_regressions.csv` covers equations 8/9, HAC lags 3/6/12, subperiods, crisis-year exclusions and position changes for commodities observed in adjacent months.
- `commodity_panel_regressions.csv` covers equation 10 with commodity fixed effects and month-clustered errors, full and sector samples, leave-one-sector-out and lagged-factor comparisons, with BH-adjusted sector tests.
- `positioning_portfolio_statistics.csv` and `positioning_three_factor_alpha.csv` report gross returns, Sharpe and alpha for an equally weighted sort long the five largest position changes and short the five smallest.
- `expanding_forecasts.csv` and `out_of_sample_tests.csv` provide monthly forecasts, historical-mean and factor benchmarks, out-of-sample R² and one-sided Clark–West tests.
- Parquet files retain signals, recursive AR estimates, members and weights. Calendar and sample audit CSVs document gaps.
- `source_snapshot/` records the code and methodology. `run_manifest.json` records input hashes.

## Interpretation and limitations

1. Equation 10 uses contemporaneous factors for ex-post risk adjustment. A separate regression uses only lagged factors.
2. ΔSPEC uses an AR(1) estimated on information available at the time. Forecasts train on completed return months without full-sample residuals or standardization.
3. Report out-of-sample error and significance together. A significant CW test does not imply positive out-of-sample R². Report all sectors and specifications.
4. Cached CFTC data lack historical release vintages. Ordinary and holiday weeks use explicit release assumptions. October 2013 is excluded. A seven-day buffer tests timing sensitivity but cannot eliminate vintage uncertainty.
5. CFTC noncommercial status includes traders with different motives. Contract definitions, classification changes, listings and delistings, aggregate coverage and missing C5 affect inference.
6. Use WRDS second-nearby returns and the fixed strict C5/M5 rules. Report counts separately for portfolio statistics and matched alpha regressions. Returns exclude trading costs. Drawdowns span observed months only, with missing months left unfilled.
7. HAC uses a fixed six-month primary lag with 3/12-month checks. This differs from automatic Newey–West (1994) bandwidth. No additional bootstrap adjusts for estimation of the generated AR signal.

See `source_snapshot/extension1_design.md` for definitions and prespecified choices.