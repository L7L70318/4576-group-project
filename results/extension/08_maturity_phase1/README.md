# Phase 1 · Maturity attribution of commodity carry pricing errors

## Empirical findings

The next eligible contract retains almost all of the matched P2 minus P1 pricing error in the previously identified rejection episode. In every one of its 11 ten-year and 11 fifteen-year windows, the next-contract contribution exceeds the absolute near-minus-next contribution. The spread changes sign across windows.

Signed mean discounted returns are in basis points per month. Each episode row equally weights the overlapping windows ending from September 2003 through February 2014. The other rows use one SDF for the indicated sample. Matched P1 and P2 always use the same dates.

| Sample | Asset | Original near | Matched near | Next contract | Near minus next |
|---|---|---:|---:|---:|---:|
| Episode, 120 months | P1 | −79.80 | −83.55 | −69.76 | −13.79 |
| | P2 | 91.70 | 59.47 | 73.18 | −13.71 |
| | P2−P1 | 171.50 | 143.02 | 142.94 | 0.08 |
| Episode, 180 months | P1 | −58.41 | −60.44 | −52.45 | −7.99 |
| | P2 | 97.07 | 72.98 | 80.66 | −7.67 |
| | P2−P1 | 155.49 | 133.42 | 133.11 | 0.32 |
| Paper sample | P2−P1 | 45.06 | 32.89 | 28.95 | 3.94 |
| Extended through 2025 | P2−P1 | 38.08 | 30.39 | 26.07 | 4.32 |

Missing next-contract quotes matter for the level. In the episode, matching reduces the mean contrast by 28.48 bp in 120-month windows and 22.07 bp in 180-month windows, primarily through P2. Average matched counts are 96.5 of 120 and 149.5 of 180. Across the extended pricing sample, 553 of 597 months remain. The two maturity components of the excluded months are unobserved.

The original Table 8 Panel A regression is reproduced at 447 months and a CARRY beta of −2.725. On 409 matched paper-sample months, the near beta is −2.510 (HAC p = 0.017), the next-contract beta is −2.652 (p = 0.005), and the spread beta is +0.142 (p = 0.500). Through 2025, the corresponding 578-month estimates are −1.312, −1.493 and +0.180, with p-values of 0.299, 0.190 and 0.329. The regressor is the replication's 19-country equity-volatility change proxy.

## Economic interpretation

Both P1 and P2 have negative relative-maturity contributions on average in the episode. These contributions largely cancel in P2−P1. The signed anomaly therefore survives moving the original holdings one eligible maturity out. In the paper sample, CARRY's negative equity-volatility exposure also survives this change. The design locates these effects on the observed curve. Identifying their economic cause, delivery-season effects, or the response of the joint J statistic requires a separate test.

## Construction and verification

The implementation preserves formation weights, including both signed legs of rank CARRY. It holds each contract from entry to exit using the audited basis-momentum rule. A missing constituent invalidates the portfolio leg for that month. Pricing uses the original 12-asset two-step GMM fit on each original sample. Archived slope coefficients are reused and the same estimator recovers the jointly fitted factor means omitted from the archive. The SDF stays fixed when restricting dates or changing maturity. Output covers all 40 ten-year and 35 fifteen-year windows.

On observed dates, portfolio return and discounted-moment identities hold to within 2 × 10⁻¹⁶ in decimal units. The original ten-year episode errors match the archived P1/P2 errors within 10⁻¹² bp. The pricing table's HAC standard errors condition on the fitted SDF and use the project's automatic lag rule on successive available observations. The overlapping episode averages are descriptive.

[Contract coverage and identity audit](contract_coverage_identity.csv) · [Pricing-error decomposition](pricing_error_decomposition.csv) · [Rolling P2−P1 figure](rolling_p2_p1.png) · [CARRY volatility exposure](carry_volatility_exposure.csv)
