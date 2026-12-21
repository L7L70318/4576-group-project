# Extension results: robust commodity SDF testing

The extension asks whether the paper's three-factor commodity SDF is stable
through time and whether apparent rolling failures reflect broad economic
mispricing or fragile test assets and finite-sample inference.

## Research sequence

1. **Identify instability.** Re-estimate the original SDF in 120- and
   180-month rolling windows and test for unknown breaks in pricing moments.
2. **Locate the source.** Decompose the 2003–2014 rejection episode and audit
   the original backwardation portfolios P1/P2.
3. **Diagnose the mechanism.** Relate portfolio HHI to pricing-moment
   volatility and calibrate the two-step GMM J-test under an imposed null.
4. **Use a robust testing framework.** Retain the original estimator for
   comparability, replace asymptotic pointwise inference with local and
   simultaneous block bootstraps, and use full-slope quartiles S1–S4 as a
   diversified robustness design.
5. **Check VIX states.** Re-estimate the unchanged three-factor SDF separately
   in high- and low-VIX months; VIX is a state robustness check, not a new SDF
   factor.

## Main findings

- Conventional rolling J-tests reject in 21/40 ten-year and 15/35 fifteen-year
  windows, with a cluster ending in 2003–2014. Sup-Wald and Bai–Perron tests do
  not support one permanent break.
- P1/P2 dominate this episode. Removing them lowers conventional rejection
  counts to 5/40 and 6/35. Their construction is correct, but their
  sign-conditioned cells are frequently small and concentrated.
- HHI predicts larger absolute pricing moments, including after controls, but
  not persistent signed moments. This supports a concentration-to-noise
  mechanism rather than a causal claim of systematic mispricing.
- The nominal 5% asymptotic J-test is severely oversized: null rejection rates
  average 25.7% at 120 months and 16.9% at 180 months for the original assets.
  Null-imposing bootstrap calibration reduces their rolling rejections to 5/40
  and 8/35.
- Full-slope quartiles reduce conventional rejections to 2/40 and 2/35 and
  bootstrap-calibrated rejections to 0/40 and 0/35. Matched simulations do not
  indicate lower power than the original design.
- Paper-style tables remain stable under the diversified design. In the paired
  paper sample, three-factor OLS R-squared rises from 91.91% to 93.61%, GLS
  R-squared from 98.42% to 99.77%, and annualized MAE falls from 1.80% to 1.45%.
- VIX-state conclusions are threshold-sensitive for the original assets. The
  full-slope assets are not rejected in either state under any reported sample
  or cutoff, so the exercise does not establish a separate VIX-dependent SDF.

The defensible conclusion is not that the original model is uniformly valid.
Rather, its strongest rolling failures are amplified by concentrated test
assets and oversized asymptotic inference. A diversified slope sort combined
with null-imposing block-bootstrap inference produces a materially more stable
assessment.

## Results map

| Question | Primary table or figure |
|---|---|
| When does the original model reject? | `tables/01_instability/rolling_gmm_j_tests.csv` |
| Is there an unknown permanent break? | `tables/01_instability/break_test_summary.json` |
| Which assets drive the episode? | `tables/02_source/rejection_region_asset_summary.csv` |
| Does excluding P1/P2 change rejection rates? | `tables/02_source/p1_p2_exclusion_rolling_summary.csv` |
| Is the P1/P2 construction correct? | `tables/02_source/p1_p2_construction_audit.csv` |
| Does concentration predict noisy moments? | `tables/03_mechanism/hhi_pricing_moment_regressions.csv` |
| How oversized is the J-test? | `tables/03_mechanism/null_block_bootstrap_size.csv` |
| What remains after local calibration? | `tables/03_mechanism/rolling_j_null_bootstrap_summary.csv` |
| Are overlapping rejection sequences jointly unusual? | `tables/04_robust_framework/robust_framework_simultaneous_tests.csv` |
| Are full-slope results caused by low power? | `tables/04_robust_framework/robust_framework_power_calibration.csv` |
| Are paper-style tables robust to S1–S4? | `tables/04_robust_framework/table3_model_fit_and_tests.csv` |
| Do high- and low-VIX states reject? | `tables/05_vix_robustness/vix_state_j_tests.csv` |
| Does basis-momentum earn a premium beyond the three factors? | `tables/06_basis_momentum/bm_spanning.csv` |
| Does the SDF need basis-momentum? | `tables/06_basis_momentum/bm_model_comparison.csv` |
| Is the second-contract construction consistent? | `tables/06_basis_momentum/contract_audit.csv` |
| Does basis-momentum survive after publication? | `tables/06_basis_momentum/bm_out_of_sample.csv` |
| Does basis-momentum carry volatility risk? | `tables/06_basis_momentum/bm_volatility_exposure.csv` |
| Does commodity variance predict basis-momentum? | `tables/06_basis_momentum/bm_volatility_prediction.csv` |

All monetary pricing errors are monthly unless explicitly annualized. Bootstrap
p-values use null-imposing circular calendar blocks; exact draw counts and
block lengths are stored in the corresponding tables.

## Basis-momentum: a rival risk source (candidate extension)

Basis-momentum (Boons and Prado, 2019) is the past 12-month return of the held
contract minus that of the next contract on the curve. CARRY measures the slope
of the futures curve; basis-momentum measures how that slope has been changing.
The factor is long the five highest-signal commodities and short the five lowest
(Boons and Prado use the top and bottom four of 21 commodities; this project has
28). A three-commodity leg and a six-month signal are robustness checks. All tests
below were fixed before estimation. Bootstrap p-values use 12-month circular
blocks with 999 draws, impose the null, and cannot fall below 0.001.

**1. It earns a large premium the paper's model misses.** In the paper sample
(1975-04 to 2011-09) the primary factor earns 1.63% per month (bootstrap
p = 0.001). Boons and Prado report 18.4% per year (t = 6.73) for their own
sort over 1960 to 2014, so the two are of similar size but not directly
comparable. Its alpha
against AVG, CARRY and CMOM is 1.33% per month (bootstrap p = 0.001), and both
robustness versions are also significant.

**2. It loses when commodity volatility rises, and CARRY does not.** Following
Boons and Prado (Section 4.2), commodity variance is measured from daily returns
of the contracts the replication holds: aggregate variance uses an
equal-weighted index of them, average variance averages each commodity's own
variance. Both are winsorized at 1% and 99% and standardized, and the
innovation is the monthly change. A one-standard-deviation innovation lowers the
primary factor's return by 0.68% per month for aggregate variance (bootstrap
p = 0.017) and 0.71% for average variance (p = 0.026) in the paper sample,
about -8.1% and -8.5% annualized. The shock size is the standard deviation of
the innovation in each regression sample; `bm_volatility_exposure.csv` reports
it as `shock_sd`, with the implied return change in
`return_per_sd_shock_pct_month` and `return_per_sd_shock_pct_year`. Boons and Prado report -9.58% and -7.67% for
their sort. Through 2025 both remain significant (p = 0.024 and 0.007). CARRY has
no commodity-variance exposure in either sample (p >= 0.43). The three-commodity
version agrees; the six-month version is not significant.

Their second test, whether last month's variance level predicts the factor's
return, is not significant here (p = 0.21 and 0.11 in the paper sample).

**3. Like CARRY, it also loses when global equity volatility rises.** Using the
paper's Table 8 equity-volatility innovation, the primary factor's slope is
-2.21 in the paper sample (bootstrap p = 0.007), comparable with CARRY's -3.00 on
the same months (p = 0.012). The exposure comes from the long leg, as for CARRY.
Through 2025 it remains significant (-1.93, p = 0.014) while CARRY's is not
(-1.58, p = 0.34). The six-month version is not significant in the extended
sample (p = 0.37). VIX changes give no net exposure: the long and short legs
load significantly in opposite directions and offset.

**4. After publication, the evidence is weaker.** Basis-momentum was first
presented in 2015. From 2016-01 to 2025-12 the primary factor earns 1.08% per
month, but this is not significant (bootstrap p = 0.18), and its alpha is 0.71%
(p = 0.33). The robustness versions are close to zero. The drop is not itself
significant either (change in mean -0.49% per month, p = 0.56): ten years of
data cannot tell a smaller premium from an unchanged one.

**5. The 12 test assets cannot price it.** Adding basis-momentum to the SDF
raises OLS R-squared by at most about 3.5 points and its GMM coefficient is never
significant (p >= 0.22). None of the test assets is sorted on basis-momentum, so
they carry little information about it; the alpha test is the direct one.

**Interpretation.** Basis-momentum is a second, distinct source of commodity
risk premia. It shares CARRY's exposure to global equity volatility, and unlike
CARRY it is also exposed to commodity volatility, with a size close to what
Boons and Prado report. That supports their volatility-risk explanation in this
project's data, through 2025. Its premium is
not clearly present after publication, which is consistent with either decay or
too little data, and the analysis does not separate the two.

The post-2011 subsample was inspected before the post-publication split was
chosen; the publication date, decay test and volatility tests were not. The
commodity-variance tests were added after the equity-volatility results were
known, to match Boons and Prado's own measure. Variance is standardized over
its full 1973 to 2025 history; this rescales coefficients but does not change
p-values. Adding them changed the order of bootstrap draws, so earlier
bootstrap p-values moved by up to 0.02; estimates are unchanged.

Boons and Prado argue the premium survives trading costs with a rough estimate
(about 2.1% per year from a 4.4 basis-point half-spread), not a cost-adjusted
backtest. This project does not model trading costs.
