# Short slope-pricing screen

These are low-cost diagnostics, not final specification tests. The original 12 test
assets and three-factor SDF are unchanged unless the comparison explicitly adds BM.

## Nonlinearity in formation slope

The nonlinear coefficient is estimated month by month across individual commodities;
the reported mean uses Newey--West inference over time.

| specification               |   estimate_bp |   pvalue |
|:----------------------------|--------------:|---------:|
| quadratic                   |       6.31753 | 0.705911 |
| extreme_backwardation_hinge |     -22.2584  | 0.839982 |

## State dependence

States are formation-date backwardation share, slope dispersion, and the gap between
the two halves of negative-slope commodities. Reported interactions use fixed-SDF
P1-minus-P2 pricing moments. They ignore generated-SDF parameter uncertainty and are
therefore screening statistics.

| state                  |   estimate_bp |   pvalue |
|:-----------------------|--------------:|---------:|
| backwardation_fraction |   -23.5931    | 0.419292 |
| slope_dispersion       |     0.0353167 | 0.998632 |
| negative_slope_gap     |   -27.7803    | 0.382803 |

## Basis momentum

Because the raw first nearby contract survives to the following month in only about
half of formation months, BM uses the first two adjacent contracts after the front
that are both safe through the next month. The signal is twelve-month safe-near
momentum minus safe-deferred momentum. It is economically aligned with basis momentum
but is not an exact Boons--Prado replication.

Coverage: 609 factor months; spanning alpha = 
116.05 bp/month (HAC p=0.000), 
spanning R-squared = 0.107.

| period                     | model               |   observations | start               | end                 |   j_statistic |   j_degrees_freedom |   j_pvalue |   p1_error_bp |   p2_error_bp |   p1_minus_p2_error_bp |
|:---------------------------|:--------------------|---------------:|:--------------------|:--------------------|--------------:|--------------------:|-----------:|--------------:|--------------:|-----------------------:|
| rejection_region_2003_2014 | three_factor        |            139 | 2003-01-31 00:00:00 | 2014-12-31 00:00:00 |       15.0128 |                   9 |   0.090586 |     -19.8092  |       107.412 |               -127.221 |
| rejection_region_2003_2014 | plus_basis_momentum |            139 | 2003-01-31 00:00:00 | 2014-12-31 00:00:00 |       12.4571 |                   8 |   0.131945 |       8.59882 |       115.078 |               -106.479 |

Regularized/bootstrap rolling inference is deliberately not part of this first screen.
A promising signal should next be tested chronologically and with the existing
null-imposing rolling bootstrap.
