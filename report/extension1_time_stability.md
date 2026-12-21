# Extension 1: Does speculation–momentum predictability vary over time?

The original study's sample endpoint fixes the split: target months through September 2011 versus October 2011 onward. The same split applies to coefficient estimates and forecast evaluation. In both directions, the models include one or three own lags and the corresponding cross-variable lags. The split regression interacts the intercept and every regressor with the post-period indicator. The change test is a calendar HAC(6) Wald test of the cross-lag interactions jointly. In the three-lag case, the reported coefficient sum and its pointwise 95% interval summarize magnitudes; the Wald test uses the entire three-coefficient vector. Holm adjustment covers both directions and both lag orders within each release-calendar, signal, and control specification.

The sensitivity checks use lagged AVG, CARRY and log VIX controls, a seven-day CFTC release buffer, and alternative positioning measures. The first-difference specification and the recursive AR innovation use the same underlying noncommercial share. The CFTC release calendar remains partly reconstructed.

The figure shows descriptive one-lag estimates on 120 target-calendar-month windows with at least 100 complete observations, using overlapping windows and pointwise HAC intervals. The forecast evaluation reuses the saved expanding-window predictions, checking that the latest training target is available at each forecast origin. Lag orders one and three are compared against their matching own-AR benchmarks. Positive out-of-sample R² means lower squared error. The plot also shows cumulative raw loss gains and trailing 60-calendar-month R² with at least 48 observations. Period-specific Clark–West tests use one-sided approximate HAC inference and Holm adjustment over eight comparisons within each signal and release calendar. These tests measure incremental predictability within each period.

## Results

| Main signal, baseline calendar | Through September 2011 OOS R² | From October 2011 OOS R² | HAC p-value for cross-lag coefficient change |
|---|---:|---:|---:|
| Speculation to CMOM, AR(1) | −1.68% | −0.42% | 0.994 |
| Speculation to CMOM, AR(3) | +2.52% | −3.45% | 0.188 |
| CMOM to speculation, AR(1) | −1.52% | +0.44% | 0.829 |
| CMOM to speculation, AR(3) | −2.30% | +1.86% | 0.716 |

The post-2011 AR(3) reverse forecast improves on the own-AR benchmark over 158 months (Holm-adjusted Clark–West p = 0.034). With the seven-day buffer, the gain remains +1.77%, with adjusted p = 0.245. The first difference of noncommercial share gives gains of +2.33% and +2.52% under the two calendars, while Working's T yields −4.23% and −3.35%. The pre-2011 forward AR(3) gain falls from +2.52% to −0.85% with the buffer.

The three reverse cross-lag coefficients are jointly significant after the split in the baseline regression (p = 0.001), with a direct period-to-period equality test of p = 0.716. The forecast evidence suggests that CMOM's incremental predictive value for noncommercial positioning was concentrated after 2011 in this sample. The coefficient tests leave a structural break at the chosen date unconfirmed.

Run `python scripts/13_extension1_time_stability.py` from the project directory after generating the Directionality outputs. The default output directory is `results/extension/extension1_time_stability`.
