# Extension 1 — Proposal §6 / H4

Revised main study: see `extension1_directionality_design.md` and notebook06 for the screenshot's contemporaneous, forward and reverse tests. This document describes the original predictive/panel/portfolio supplement. Correction: Paper §6.2 equation10 uses the noncommercial share as its MAIN measure; Working's T is an alternative in footnote14, not the main measure.

## Question and fixed design

Does publicly available speculative positioning predict next-month momentum and commodity returns beyond the three existing factors? The design follows Proposal equations (8)–(11) and Table 4, with the following explicit implementation choices. Do not choose specifications by their significance.

Return sample: January 2000–December 2025, using the existing cached WRDS panel and its existing vendor-FND/appendix-fallback construction. Rebuild strict C5, M5 and AVG with the existing portfolio function, retaining pre-2000 return history for momentum. Existing author-data validation and replication outputs are untouched. CFTC history from 1995 warms up the AR model; the author attachment cannot substitute for post-2011 returns or CFTC positions.

## Predictors and availability

- CFTC Legacy **futures only**, existing 28-market mapping; Barley has no CFTC match. No silent stitching of new lumber/propane market definitions. Mapping and discontinued-market coverage are exported.
- `NC_i,t = (noncommercial long - noncommercial short) / open interest`. `delta_nc` is its adjacent calendar-month change, in decimal share units; coefficient × 0.01 is the return effect of a one-percentage-point change. Missing values are never filled with zero.
- `SPEC_t = mean_i[(noncommercial long + noncommercial short)/(2*open interest)]`, over fresh available reports in the mapped CFTC universe. Excludes spreading positions by explicit convention. This follows the share definition in Paper §6.2 equation10 (total long plus total short equals twice OI). The paper uses Working's T as an alternative in footnote14. All mapped markets contribute, even if that month's WRDS return is unavailable. Composition count is exported; exact historical series equality is not assumed.
- `delta_spec_t = SPEC_t - (a_hat_{t-1} + rho_hat_{t-1} SPEC_{t-1})`; expanding AR(1), intercept, minimum 36 adjacent monthly pairs, last dependent observation strictly before t. No full-sample AR fit, imputation, or normalization. Aggregate universe changes can influence levels: mean adjacent-market share changes provide a separate sensitivity result, not a replacement AR innovation.
- Predictor month t joins return month t+1 explicitly. Current futures-panel slope and momentum already describe formation t; do not shift them twice. Factor controls in equations 8/9 are calendar-lagged AVG/CARRY/CMOM.
- Incomplete historical release dates prevent a fully verified point-in-time archive. `release_calendar_assumptions.csv` distinguishes normal-Friday assumptions, conservative holiday-week buffers, official notices, announced schedules, and inferred 2019 Tue/Fri catch-up dates. No file is named the official complete release calendar. 2013 October formation is excluded because the newest released backlog report is unresolved; its adjacent change and AR lag are also unavailable. 2023 and 2025 delays are explicitly encoded. Official calendars can later replace this function without changing estimators.
- Monthly decision date is the last weekday at month end. Require release **strictly before** it because 15:30 ET CFTC releases can follow futures settlements. Reports older than 35 days are excluded. Signals at/after an individual stale entry quote are excluded for that commodity. This reduces, but cannot certify elimination of, market-calendar and intraday-timing error.
- Repeat every test with an additional 7-calendar-day release delay. This is sensitivity analysis, not proof that unknown revisions/delays are resolved. Cached CFTC values are not vintage-specific first releases. Trader reclassifications and corrections remain possible.

## Four tests

1. **Factor predictive regression**: CMOM_{t+1} on intercept and delta_SPEC_t (eq8); add f_t (eq9). Primary eq8 and eq9 use identical complete months. OLS, calendar-aware Bartlett HAC with fixed 6 monthly lags, normal two-sided tests of delta=0. Report 3/12-lag sensitivity and pre-/post-October2011, excluding 2008/2020/2022. Missing calendar months are zero score contributions for HAC, not compressed consecutive observations. Fixed lag choice is explicit and not labeled NW1994 optimal bandwidth.
2. **Commodity panel**: equation10 with commodity fixed intercepts, delta_NC, formation carry/momentum, and realized f_{t+1}. OLS dummy fixed effects is algebraically equivalent to the within estimator; month-clustered sandwich SE with finite-sample correction and G−1 t inference. No month fixed effects because common factors would be collinear. Separate variant uses f_t to make the factor controls available ex ante. Report all four sectors, leave-one-sector-out, and BH-adjusted p-values over the five all/sector delta tests. Eq10 is conditional risk adjustment, not a feasible forecast using future factors. Monthly clustering does not protect against arbitrary cross-month dependence.
3. **Positioning portfolio**: fixed 5 highest delta_NC long / 5 lowest short, each leg equal-weight and gross exposure2. Require ≥10 eligible contracts. Ties broken by paper code; missing exit returns invalidate the month, never change membership or trigger ex-post reweighting. Report gross annual mean (12×), annual volatility (sqrt12× sample SD), Sharpe, min/max, hit rate, and three-factor alpha with HAC. Alpha conditions on all factors and can have fewer observations than gross statistics. Costs/margin implementation are not modeled; discontinuous observed-month drawdown is labeled accordingly.
4. **OOS**: expanding window from January2005 after ≥60 valid training months (training return dates strictly earlier than forecast return date). All models use the same eligible training rows: historical mean, SPEC only, factors only, SPEC+factors. OOS R²=1−SSE_model/SSE_benchmark. Compare SPEC only and augmented model to historical mean; compare augmented model to factors-only for incremental information. Clark–West adjusted loss = e0²−e1²+(forecast0−forecast1)²; intercept HAC t, **one-sided** normal p for improvement. Report October2011+ subset of these expanding forecasts, not frozen-parameter post-publication forecasts. H4 is not considered established merely by an in-sample p-value or a positive CW statistic when OOS R² is negative.

## Validation and reproducibility

`tests/test_extension1.py` checks HAC against statsmodels, true calendar gaps, no future-data dependence of recursive AR/expanding predictions, shutdown and same-day release handling, portfolio membership independence from future returns, CW sign/adjustment, and panel within-coefficients plus independently assembled clustered covariance. These validate implementation, not the economic hypothesis or inferred release dates.

`python scripts/10_extension1.py` runs offline and saves the full study under `results/extension/extension1_20261102`. Notebook `05_extension1_predictive_speculation.ipynb` contains the run, assertions and table interpretation for manual execution. `scripts/04_extend.py` calls the same implementation. Inputs/parameters are hashed; output Parquets preserve membership, signal dates, AR estimates and forecasts. Source snapshot and a file inventory accompany results. Source code and unexecuted notebook are suitable for Git; local data/results remain ignored.

Generated-regressor AR uncertainty, unknown historical CFTC vintages and exact calendars are not resolved by the reported HAC/cluster tests. Conclusions must remain conditional on these inputs. No Extension 2 model is included.

## Primary methodological and calendar sources

- Local Proposal.pdf, section6, equations8–11 and Table4.
- CFTC reporting conventions and lack of complete historical release list: https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm
- Official special notices, 2023 release dates and historical corrections: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm
- 2013 shutdown: https://www.cftc.gov/PressRoom/PressReleases/6745-13
- 2019 catch-up sequence: https://www.cftc.gov/PressRoom/PressReleases/7864-19
- 2025 revised catch-up schedule: https://www.cftc.gov/PressRoom/PressReleases/9147-25
- Clark and West, working-paper version of nested forecast comparison: https://www.kansascityfed.org/documents/5368/pdf-RWP05-05.pdf

Sources consulted 2026-11-02. Preannounced schedules are not retrospectively certified actual timestamps.
