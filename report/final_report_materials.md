# Commodity risk premia • final research materials

## Results for the two proposal hypotheses

**H4.** Publicly available speculative positioning did not improve next-month commodity momentum forecasts in the reconstructed experiment. **H5.** Allowing the three SDF loadings to vary linearly with formation-month VIX modestly reduced one-step holdout RMSE through the paper endpoint. It increased RMSE when the exercise was extended through 2025. Neither sample rejects the joint null of constant loadings at 5%. The cross-sectional rolling study and the subsequent winner–loser study address separate questions.

### H4 • predictive speculation

CFTC Legacy futures-only annual files for 1986–2025 were retrieved with the original field selection, ordering and report-date restrictions. Their 275,975 market-report rows agree with the earlier collection note. The original weekly input file and its original byte digest remain unavailable. The [retrieval manifest](cftc_snapshot_manifest.csv) lists the current source URL, coverage and digest for each year. The estimation used the original 28-market mapping (no CFTC match for Barley), 1995 positioning warm-up and January 2000–December 2025 target calendar. The primary panel regression retained 27 commodities. The paper's rank-based C5 is used for the paper replication; original H4 uses strict-sign C5.

Aggregate SPEC is mean gross noncommercial participation, (long + short)/(2 × OI). Its surprise comes from an expanding AR(1) trained on at least 36 earlier adjacent month pairs. The panel and sort use changes in net noncommercial share, (long − short)/OI. Formation signals precede the return month. Portfolio membership is fixed at entry; missing exit returns invalidate the month. The original implementation checks the decision date and commodity entry-quote timing, excludes stale signals and October 2013's unresolved formation, and repeats the analysis with an additional seven-day delay. Of 1,624 dated calendar entries, 1,281 use the normal-Friday assumption and 301 a holiday-week buffer. Only part of the shutdown/backlog chronology has official notices. The remaining entries have explicit status in the saved calendar. This is an availability reconstruction using revised report history.

| Original test | Primary calendar | Seven additional days |
|---|---:|---:|
| Eq. 8, CMOM on lagged SPEC innovation, 241 matched months | β=.0970, HAC p=.870 | β=.0245, p=.965 |
| Eq. 9, add lagged AVG/CARRY/CMOM, same 241 months | β=.0613, p=.911 | β=−.0301, p=.953 |
| Commodity FE panel, contemporaneous factor adjustment | β=−.01244, p=.290, N=5,888 | β=−.01211, p=.309, N=5,878 |
| Panel with lagged factor controls | β=.00083, p=.952, N=5,885 | β=.01083, p=.458, N=5,875 |
| Highest-five minus lowest-five net-share changes, gross annual mean | −1.04%, 301 months | −1.29%, 299 months |
| Monthly three-factor alpha, 240 matched months | −.264%, p=.417 | −.324%, p=.284 |
| SPEC only vs historical mean, expanding OOS R²; CW p | −.92%, .837 | −1.01%, .668 |
| SPEC + factors vs historical mean, OOS R²; CW p | −6.21%, .491 | −7.79%, .431 |
| SPEC + factors vs factors alone, OOS R²; CW p | −.76%, .987 | −2.26%, .793 |

Eq. 8/9 use February 2000–October 2025 complete months, calendar Bartlett HAC(6), plus HAC(3/12) sensitivities. The panel uses month-clustered SE and includes formation carry/momentum; contemporaneous factor controls serve ex-post risk adjustment. Forecasts use at least 60 completed matched training observations, yielding 181 evaluation months from April 2005 through October 2025. Clark–West p-values are one-sided. Coverage, factor/sample rows, both regression specifications, portfolio statistics, alpha, forecasts and integrity checks are saved separately for each calendar. [H4 output directory](../results/extension/extension1_20261102/) · [Primary estimates](../results/extension/extension1_20261102/key_results.csv)

### H5 • conditional GMM with dynamic factor loadings

The conditional SDF equals 1 − (b0 + z b1)′(f − training mean). The 12 test returns and their interactions with z form 24 pricing moments for six loadings. The unconditional comparator has 12 moments and three loadings on identical dates. The last VIX observation of the prior calendar month is standardized with its training mean and population SD. “High” means strictly above the training median. All transformations, thresholds and estimated coefficients are frozen for each chronological holdout. One-step identity weighting is primary; the two-step comparison uses HAC, with lag 3 primary and 0/6/12 sensitivities. The Wald calculation conditions on estimated preprocessing constants.

| Measurement | Paper endpoint | Extended endpoint |
|---|---:|---:|
| Complete sample | 251 months, 1990-02–2011-09 | 421 months, 1990-02–2025-12 |
| Training / holdout | 167 through 2004-05 / 84 from 2004-06 | 280 through 2014-02 / 141 from 2014-03 |
| Training VIX mean / SD / median | 20.05036 / 6.37148 / 19.52 | 20.10729 / 7.72957 / 18.48 |
| High/low counts, train; holdout | 83/84; 35/49 | 140/140; 49/92 |
| One-step b1 AVG / CARRY / CMOM | −2.703 / −1.178 / −.715 | −2.567 / +1.431 / −2.161 |
| Individual two-sided p, same order | .395 / .554 / .529 | .067 / .145 / .057 |
| Joint Wald, 3 df, one-step; two-step | 2.55276, p=.46583; 7.50095, p=.05753 | 6.86755, p=.07624; 4.89562, p=.17960 |
| Overall holdout RMSE, constant → dynamic | 65.60 → 62.93 bp/month | 40.08 → 44.38 bp/month |
| High-state holdout RMSE | 134.88 → 118.53 | 100.84 → 111.21 |
| Low-state holdout RMSE | 71.71 → 57.90 | 74.95 → 95.39 |

All 251 overlapping dates have identical 12 returns, three factors and VIX. Both samples' archived CSVs were compared to regenerated results, including bootstrap draws. Two thousand circular-block draws per block length (6/12 months, seed 4576) give intervals containing zero for all interactions; the extended six-month-block RMSE improvement interval is [−25.88, 15.40] bp/month. Within each directory, aligned_panel.csv gives every exact date; preprocessing.json gives training constants; hac_sensitivity.csv gives joint tests; coefficients.csv gives individual inference; asset_state_pricing_errors.csv and state_metrics.csv give signed errors by asset, state and sample. [Short sample](../results/extension/dynamic_sdf/paper/) · [Extended sample](../results/extension/dynamic_sdf/extended/)

## Replication and robust cross-sectional pricing

Core replication uses same-contract monthly holding returns and formation-date rankings. It prioritizes vendor first notice (or cash-settled last trade) and uses appendix conventions for missing dates. Contracts must remain safe through next month-end. Strict-sign and unconditional-rank C5 have different availability. The paper-style rank C5 gives 447 return months, 12.95% annual mean (12.9549208% before rounding in the [final factor summary](../results/replication/tables/asset_pricing/three_factor_summary_statistics.csv)). The 13.42% figure in the historical audit belongs to an earlier summary; the balanced pricing sample has 427 months, 1974-08 through 2011-09. Three-factor uncentered OLS/GLS R² are 91.91/98.42%, GMM J p=.586, annualized fitted-return MAE 1.80%. Table 8 uses a 19-country equity-volatility proxy, 447 months for A and 442 for B. Original Propane history and the author's exact volatility measure remain unavailable. [Replication tables](../results/replication/tables/) · [Data methodology](data_methodology.md)

The following tests form one subsequent investigation. On 597 balanced extended months, the SDF uses AVG, rank CARRY and CMOM; the 12 test assets are P1–P4, Q1–Q5 and three sectors. Windows contain 120 or 180 complete observations, shifted by 12. Pricing errors are discounted returns. Each comparison below names its own benchmark.

| Question and comparison | Evidence and limit | Output |
|---|---|---|
| Are the pricing moments stable throughout? Rolling two-step GMM and fixed-SDF break tests | Asymptotic J rejects 21/40 and 15/35; full-sample p=.490. Sup-Wald block p=.146; Bai–Perron selects zero breaks. Rejections cluster in overlapping windows ending 2003–14. | [Rolling tests and breaks](../results/extension/tables/01_instability/) |
| Which assets drive the episode? Same-window decomposition and leave-P1/P2-out tests | Removing P1/P2 lowers rejections to 5/40 and 6/35; sign and membership audits confirm correct construction. Removing assets changes J degrees of freedom. | [Decomposition and construction audits](../results/extension/tables/02_source/) |
| Do concentrated portfolios produce noisy moments? HHI regression and imposed-null calibration | Controlled HHI coefficient on absolute moments 224.78 bp/unit, p=.0098. Conventional nominal 5% null rejection averages 25.69%/16.93%. Original local bootstrap rejects 5/40 and 8/35. Concentration is observational. | [HHI, bootstrap and size calibration](../results/extension/tables/03_mechanism/) |
| Does inference change using full-slope quartiles? Matched dates, same factors, diversified test assets | Conventional 2/40 and 2/35; calibrated 0/40 and 0/35. Original simultaneous max-J p=.294/.044. Injected opposite 100 bp errors: ten-year power 68.7% original, 71.9% quartiles; fifteen-year 88.0%/90.0%. The preidentified episode has descriptive selection risk. | [Simultaneous tests, power and local calibration](../results/extension/tables/04_robust_framework/) |
| Paper-style tables on paired original/quartile sets | Same 427 paper and 597 extended dates. Paper OLS R² 91.91→93.61%, GLS 98.42→99.77%; annualized MAE 1.80→1.45%. Different portfolios define the cross sections. | [Paired Table 3/6/7/8 and Figure 2 statistics](../results/extension/tables/04_robust_framework/) |
| Separate high/low VIX fits | 251/421 matched paper/extended observations. Extended original high-state bootstrap p=.062 at fixed 19.31 threshold and .016 at extended median 17.40. Quartile portfolios survive both thresholds. This exercise estimates within-state constant models. | [State-specific results](../results/extension/tables/05_vix_robustness/) |
| HHI covariance regularization | HAC/diagonal/PCA/HHI–PCA on identical original returns. Train 417 through 2010-11, hold out 180. HHI–PCA over PCA median bootstrap improvement .16 bp/month, 95% interval [−7.60, 8.87]. Regularized criteria require calibrated inference. | [Regularization](../results/extension/tables/06_hhi_shrinkage/) |
| Formation-slope curvature, slope states and safe-curve BM screen | Quadratic/hinge p=.706/.840; state interactions all p>.38. Safe-curve BM has monthly spanning alpha 116.05 bp; same 139 complete episode months, P1−P2 narrows −127.22→−106.48 bp. Related to the team BM study but a different curve experiment. | [Slope screen](../results/extension/tables/07_slope_screen/) |

## Maturity and seasonal carry experiments

The 2003–14 episode is selected ex post. The formation signals in 09–11 use trailing history and are available at formation under the project data conventions. The fitted SDF comparisons and selected-window statistics are ex-post pricing evidence. A feasible signal alone does not establish a real-time forecasting or trading gain.

| Experiment | Matched comparison and result | Output |
|---|---|---|
| 08 maturity attribution (ex post) | Same weights, same original SDF on original fit dates, matched near/next quotes. Extended 553/597 dates. Ten-year episode P2−P1 is 171.50 bp originally, 143.02 bp on matched near and 142.94 bp on matched next. Small near-minus-next component on observed dates; excluded contracts cannot be decomposed. | [Decomposition, coverage, volatility beta and rolling figure](../results/extension/08_maturity_phase1/) |
| 09 historical and formation-month medians | Formation signal uses prior 120 calendar months and ≥5 prior same-month observations. Same eligible set/dates for raw, all-month and same-month sorts; original fitted SDF. Ten-year episode 159.91/58.31/37.37 bp. Full-period incremental seasonal contrast p=.909 paper (352 months), .402 extended (522). | [Sort and coverage comparisons](../results/extension/09_seasonality_phase1/) |
| 10 factorial eligibility × ranking | Same matched 09 baseline; eligibility and ranking varied separately, all four cells retained. Ten-year historical-eligibility-only spread 35.25 bp; historical-ranking-only 154.19 bp versus raw 159.91. With fixed raw membership, over 522 months seasonal minus historical ranking −19.63 bp, p=.457. | [Factorial pricing and holdings](../results/extension/10_seasonality_factorial/) |
| 11 feasible alternative factor sorts, ex-post model evaluation | Same 12 original test assets; refit three-factor SDF per candidate on 375/545 matched months. Extended raw/historical/seasonal RMSE 17.54/19.84/19.57 bp/month. Seasonal spans historical + AVG/CMOM with 31.46 bp monthly alpha, p=.031. Joint cross-sectional fit does not improve. | [Model comparison, Table 8 and spanning](../results/extension/11_seasonal_carry_models/) |

## Speculative positioning, subsequent price feedback and incremental pricing

These studies reuse the two release calendars and six-month momentum ranks. Statistical significance at formation can reflect common information arriving during the ranking period. The published positions do not provide strong evidence for a subsequent price effect.

| Study | Sample and matched result | Output |
|---|---|---|
| Bidirectional prediction | 298 identical formation dates for the three primary equations. Contemporaneous/forward/reverse HAC(6) p=.272/.914/.159. Reverse three-lag OOS R² +.41% against own AR, about −.78% with delayed releases; none of the full-period forward 1/3/6-lag R² is positive. Includes local projections and prespecified lag/metric sensitivities. | [Directional equations, forecasts and projections](../results/extension/extension1_directionality_20261102/) |
| Time stability | Split at 2011-09; own-AR benchmarks and expanding estimates. Post-period reverse AR(3) +1.86% on 158 forecasts, Holm CW p=.034; +1.77%, p=.245 buffered. | [Split and rolling comparisons](../results/extension/extension1_time_stability/) |
| Trend chasing, median-ranked groups | 305 target months in the primary contrast. Next-month winner-minus-loser long-share change −.329 percentage points; extra delay reduces it to −.099 pp, adjusted p=.225. High-minus-low participation difference −.528 pp at baseline. | [Monthly contrasts](../results/extension/extension1_trend_chasing/) |
| Formation/next-month mechanism, five extreme winners and losers | Matched membership across adjacent periods. Formation winner-minus-loser long share +.248 pp (+.229 buffered); Holm p=.0033/.0136. Next-minus-formation −.601/−.315 pp. Winner return contemporaneous innovation p=.0095 becomes .106 when buffered. | [Leg tests and membership contrasts](../results/extension/extension1_paper_mechanism/) |
| Weekly paths | Same monthly cohorts, weeks −4 to +8; require complete interval endpoints. Gap peaks near weeks 2–3; by week 8 change from formation is −.924 pp baseline and −.595 pp with delay. | [Intervals and paths](../results/extension/extension1_weekly_positioning/) |
| Price feedback | From week 2, match quotes on the held contract over 1/2/4 weeks. Controlled winner slopes +.026/−.085/+.110; p=.885/.728/.742. Week 2 was selected after examining the path. | [Weekly return tests](../results/extension/extension1_weekly_price_feedback/) |

For the four proposed fourth factors, the three-factor comparator uses **strict C5** and the same observations as each candidate. Estimation ends September 2011. The identity-weighted linear SDF loadings and means are frozen for evaluation. The second design trains on the nine sorted portfolios and tests the three sector portfolios in later months; they may share underlying commodities. RMSE below is in **annualized percentage points**. Paired 12-calendar-month moving-block intervals condition on the training fit (3,999 draws, seed 4576).

| Candidate | Training / evaluation N | All 12, baseline → augmented | Held-out sectors | Output |
|---|---:|---:|---:|---|
| POSITION, high minus low monthly net-position changes | 90 / 150 | 3.79 → 5.32 | 2.99 → 5.37 | [Pricing, alphas and exposures](../results/extension/extension3_positioning_factor/) |
| SP, low minus high trailing 52-week spreading share | 90 / 150 | 3.79 → 4.61 | 2.99 → 6.19 | [Matched SP/POSITION comparison](../results/extension/extension4_sp_factor/) |
| LIQ_PROVISION, reversal of recent weekly flow scaled by previous open interest | 20 / 40 | 6.84 → 6.34 | 5.43 → 5.60 | [Flow and joint samples](../results/extension/extension5_liquidity/) |
| IMPACT, high minus low prior price change per unit of turnover | 92 / 155 | 3.77 → 8.12 | 3.10 → 10.84 | [Impact and joint samples](../results/extension/extension5_liquidity/) |

The flow-pressure confidence intervals include zero; the broader IMPACT sample performs worse, and its result changes on the short common sample. All four experiments use fixed memberships and gross returns. Trading costs and an independent causal price channel are outside the specifications.

## Team basis momentum and hedging pressure

**Basis momentum (BM).** At formation, compare cumulative completed-month returns of the held safe contract and the next eligible contract. Long five highest signals and short five lowest, with 12-month/three-per-leg and six-month/five-per-leg alternatives. On 14,948 audited rows the first contract matches the replication contract and its return exactly, with 98.89% second-contract coverage. Regressions compare the factor with AVG, rank CARRY and CMOM on dates available to the specific test.

- On 429 paper-period spanning observations, the monthly mean is 1.63%, alpha 1.33%; both block p=.001. For original-asset augmented pricing the primary matched samples are 420/590 months (paper/extended); the primary paper BM loading has p=.264, and all BM loading p-values are ≥.22 across reported cases.
- For the primary equity-volatility test on 432 paper observations, BM slope −2.21 (bootstrap p=.007), matched CARRY −3.00 (.012). Extended primary BM remains negative, −1.93 (.014); the six-month variant weakens. VIX changes give offsetting signed long/short exposures and weak net exposure. Coefficient tests use 999 circular block draws of length 12; model-table J tests use the ordinary asymptotic reference.
- Since 2016-01, the primary mean is 1.08% and alpha .71% monthly over 119 observations through 2025-12; respective block p=.180/.327. The mean-change test p=.564. This chronological period analysis uses the branch's first-presentation cutoff; it cannot distinguish decay from limited precision. [BM returns, contract audit, matched models, spanning, post-publication and volatility tables](../results/extension/tables/06_basis_momentum/)

**Hedging pressure (HP).** Commercial short minus long divided by their sum, averaged over 12 report months and lagged two months to the return. Long five highest, short five lowest; one-month averaging and three-month delay are alternatives. Omit shutdown-backlog return months. On 288 paper-period spanning observations, mean .86%, alpha .61% monthly (NW p=.007/.038). Extended mean .89%, alpha .68% (p=.002/.006). Alternative paper alphas have p=.119/.097. Original-asset three/four-factor comparisons use 286/450 complete paper/extended months for the primary sort. The GMM HP loading never reaches 5%. Of the nine lagged aggregate-positioning regressions per sample, extended Working's T predicting lower AVG survives Holm correction (p=.0083), with no corresponding paper-period finding. This uses report-month lags and a fixed exclusion calendar; H4 uses report-specific availability assumptions. [HP factor, spanning, matched SDF and predictive regressions](../results/extension/tables/06_positioning/)

### Slide 12 • commodity-volatility replication and reconciliation

The final deck, *group 7 commodity risk premia.pptx*, points slide 12 to chart13.xml and chart14.xml. Each data point was read from its embedded Excel worksheet and compared with the chart's cached number. The file below records both values, worksheet cells, series, units and the presentation digest. [Exact chart inputs](slide12_chart_inputs.csv)

| Figure 8, monthly return change per one-SD shock (%) | CARRY | Signed short | Long | BM |
|---|---:|---:|---:|---:|
| Commodity volatility | −.08 | +.13 | −.83 | −.69 |
| Global equity volatility | −.82 | +.23 | −.84 | −.60 |

| Figure 9, annual return change per one-SD commodity shock (%) | 1975–2011 | 1975–2025 | Boons and Porras Prado |
|---|---:|---:|---:|
| Aggregate variance | −8.30 | −6.90 | −9.58 |
| Average variance | −8.50 | −7.60 | −7.67 |

Anvesha supplied the original implementation in commit 1c0213f. Daily settlements are taken for the verified contract selected at formation. Within each commodity and holding month, returns use adjacent available positive settlements of that contract, from the observations in the formation-to-month-end interval. A commodity-month needs at least ten daily returns. Aggregate variance sums the squared daily equal-weight commodity index returns over the month. Average variance first sums squared returns for each commodity, then averages the eligible commodity variances. The two level series are separately winsorized at their full-history 1st and 99th percentiles, centered, divided by their sample SD, reindexed to month-end and differenced once. Full-history normalization makes these historical exposure diagnostics. The separate lagged-level regressions do not establish real-time forecast performance. [Original source at the uploaded commit](https://github.com/L7L70318/4576-group-project/blob/1c0213f4fdf069e4e3263183a2c40883aba9b02b/src/project/extension_analysis/basis_momentum.py)

| Primary shock regression | Paper, 432 months from 1975-04 to 2011-09 | Extended, 603 months from 1975-04 to 2025-12 |
|---|---:|---:|
| Aggregate variance, BM slope (bootstrap p) | −.010141 (.017) | −.008241 (.024) |
| Average variance, BM slope (bootstrap p) | −.009250 (.026) | −.008064 (.007) |
| Aggregate variance, CARRY slope (bootstrap p) | −.001145 (.800) | +.000511 (.909) |
| Average variance, CARRY slope (bootstrap p) | −.004691 (.437) | −.003704 (.472) |
| Previous-month aggregate / average variance predicting BM, bootstrap p | .211 / .107 | .506 / .534 |

Each regression uses the same available dates for BM, its long and signed short legs, CARRY and that shock. The unscaled coefficient is a decimal monthly return per unit of the innovation. Multiplying by a shock SD and 100 gives a monthly percentage-point effect; arithmetic annualization multiplies it by 12. The uploaded code supplies the regression, but does not specify the chart exporter’s SD mask. We retain **both** the SD on regression months and the SD on all observed shock months between that regression’s first and last dates. For example, the primary paper aggregate shock SD is .66767 on the 432 matched observations versus .68462 on the 438-month calendar. These give BM monthly effects of −.6771% and −.6943%, respectively, using the same slope.

With calendar SD, all eight Figure 8 cells reproduce at displayed precision. Figure 9 reconstructs the four project entries as −8.33%, −8.58%, −6.89%, −7.56% (paper aggregate/average, then extended aggregate/average). Three match the one-decimal slide values. The paper average-variance cell rounds to **−8.6%**, while the workbook says **−8.5%**; using the matched-date SD gives −8.54%. The remaining two entries are published comparisons transcribed from the deck. Confirmation of the original chart formatting/SD mask would settle the single display difference. The construction code and regression outputs are now available. [Per-cell comparison](../results/extension/tables/06_basis_momentum/slide12_reconciliation.csv) · [SDs and scaled effects](../results/extension/tables/06_basis_momentum/bm_volatility_shock_effects.csv) · [Monthly standardized levels](../results/extension/tables/06_basis_momentum/commodity_variance_monthly.csv) · [Lagged-level results](../results/extension/tables/06_basis_momentum/bm_volatility_prediction.csv)


## Interpretation for the presentation

H4 and H5 are the original proposal tests. H4 compares forecasts on identical dates under two release calendars. It cannot recreate a contemporaneous vintage of the CFTC database. H5 uses the replication asset and factor definitions on their VIX-available intersection at the paper endpoint, then repeats the analysis on the extended sample. Its shorter-sample holdout improvement does not persist. H4 uses the proposal's strict-sign carry control and the CFTC-available period. Its forecasts cannot be compared directly with full-period rank-carry pricing statistics.

The subsequent pricing and positioning analyses are exploratory. A positive BM spanning alpha measures the part of its gross return left over after exposure to three factors. The matched fourth-factor pricing test gives little evidence that BM prices the original portfolios. Its contemporaneous volatility exposure is consistent with compensation for volatility risk, but the regression cannot identify the cause of the premium. The HP spanning and cross-sectional pricing tests answer the same two distinct questions. HP shows an alpha in the primary sort and little evidence of a priced fourth loading. The weekly positioning pattern describes changes in positions around formation. The prospective price tests do not establish a causal effect. The selected 2003–14 carry episode is a retrospective diagnosis.

The [deck map](deck_results_map.csv) records the paper's published comparisons separately from generated estimates. Slides 11 and 13 use 2016 as the team's pre/post cutoff. The cited BM paper appeared in 2019. Refer to the two periods as “through 2015” and “from 2016” when interpreting the comparison. The estimated change in mean has bootstrap p=.564. The [acceptance checklist](final_acceptance.md) identifies the single unresolved chart cell and the remaining provenance qualifications.
