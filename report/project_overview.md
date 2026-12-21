# Commodity futures risk pricing: project overview

We replicate the Bakshi, Gao and Rossi (2019) three-factor model and extend through 2025 to test rolling-window stability. The factors explain much of the variation in mean returns across 12 portfolios during the paper period. The largest rolling pricing deviations concentrate in backwardation portfolios P1 and P2. Changing test-portfolio eligibility narrows their error gap considerably. Substituting seasonal carry as a factor offers little overall fit improvement.

## Data and replication

At month-end, use notice or last-trade dates to select a contract safe to hold and use its own entry and exit prices for next-month returns. The main panel contains 15,076 commodity-months with 14,937 valid returns. A historical comparison matched 10,373 commodity-months across 27 commodities to the paper data, with mean absolute monthly difference about 30.55 basis points. Missing early history and the original Propane contract limit coverage. [Data methodology](data_methodology.md) · [Contract selection and preparation](../src/project/preparation.py)

| Replication target | Result and interpretation | Implementation |
|---|---|---|
| Carry construction | Buy the five lowest slopes and sell the five highest each month. The final annualized mean is 12.95% over 447 months (13.42% in the earlier audit), versus 16.34% over 501 months in the paper. Requiring opposite signs leaves 318 months. | [Portfolio construction](../src/project/portfolios.py) · [Discrepancy audit](../src/project/carry_discrepancy.py) |
| Table 3 / Figure 2 | All 12 test portfolios and three factors overlap for 427 months. Cross-sectional OLS/GLS R² are 91.91%/98.42%. Two-step GMM J has p=0.586. Annualized MAE is 1.80%, versus 1.84% in the paper. | [Replication report](asset_pricing_replication.md) · [Estimation code](../src/project/asset_pricing.py) |
| Table 8 | A 19-country equity-index proxy measures changes in global equity volatility. Across 447 months the Carry slope is −2.725, consistent with lower carry returns when volatility rises. | [Results and proxy definition](equity_volatility_replication.md) · [Replication entry point](../scripts/03_replicate.py) |

## Extensions

P2−P1 measures the difference in signed pricing errors in basis points per month. Matching differs across experiments. Compare estimates within each experiment.

| Research question | Main finding | Results and code |
|---|---|---|
| When is the model rejected? | Conventional J rejects in 21 of 40 ten-year and 15 of 35 fifteen-year windows. Removing P1/P2 lowers the counts to 5 and 6. There is no significant single permanent break. | [Rolling tests and decomposition](../results/extension/README.md) · [Window estimates](../src/project/extension_analysis/stability.py) |
| How important are small samples and concentration? | Imposed-null block bootstraps reduce rejections to 5/40 and 8/35 for the original portfolios. Slope quartiles give 0/40 and 0/35 with the same calibration. Original-portfolio VIX results depend on the threshold. | [Results and figures](../results/extension/README.md) · [Robust tests](../src/project/extension_analysis/robust_framework.py) |
| Do alternative GMM weights or slope information help? | HHI predicts pricing-moment variance, but median out-of-sample RMSE improvement for HHI–PCA over ordinary PCA is only 0.16 basis points, with an interval spanning zero. Curvature and state screens offer little explanation, and basis momentum does not remove the positive P2 error. | [Weighting results](../results/extension/tables/06_hhi_shrinkage/README.md) · [Weighting code](../src/project/extension_analysis/hhi_shrinkage.py) · [Slope results](../results/extension/tables/07_slope_screen/README.md) · [Screening code](../src/project/extension_analysis/slope_screen.py) |
| Is the error mainly in nearby contracts? | In ten-year windows ending September 2003–February 2014, the matched nearby-contract gap averages 143.02 versus 142.94 for the next available contract. Missing second-contract quotes affect coverage. | [Maturity attribution](../results/extension/08_maturity_phase1/README.md) · [Code](../src/project/extension_analysis/maturity_phase1.py) |
| How does changing eligibility and ranking affect the spread? | The matched raw signal gives 159.91 in these windows. Subtracting the trailing ten-year median gives 58.31, or 37.37 with calendar-month adjustment. Changing eligibility alone under the all-month median and retaining raw ranks gives 35.25. The incremental effect of seasonal ranking is imprecise in the full sample. | [Seasonal adjustment](../results/extension/09_seasonality_phase1/README.md) · [Code](../src/project/extension_analysis/seasonality_phase1.py) · [Eligibility and ranking decomposition](../results/extension/10_seasonality_factorial/README.md) · [Code](../src/project/extension_analysis/seasonality_factorial.py) |
| What happens if seasonal Carry replaces the factor? | Refit on the original 12 assets and 545 matched extended months. Pricing RMSE is 17.54 for raw Carry, 19.84 with historical adjustment and 19.57 with seasonal adjustment. Overall fit does not improve. | [Factor comparison](../results/extension/11_seasonal_carry_models/README.md) · [Code](../src/project/extension_analysis/seasonal_carry_models.py) |

Earlier tests selected the overlapping 2003–2014 windows retrospectively. Maturity and seasonal decompositions locate the pricing errors. Causal interpretation in terms of inventories or scarcity remains limited.

## Execution

Install dependencies and prepare inputs as described in the [repository README](../README.md). The commands below run replication and extension results separately. See the [extension pipeline](../src/project/extension_analysis/pipeline.py) for execution order.

```bash
python run_all.py --results-only --offline --replication-only
python run_all.py --results-only --offline --extension-only
```

The final pipeline includes stages 08–11 after stage 07. To run those individual studies with their prerequisites already available, use the following entry points in order:

```bash
python -m project.extension_analysis.maturity_phase1
python -m project.extension_analysis.seasonality_phase1
python -m project.extension_analysis.seasonality_factorial
python -m project.extension_analysis.seasonal_carry_models
```
