# Extension 1: Do weekly speculative positions predict subsequent winner returns?

Fix five winners and five losers at each month-end using six-month momentum. The signal is the percentage-point change in noncommercial long share between month-end and week 2. The earlier weekly pattern motivated this exploratory cutoff. Require the week-2 report to be available before the price window under the reconstructed CFTC release calendar. Repeat with a seven-day buffer.

Calculate subsequent 1-, 2- and 4-week returns from local daily WRDS settlements. Entry uses the first settlement on or after the week-2 cutoff. Exit uses the first settlement on or after the specified horizon, with a four-calendar-day matching tolerance. Hold the contract selected at month-end and exclude windows reaching its notice or expiry cutoff. Each horizon requires all ten observations and equal weights within each leg. Control for the same-contract return from formation settlement to signal entry settlement. Regress each leg's return on its mean position change, and the return spread on the difference in position changes.

| Winner-leg slope controlling for recent returns | Baseline | Extra 7 days |
|---|---:|---:|
| Next week | +0.026 (p = 0.885) | +0.170 (p = 0.277) |
| Next 2 weeks | −0.085 (p = 0.728) | +0.204 (p = 0.365) |
| Next 4 weeks | +0.110 (p = 0.742) | +0.311 (p = 0.282) |

Slopes measure subsequent return in percentage points per one-point increase in long share. Two-sided HAC(6) tests across formation months give p-values above 5% for the reported winner and winner-minus-loser results. Outputs include Holm adjustment across three returns and three horizons within each calendar and control specification.

The test measures return continuation after publication. Identifying contemporaneous price responses before settlement or the effect of common news requires another design. Valid months vary by horizon because returns require complete daily quotes and sufficient time before delivery.

Run `python scripts/17_extension1_weekly_price_feedback.py` from the project root after script 16 has produced weekly memberships and positions. See the [regression results](../results/extension/extension1_weekly_price_feedback/weekly_return_tests.csv). The local contract-date audit is generated at `results/extension/extension1_weekly_price_feedback/quote_timing_audit.parquet`.
