# Extension 5: Out-of-sample pricing tests of commodity liquidity factors

Add each candidate separately to AVG, CARRY and CMOM. Each month both strategies use information available at formation, equally weight five commodities long and five short, and hold for one month. Missing returns on any selected commodity leave the monthly factor return missing.

- **LIQ_PROVISION (position-pressure reversal).** Divide the change in net noncommercial long contracts between adjacent weekly reports by prior open interest. Require both reports to be public, exclude same-day releases and limit latest-report age to 14 days. Buy the lowest net buying pressure and sell the highest to test incremental pricing from supplying liquidity. Repeat with seven extra days of delay.
- **IMPACT (price movement per unit of turnover).** For each contract selected at month-end, divide daily absolute log return by turnover over the preceding 60 calendar days. Turnover divides daily volume by open interest on the prior valid quote date. Take the median over at least 20 valid daily quotes, strictly before the entry quote date. Buy high IMPACT and sell low IMPACT. A higher value means a larger price move per unit of turnover.

Use strict-sign C5 and end training in September 2011. Compare each augmented model with three factors on identical months. Candidates may have different coverage, while the two CFTC calendars share dates. Also report a common sample where both candidates exist. Evaluate all 12 assets first, then train on nine sorted portfolios and evaluate the three sector portfolios later. Paired 12-calendar-month block bootstrap intervals condition on the training fit.

| Matched sample | Training / evaluation months | 12-asset RMSE: three → four factors | Held-out sector RMSE: three → four factors |
|---|---:|---:|---:|
| Position pressure, baseline calendar | 20 / 40 | 6.84 → 6.34 | 5.43 → 5.60 |
| Position pressure, extra 7 days | 20 / 40 | 6.84 → 6.69 | 5.43 → 5.24 |
| IMPACT | 92 / 155 | 3.77 → 8.12 | 3.10 → 10.84 |

RMSE is in annualized percentage points. All position-pressure difference intervals include zero. The short report-age limit and calendar intersection reduce coverage. With 155 evaluation months, IMPACT difference intervals are [0.15, 11.74] and [2.29, 14.61]. On the 40-month common sample IMPACT slightly improves the point estimates, with intervals including zero. Sample selection matters. Neither evaluation-period three-factor time-series alpha is significant. Both samples are archived, and incremental pricing conclusions use the matching sample and evaluation interval for each candidate.

Run `python scripts/21_extension5_liquidity.py` from the project root. See [pricing errors](../results/extension/extension5_liquidity/pricing_summary.csv) and [factor returns and alpha](../results/extension/extension5_liquidity/factor_profiles.csv).
