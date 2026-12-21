# HHI-informed shrinkage GMM

## Question

Can formation-date portfolio concentration stabilize the estimated long-run
covariance matrix of the GMM pricing moments? HHI is used only as a variance
signal. The SDF and its moment restrictions are unchanged.

## Design

The comparison uses the original 12 test assets and AVG, CARRY, and CMOM. The
ordinary Newey--West long-run covariance is compared with diagonal shrinkage,
a three-component PCA correlation target, and a combined HHI--PCA target. For
the latter, squared first-step pricing moments satisfy a pooled log-variance
model with asset fixed effects and log HHI. Its predicted pricing-moment
variances scale the PCA target before convex shrinkage.

The chronological exercise estimates every parameter on the first 417 common
months (1974-08 through 2010-11) and evaluates the fixed SDF on the remaining
180 months (2010-12 through 2025-12). A 199-draw circular 12-month block
bootstrap resamples and re-estimates the training and holdout stages.

## Findings

- HHI contains variance information. The full-sample elasticity of squared
  pricing moments to HHI is 0.92; median rolling estimates are 0.66 and 0.63 in
  120- and 180-month windows.
- Regularization materially improves numerical conditioning. With 50%
  shrinkage, the median 120-month covariance condition number falls from about
  304,877 under ordinary HAC to 16,263 under HHI--PCA and 4,690 under diagonal
  shrinkage.
- In the fixed chronological holdout, HAC pricing-error RMSE is 41.70 bp. At
  75% shrinkage it is 40.62 bp for PCA and 40.61 bp for HHI--PCA.
- The incremental HHI gain over ordinary PCA is not reliable. Its bootstrap
  median is 0.16 bp, its 95% percentile interval is [-7.60, 8.87] bp, and only
  54.3% of draws favor HHI--PCA.
- Generic regularization therefore appears useful, but the present HHI target
  does not outperform a purely statistical PCA target in a statistically
  meaningful way.
- In the 499-draw simultaneous null bootstrap, HHI--PCA does not reject the
  global 120-month maximum (p=0.192), but rejects by rejection count (p=0.012)
  and longest run (p=0.028); summed excess is not significant (p=0.068). The
  180-month sequence rejects by maximum (p=0.018) and rejection count
  (p=0.042), while longest run does not reject (p=0.078) and summed excess is
  exactly at the 5% boundary (p=0.050).
- The pre-identified 2003--2014 region still rejects under HHI--PCA: regional
  sum p-values are 0.010 and 0.014 and regional rejection-count p-values are
  0.008 and 0.010 for the 120- and 180-month sequences. HHI weighting therefore weakens
  the global evidence but does not eliminate the concentrated episode.
- Power calibration does not suggest that HHI--PCA works merely by suppressing
  P1/P2 signals. Against injected opposite-sign errors of 50/100 bp per leg,
  HHI--PCA power is 12.6%/66.7% at 120 months, slightly above PCA's
  12.2%/66.3%. At 180 months it is 20.8%/87.0%, below PCA's 26.9%/93.0% but
  still high for the 100 bp alternative. Diagonal shrinkage loses the most
  power, particularly at 180 months.

## Inference caveat

Regularized criterion values are not reported as ordinary chi-square J-tests.
A fixed nonzero shrinkage intensity changes the weight matrix and hence the
standard reference distribution. The tables label these values `j_criterion`,
not J-test statistics or p-values. Formal rolling conclusions use the
null-imposing block bootstrap, which re-estimates the complete HHI variance
model, PCA target, shrinkage covariance, and GMM parameters in every draw.

## Output map

- `full_sample_comparison.csv`: shrinkage-intensity sensitivity.
- `chronological_holdout.csv`: fixed-parameter out-of-sample pricing errors.
- `holdout_block_bootstrap_summary.csv`: paired RMSE improvement intervals.
- `holdout_block_bootstrap_draws.csv`: all paired bootstrap draws.
- `rolling_comparison.csv`: window-level estimates and conditioning diagnostics.
- `rolling_summary.csv`: 120- and 180-month summaries.
- `local_null_bootstrap.csv`: window-specific regularized-GMM critical values.
- `simultaneous_bootstrap_tests.csv`: global rolling-sequence tests.
- `simultaneous_bootstrap_draws.csv`: global null distributions.
- `simultaneous_estimator_comparison.csv`: compact four-estimator p-value table.
- `power_calibration.csv`: power against injected opposite-sign P1/P2 errors.
- `power_calibration_draws.csv`: null and alternative criteria by draw.
