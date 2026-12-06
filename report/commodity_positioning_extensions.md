# Commodity positioning and liquidity extensions

This branch accompanies the Bakshi, Gao, and Rossi (2019) replication. It contains two studies for review.

## 1. Speculative positioning and commodity momentum

The formation-month change in noncommercial long share is **0.248 percentage points larger for winners than losers** (Holm-adjusted (p=0.0033)). Applying a seven-day release buffer gives **0.229 percentage points** (adjusted (p=0.0136)). The weekly winners-minus-losers long-share gap peaks around weeks two to three and then recedes. Published positioning changes provide little evidence of predicting subsequent winner or winner-minus-loser returns at one-, two-, or four-week horizons, or next-month CMOM. The positioning pattern is consistent with trend-following. The data also allow for other mechanisms and do not identify a causal price effect.

See the [complete positioning study](extension1_summary.md), [weekly positioning analysis](extension1_weekly_positioning.md), and [weekly return tests](extension1_weekly_price_feedback.md).

## 2. Incremental pricing tests for positioning and liquidity factors

Train through September 2011 and hold the estimated SDF parameters fixed for the evaluation period. Compare the three-factor model (AVG, CARRY, CMOM) with one additional factor at a time on matched months. The held-out-sector exercise trains on the nine sorted portfolios and evaluates agriculture, livestock, and metals in later months.

| Candidate fourth factor | Evaluation months | 12-asset RMSE, baseline → augmented | Held-out-sector RMSE, baseline → augmented |
|---|---:|---:|---:|
| POSITION, directional positioning | 150 | 3.79 → 5.32 | 2.99 → 5.37 |
| SP, spreading pressure | 150 | 3.79 → 4.61 | 2.99 → 6.19 |
| LIQ_PROVISION, positioning-pressure reversal | 40 | 6.84 → 6.34 | 5.43 → 5.60 |
| IMPACT, turnover-adjusted price impact | 155 | 3.77 → 8.12 | 3.10 → 10.84 |

RMSE is in annualized percentage points. These rows show the baseline release calendar and each study’s matched comparison sample. Different rows may use different months. The candidates do not consistently reduce pricing errors. The flow-pressure comparison has only 40 evaluation months and its bootstrap intervals include zero. See [POSITION](extension3_positioning_factor.md), [SP](extension4_sp_factor.md), and [liquidity factors](extension5_liquidity.md) for sensitivity checks and estimation details.

## Reproduce the studies

Install the project as described in the [repository README](../README.md). Use the cached processed inputs below, or prepare them with the futures and auxiliary-data notebooks. Use WRDS daily contract snapshots for the weekly returns and price-impact analysis. The CFTC timing analysis uses documented release-date assumptions and a separate seven-day sensitivity buffer.

- `data/processed/commodity_monthly.parquet`
- `data/processed/cftc_legacy_weekly.parquet`
- `data/processed/vix_monthly.parquet`
- `data/raw/wrds_contracts/1969-01-01_2025-12-31/contrcode=*.parquet`

From the repository root:

```bash
python scripts/10_extension1.py
python scripts/11_extension1_directionality.py
python scripts/13_extension1_time_stability.py
python scripts/14_extension1_trend_chasing.py
python scripts/15_extension1_paper_mechanism.py
python scripts/16_extension1_weekly_positioning.py
python scripts/17_extension1_weekly_price_feedback.py
python scripts/19_extension3_positioning_factor.py
python scripts/20_extension4_sp_factor.py
python scripts/21_extension5_liquidity.py
```

The scripts recreate the tables and figures under `results/extension*` (local generated files). The study uses strict-sign C5 to match its original experiments. The Phase 1 replication on this branch continues to default to rank-based C5.
