# Commodity carry eligibility and ranking

The original negative raw slope serves two functions. It selects commodities in backwardation, and its magnitude ranks those commodities into P1 and P2. This comparison varies these decisions separately, using the Phase 1 matched universe, the original three-factor SDF fitted on each original window, and identical return months for every cell. Adjustments subtract the commodity's trailing ten-year median across all formation months or within the corresponding calendar month.

| Eligibility and ranking | Ten-year episode, all-month / same-month | Fifteen-year episode, all-month / same-month | Extended sample, all-month / same-month |
|---|---:|---:|---:|
| A · raw eligibility, raw ranking | 159.91 / 159.91 | 146.32 / 146.32 | 65.88 / 65.88 |
| B · raw eligibility, adjusted ranking | 154.19 / 112.71 | 143.39 / 95.42 | 51.56 / 31.93 |
| C · adjusted eligibility, raw ranking | 35.25 / 47.21 | 25.64 / 37.70 | 13.63 / 22.79 |
| D · adjusted eligibility, adjusted ranking | 58.31 / 37.37 | 46.93 / 28.17 | 46.81 / 30.95 |

Entries are signed P2 minus P1 pricing errors in bp/month. Each episode column averages 11 overlapping windows ending between September 2003 and February 2014. The extended column uses one fit and 522 matched months.

**Eligibility.** Relative-to-history eligibility alone compresses the ten-year episode spread by 124.66 bp with all-month medians and 112.69 bp with same-month medians. It changes both which commodities enter and how concentrated the portfolios are. The all-month C–A spread difference is −70.81 bp in the paper period (paired HAC 95% interval −133.21 to −8.42) and −52.25 bp through 2025 (−108.99 to +4.49).

**Ranking and interaction.** Within identical raw-backwardation memberships, replacing all-month ranking by same-month ranking moves the ten-year P1 error from −72.42 to −53.91 and P2 from +81.77 to +58.80. Counts and equal-weight HHI are identical month by month. In contrast, applying the seasonal adjustment only to eligibility produces a larger spread than all-month eligibility. For the seasonal sort the interaction D−B−C+A is +37.36 bp at ten years and +41.36 bp at fifteen years. Improvements attributed to changing one decision at a time overlap.

**Interpretation.** Persistent commodity-level differences in normal slope may affect which assets enter a backwardation sort. Conditional on actual backwardation, a commodity's usual slope for the formation month may help distinguish its relative position. The latter reading has limited precision. In 522 months, the paired B same-month minus B all-month spread is −19.63 bp, HAC 95% interval [−71.39, +32.14], p=0.457. Evidence in the preidentified episode is descriptive. The design addresses signed pricing errors, and provides no direct test of inventories, scarcity or joint model rejection.

**Verification and files.** A and D reproduce Phase 1 at the same matched counts in the paper period, extended period and all 75 rolling windows. A/B and C/D have identical eligible sets and constituent counts for each portfolio every month. HAC intervals use paired monthly observations, calendar lag distances and a fixed fitted SDF. [Pricing estimates and contrasts](factorial_pricing.csv) · [Constituent counts and HHI](holdings.csv)
