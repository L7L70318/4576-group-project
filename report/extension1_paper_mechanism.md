# Extension 1: Positioning around momentum formation

Bakshi, Gao, and Rossi (2019), §6.2 and Appendix A, motivate two comparisons. The time-series exercise follows the structure of Table 10 Panel A, using the M5 factor, its long winner leg, and its signed loser short leg. The commodity-level exercise follows equations (10), (13), and (14), separating total noncommercial participation into its long and short shares, each with denominator twice open interest.

At month-end t, rank commodities with an available CFTC position snapshot by their compounded returns over the past six months, including t. The overall portfolios use the five highest and five lowest ranks. Track these same contracts' commodity markets over the positioning intervals t−1 to t and t to t+1. The t−1 to t change overlaps the ranking window and measures an association at formation. Compare only months with consecutive, distinct report snapshots for all members of both legs. In the double sort, use total speculative participation available at t−1 to split the cross-section into halves, and take the two highest and two lowest momentum ranks within each half. All four cells must have complete changes in both intervals for the double-sort comparison. Ties are resolved by commodity code. Each estimate weights commodities within a leg and months equally.

The Table 10A-style regressions use the existing aggregate noncommercial share's recursive AR(1) innovation. Each one-factor regression is estimated on common months for both legs and both innovation timings. The adapted baseline uses local data from 2000 onward, a reconstructed CFTC release calendar, and HAC(6). The paper uses a 1986–2011 sample and an automatic Newey–West bandwidth. All grouping estimates are monthly percentage points. Holm adjustments cover the three primary positioning contrasts within each period, outcome, horizon, and release scenario. The group estimates describe associations. The same-month change overlaps the ranking window, the denominator is open interest, and the CFTC category covers a variety of traders.

| Long-share contrast, full sample | Baseline | Seven-day release delay |
|---|---:|---:|
| Winner minus loser, formation month | +0.248 | +0.229 |
| Winner minus loser, following month | −0.353 | −0.087 |
| Following month minus formation month | −0.601 | −0.315 |
| High minus low participation, following-month winner–loser spread | −0.376 | −0.375 |

The formation-month spread is positive under both calendars (adjusted p = 0.0033 and 0.0136). The paired decrease across horizons is also significant (adjusted p below 0.001 under both calendars). The following-month negative spread by itself is sensitive to the calendar (adjusted p below 0.001 versus 0.536). The high-minus-low contrast remains negative (adjusted p = 0.012 and 0.031). The baseline formation-month winner long share alone rises by 0.127 pp (unadjusted p = 0.058). The formation-month gross participation spread is negative (−0.485 pp), as the net result also reflects the short component. In the January 2000–September 2011 formation-month overlap, the winner long-share change is +0.010 pp (unadjusted p = 0.911). The local data therefore provide a relative long-share association in the extended sample, with limited evidence of a standalone increase among winners.

In the full-sample Table 10A-style comparison, the current innovation positively relates to the winner return (slope 0.894, unadjusted p = 0.0095, versus p = 0.106 with the delay). The net M5 slope is 0.614 (p = 0.204), and the lagged innovation has little relation to M5 (p = 0.875). These descriptive regressions provide a comparison with the published time-series exercise. Table 10 Panel B concerns cross-sectional pricing and is outside this extension.

Run `python scripts/15_extension1_paper_mechanism.py` after generating Directionality. The default output directory is `results/extension/extension1_paper_mechanism`.
