# Seasonal carry as a replacement pricing factor

The historical and seasonal signals subtract each commodity's trailing ten-year median, across all formation months or the same calendar month respectively. Every model buys the five lowest signals and sells the five highest on the same formation-date universe, with five prior same-month observations required. Ranks break ties by commodity code. No ex-post substitution occurs. The held contracts, original 12 test assets, AVG, and CMOM follow the replication. Original-universe raw CARRY reproduces its archived return series. Table 8 original-sample checks reproduce the archived Panel A slopes and Panel B volatility risk price and OLS fit.

## Three-factor pricing results

Each cell gives P1 / P2 / P2−P1 / 12-asset RMSE, in monthly basis points. Each model fits its own original two-step GMM estimator on exactly the same dates. Episode rows average 11 overlapping windows per length with end dates from September 2003 to February 2014. RMSE is computed from the 12 mean signed discounted returns within each estimation.

| Sample | Raw | Historical | Seasonal |
|---|---|---|---|
| Paper period, 375 months | −23.95 / 66.45 / 90.41 / 26.67 | −15.03 / 72.45 / 87.48 / 28.94 | −15.46 / 70.96 / 86.42 / 27.41 |
| Extended, 545 months | −24.70 / 41.01 / 65.71 / 17.54 | −20.54 / 46.42 / 66.96 / 19.84 | −23.21 / 44.95 / 68.16 / 19.57 |
| Episode, 120 months | −80.34 / 92.41 / 172.75 / 45.65 | −58.37 / 109.78 / 168.15 / 47.93 | −46.49 / 114.87 / 161.36 / 48.01 |
| Episode, 180 months | −58.14 / 96.89 / 155.03 / 39.66 | −46.92 / 103.29 / 150.21 / 41.35 | −34.81 / 109.73 / 144.54 / 41.97 |

Raw CARRY has the lowest realized RMSE in both main samples. Within the rejection episode seasonal CARRY improves P1 relative to historical CARRY while P2 deteriorates. The large remaining spread gives little support to replacing the factor to resolve the anomaly. Differences in fit are descriptive. J-test p-values in the output are conventional asymptotic values.

## Table 8 and spanning

Panel A uses the replication's 19-country global equity volatility innovation proxy. In the matched paper period, the raw, historical and seasonal slopes are −3.159, −3.568 and −2.273. In the extended period they are −1.686, −1.775 and −0.829. The paired seasonal-minus-historical slopes are +1.295 (HAC p=0.056) and +0.945 (p=0.068). Long-leg differences are +0.947 (p=0.046) and +0.752 (p=0.031). Signed short-leg differences have p=0.415 and 0.562. Seasonal ranking is associated with a less negative point estimate of volatility exposure, concentrated on the long side.

Panel B keeps P1–P4, AVG and the volatility shock. The estimated monthly volatility risk price is −0.00209 (Shanken p=0.034) in the matched paper period and −0.00276 (p=0.012) through 2025. Its joint Shanken pricing-error test gives p=0.043 and 0.597, respectively. This common regression is shared by the three models.

Regressing seasonal carry on AVG, historical carry and CMOM gives an intercept of 31.37 bp/month (HAC p=0.053) in the paper period and 31.46 bp/month (p=0.031) through 2025. Correlations between the two adjusted factors are 0.777 and 0.785. The positive extended-sample intercept concerns factor returns. It does not establish a gain in cross-sectional pricing or identify the source of the residual premium. The periods overlap.

Both main samples start in February 1979. Their 375 and 545 months require all factor variants and the original assets to be observed. The earlier factorial experiment additionally required the adjusted P1/P2 portfolio legs and used different matched dates. Table 8 and spanning use the model-comparison dates. The reported regression inference follows the existing Newey–West implementation.

[Model estimates](model_comparison.csv) · [Asset errors](asset_pricing_errors.csv) · [Factor returns](carry_returns.csv) · [Panel A](table8_panel_a.csv) · [Panel B](table8_panel_b.csv) · [Panel B errors](table8_panel_b_errors.csv) · [Spanning](spanning.csv)
