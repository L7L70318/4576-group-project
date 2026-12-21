# Extension 1 revision: Speculative activity and momentum in both directions

**Correction:** Equation (10) in the paper uses noncommercial participation share as its primary measure. Working’s T is the alternative in footnote 14. The earlier description reversed these roles.
The primary specification uses the participation share. Working’s T and the first difference of share provide comparisons. The original Extension 1 directory retains the panel and portfolio results.

|Three regressions, primary metric and calendar|Coefficient|HAC t|Two-sided p|Holm p across three tests|Months|
|---|---:|---:|---:|---:|---:|
|Contemporaneous association|0.5230|1.099|0.2719|0.5439|298|
|Speculation → next-month CMOM|-0.0537|-0.107|0.9144|0.9144|298|
|CMOM → next-month speculation|0.0103|1.407|0.1593|0.4779|298|

## Interpretation

The contemporaneous test measures comovement. The forward test asks whether speculation leads momentum, and the reverse test asks whether momentum leads speculation. All three use the same formation months. Both predictive regressions control for own lags.
Granger tests measure incremental forecast information. Local projections show conditional associations over 0–6 months. Neither identifies a causal impulse response without exogenous variation.
Significance in one direction alone does not establish a difference between directions. CMOM is a long–short return rather than the overall commodity price level. Reverse prediction alone cannot identify commodity-level trend chasing.

## Out-of-sample comparison with the same-order own-AR benchmark

|Direction|Lag order|OOS R²|One-sided Clark–West p|Forecasts|
|---|---:|---:|---:|---:|
|Speculation → next-month CMOM|1|-0.81%|0.8186|238|
|CMOM → next-month speculation|1|-0.24%|0.3498|238|
|Speculation → next-month CMOM|3|-1.72%|0.6361|228|
|CMOM → next-month speculation|3|0.41%|0.0318|228|
|Speculation → next-month CMOM|6|-5.59%|0.5089|213|
|CMOM → next-month speculation|6|-1.77%|0.2722|213|

## Prespecified three-lag joint test with HAC(6)

|Calendar|Metric|Controls|Direction|Joint p|Two-direction Holm p|Sum of cross-lag coefficients|
|---|---|---|---|---:|---:|---:|
|baseline|share_ar_innovation|bivariate|Speculation → next-month CMOM|0.9178|0.9178|-0.2218|
|baseline|share_ar_innovation|bivariate|CMOM → next-month speculation|0.0031|0.0062|-0.0156|
|baseline|share_ar_innovation|AVG_CARRY_logVIX|Speculation → next-month CMOM|0.8742|0.8742|0.3000|
|baseline|share_ar_innovation|AVG_CARRY_logVIX|CMOM → next-month speculation|0.0224|0.0449|-0.0189|
|baseline|working_t_ar_innovation|bivariate|Speculation → next-month CMOM|0.1087|0.1675|-0.4728|
|baseline|working_t_ar_innovation|bivariate|CMOM → next-month speculation|0.0838|0.1675|-0.0399|
|baseline|working_t_ar_innovation|AVG_CARRY_logVIX|Speculation → next-month CMOM|0.1139|0.2278|-0.3892|
|baseline|working_t_ar_innovation|AVG_CARRY_logVIX|CMOM → next-month speculation|0.2674|0.2674|-0.0534|
|baseline|share_first_difference|bivariate|Speculation → next-month CMOM|0.8962|0.8962|-0.4838|
|baseline|share_first_difference|bivariate|CMOM → next-month speculation|0.0018|0.0035|-0.0192|
|baseline|share_first_difference|AVG_CARRY_logVIX|Speculation → next-month CMOM|0.9201|0.9201|0.0649|
|baseline|share_first_difference|AVG_CARRY_logVIX|CMOM → next-month speculation|0.0175|0.0351|-0.0205|
|release_buffer_7d|share_ar_innovation|bivariate|Speculation → next-month CMOM|0.7925|0.7925|0.4188|
|release_buffer_7d|share_ar_innovation|bivariate|CMOM → next-month speculation|0.0098|0.0197|-0.0112|
|release_buffer_7d|share_ar_innovation|AVG_CARRY_logVIX|Speculation → next-month CMOM|0.7243|0.7243|0.7840|
|release_buffer_7d|share_ar_innovation|AVG_CARRY_logVIX|CMOM → next-month speculation|0.0608|0.1216|-0.0145|
|release_buffer_7d|working_t_ar_innovation|bivariate|Speculation → next-month CMOM|0.0349|0.0699|-0.5059|
|release_buffer_7d|working_t_ar_innovation|bivariate|CMOM → next-month speculation|0.2180|0.2180|-0.0428|
|release_buffer_7d|working_t_ar_innovation|AVG_CARRY_logVIX|Speculation → next-month CMOM|0.0334|0.0668|-0.4390|
|release_buffer_7d|working_t_ar_innovation|AVG_CARRY_logVIX|CMOM → next-month speculation|0.1983|0.1983|-0.0623|
|release_buffer_7d|share_first_difference|bivariate|Speculation → next-month CMOM|0.8854|0.8854|0.1634|
|release_buffer_7d|share_first_difference|bivariate|CMOM → next-month speculation|0.0048|0.0097|-0.0160|
|release_buffer_7d|share_first_difference|AVG_CARRY_logVIX|Speculation → next-month CMOM|0.8388|0.8388|0.5450|
|release_buffer_7d|share_first_difference|AVG_CARRY_logVIX|CMOM → next-month speculation|0.0338|0.0676|-0.0175|

The coefficient sum describes direction. The joint test does not test whether this sum is positive. Individual lags appear in the JSON column. Joint significance alone cannot establish that higher momentum increases speculation.

## File index

- `key_three_step_results.csv`: two release calendars, three signals and three regressions.
- `all_three_step_regressions.csv`: full coefficients, primary and risk-controlled specifications, HAC lags 3/6/12, subsamples and crisis-year sensitivity.
- `all_granger_tests.csv`: bidirectional joint tests at lags 1/3/6, risk controls and Holm adjustment across directions.
- `all_local_projections.csv` and `dynamic_associations.png`: associations at horizons 0–6, pointwise intervals and across-horizon Holm adjustments. Interpret the full sequence.
- `all_oos_tests.csv`: bidirectional expanding forecasts on common training and evaluation samples within each case.
- `baseline/` and `release_buffer_7d/`: signals, release dates, recursive AR estimates, regression samples and monthly forecasts.
- `stationarity_diagnostics.csv`: ADF on the longest contiguous block. Missing months remain gaps.
- `source_snapshot/`, `run_manifest.json` and `file_inventory.csv`: code, settings and input hashes.

## Limits of causal interpretation

AVG, CARRY and log VIX control for observable market states. Supply and demand news, risk appetite and endogenous flows can still confound the estimates. Recursive AR innovations are statistical forecast errors.
Historical release dates partly rely on assumptions, cached data lack first-release vintages, aggregate coverage changes over time and generated AR signals have estimation uncertainty. A one-week buffer assesses sensitivity to timing assumptions.
The paper regresses returns on a historical speculation measure. Here the month-end signal uses available information and recursive AR innovations. This extended-sample comparison follows the same regression form without claiming exact Table 10 coefficients or SDF pricing results.
Causal attribution would require a credible exogenous shock, instrument or quasi-experiment, with appropriate exclusion restrictions and pretrend evidence. Neither release delays nor ordinary AR residuals provide that identification here.

See `source_snapshot/extension1_directionality_design.md` for prespecified settings and equations.