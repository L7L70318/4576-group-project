# Extension 1 revised: contemporaneous association and two-way predictability

## Correction and scope

Paper §6.2 equation (10), printed p633: the main individual speculation index is `(noncommercial_long + noncommercial_short)/(total_long + total_short)`, averaged equally across commodities. Total long and total short are each open interest. **Working's T is an alternative in footnote14**, defined in the Internet Appendix p7; the paper reports that its alternative pricing model is rejected at p=0.048. Earlier conversation and the first extension design incorrectly described Working's T as the main measure. This revision corrects that attribution without altering the previous saved results.

The main extension signal remains the recursively estimated AR(1) innovation in aggregate noncommercial share. This is consistent with the Proposal's innovation convention, but the precise innovation filtering and historical release timing are not claimed to duplicate the paper. Working's T innovations and the share's simple first difference are sensitivity metrics. The first difference helps detect whether results depend on AR residual construction. Working's T uses the Appendix's two strict inequality branches; when commercial long equals short, the Appendix gives no branch, so the value is missing. All positions must be nonnegative and commercial long+short positive. Missing or stale reports are excluded before averaging.

The target sample, existing monthly futures and CMOM construction, release reconstruction, 35-day freshness limit, no-same-day-release rule, and recursive AR history are inherited from Extension 1. There is no new data download or revised futures sorting rule. Old panel/portfolio tests remain available in notebook05; notebook06 is the revised aggregate mechanism study. It is not a new SDF, nor a completed replication of Table10's pricing exercises.

## Exact screenshot equations

Write `M_t=CMOM_t` and `S_t=delta_SPEC_t`, where S is the chosen innovation or first difference:

1. Same month: `M_t = a + b S_t + error_t`.
2. Forward: `M_(t+1) = a + b S_t + c M_t + error_(t+1)`.
3. Reverse: `S_(t+1) = a + d M_t + e S_t + error_(t+1)`.

All three equations use **identical formation-month rows** where M_t, S_t, M_(t+1), S_(t+1) exist, within each metric/calendar/control specification. This deliberate common-sample restriction removes sample differences between equations but loses the final formation month and some isolated months. Forward/reverse outcomes are next month; same-month outcome is current month. Every shift occurs on a complete calendar before missing observations are dropped. No calendar gap becomes a one-month lag.

Main test: two-sided normal p-values from calendar-aware Bartlett HAC6. HAC3/12 sensitivity; Holm adjustment over the three focal coefficients. Separate risk-control versions add AVG_t, CARRY_t and log(VIX_t). Those versions use their own common sample because C5 has missing months. No causal interpretation is assigned to conditioning on contemporaneously endogenous variables. Main estimates are raw units: forward coefficient ×0.01 is the return effect associated with a one-percentage-point S increase; reverse coefficient ×0.01 is the S change associated with one-percentage-point CMOM.

Prespecified subperiods: through September2011; October2011+ targets; exclusion of 2008/2020/2022. Excluded months remain calendar holes and affected adjacent rows are lost. Boundary current/target information must both be in the permitted calendar block; the same formation-month comparison applies to all three equations. Never select a reported period by its p-value.

## Directional evidence beyond one lag

Estimate both autoregressive equations using own and cross-variable lags p=1,3,6. The null sets all p cross-variable lag coefficients to zero. Report HAC Wald chi-square tests with p restrictions, and Holm adjustment over two directions within each prespecified p/control/HAC/metric/calendar case. This is a **Granger-style incremental prediction test**; it does not identify interventions or structural causality. Lag order is not selected to maximize significance. Risk-controlled versions add lagged AVG, CARRY and log VIX; complete samples are identical for the two outcomes.

ADF with intercept and fixed6 lags is a diagnostic on each variable's longest contiguous nonmissing block; record that block and sample size. Do not remove holes then pretend the series is continuous, do not let ADF results choose a favorable transformation, and do not claim that passing ADF validates causal interpretation.

## Dynamic association (local projections)

For h=0,...,6, regress each outcome at t+h on the opposite variable at t, controlling three prior lags of both variables. For h>=1, also control the current outcome at t (e.g. M_t for the forward response) to ask about information beyond current persistence. h0 omits the current outcome as a regressor to avoid identity regression. Each horizon uses its available sample, whose n is reported; the changing conditioning at h0 is explicit. These are horizon-specific future monthly outcomes, **not cumulative responses**.

Plot effects per +0.01 predictor, with pointwise95% HAC intervals and bandwidth max(6,h). Table includes Holm p-values across seven horizons per direction. Bands are not simultaneous confidence bands. No Cholesky ordering, structural shock, or exogenous instrument is assumed. Call the output `dynamic predictive associations`, not causal impulse responses. Generated-AR-parameter uncertainty is not separately bootstrapped; first-difference sensitivity reduces reliance on that generated signal but does not solve endogeneity.

## Bidirectional out-of-sample tests

At each formation date t, train only on rows with outcomes realized by t. Minimum60 common valid months; expanding estimation starting at the first eligible formation month on/after January2005. For each fixed order p=1,3,6, compare p own lags to p own plus p cross-variable lags in each direction; p=1 matches the screenshot. Use identical training/forecast formation months in both directions, no full-sample standardization.

Report R² OOS relative to the same-order own-AR(p) benchmark, plus the one-sided Clark–West adjusted-loss test with HAC6. This is a stricter incremental-information benchmark than merely beating the historical mean. Negative OOS R² means the added variable worsens squared prediction error. No observation of S_(t+1) or M_(t+1) is used to fit the forecast for that month. Historical availability remains subject to the disclosed date and vintage limitations.

## Interpreting mechanism and causality

- Same-month positive relation with weak forward/reverse prediction: consistent with common contemporaneous shocks or quick information absorption; neither mechanism is proven.
- Robust forward prediction: speculative activity contains leading information about momentum; still may proxy omitted news or risk-bearing conditions.
- Robust reverse prediction: consistent with participation responding to momentum performance; CMOM is a spread return, so this does not by itself demonstrate commodity-level trend chasing.
- Both directions: consistent with feedback or persistent omitted common causes; not proof of a feedback causal loop.
- Significance in one direction and insignificance in the other is **not** a statistical test that the directional effects differ. Effects also have different units.
- Require stability across calendars, controls, metrics, lags and OOS before drawing a strong narrative. Report failures and sign changes openly. The specifications are sensitivity analyses, not a menu for picking significance; Holm families do not cover every exploratory comparison in the project.

Unresolved confounding includes supply/demand news, risk appetite, changing market composition and trader classifications. The last released CFTC observation is measured before month end, so same-month regressions mix observation windows and are not exact synchronized structural equations. Revised CFTC values are not first-release vintages. The extra7-day delay tests availability sensitivity only.

Credible causal effects would need a separately justified external shock, instrument or quasi-experiment, and checks of exclusion restrictions/pretrends. Ordinary AR innovations and CFTC reporting delays do not automatically supply such identification. No unsupported causal guarantee is made.

## Reproduction

Run `python scripts/11_extension1_directionality.py` or notebook06. Results go to `results/extension/extension1_directionality_20261102`, preserving the original study directory. Source/parameter snapshots, data and configuration hashes, signal audit, estimation-sample dates and OOS training dates are saved.

`tests/test_extension1_directionality.py` tests the two Working-T branches, same-month calendar shifts, common samples, directional orientation in simulated data, HAC Wald against independent statsmodels covariance, LP horizon construction, no-future OOS training, and contiguous ADF blocks. These tests validate code behavior, not the causal validity of the observational dataset.

Sources: local Paper.pdf §6.2 eq10/12 and footnote14; Internet Appendix.pdf Working's T definition; Proposal.pdf §6. Methodological references consulted 2026-11-02:

- statsmodels Granger test definition: https://www.statsmodels.org/stable/generated/statsmodels.tsa.stattools.grangercausalitytests.html
- Jordà and Taylor (2024), Local Projections, especially identification discussion: https://www.frbsf.org/wp-content/uploads/wp2024-24.pdf
- CFTC source/calendar references retained in `extension1_design.md` and the inherited release calendar CSVs.
