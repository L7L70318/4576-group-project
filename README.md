# IEOR 4576 — Commodity Risk Replication and Robustness Extension

Replication and extension of Bakshi, Gao, and Rossi (2019), “Understanding the
Sources of Risk Underlying the Cross Section of Commodity Returns.” The project
first reconstructs the paper's AVG, CARRY, and CMOM model, then studies why its
rolling cross-sectional pricing tests become unstable in some periods.

[Project overview: data, replication, extensions and code](report/project_overview.md)

## Final submission

The [final research report](report/final_report_materials.md) covers the original H4 and H5 tests and the subsequent team investigations. The [integration record](report/final_integration.md) lists the verification results and remaining source-data limitations.

From a checkout of `final-submission`, install once using Python 3.10–3.13:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

**Full rebuild from the authorized raw cache:** put the original `wrds_contracts/`, `equity_indices/`, and `auxiliary/` directories under `data/raw/`, preserving their subdirectories. Run from the repository root:

```bash
python run_all.py --offline
```

The verified offline run took **about 50 minutes** on the project Mac with Python 3.11.16 (clean run log opened 17:03:38, last output 17:53:23). This includes input preparation, replication and 27 extension stages. It started without processed data or previous results. The [validation inventory](report/final_rebuild_validation.csv) records 219 numerical output comparisons. Online acquisition time depends on WRDS and public services. To acquire the inputs with your own WRDS access and rebuild in one invocation, run `python run_all.py`. After the rebuild, run `python -m pytest -q` from the same environment.

| Command | Inputs and scope |
|---|---|
| `python run_all.py` | Online data acquisition with authorized WRDS access, public auxiliary data, replication and all configured extension stages. |
| `python run_all.py --offline` | Full rebuild beginning with cached WRDS daily contract partitions and metadata, equity indices, raw daily VIX and all 40 CFTC annual CSVs for 1986–2025. |
| `python run_all.py --offline --data-only` | Rebuild the processed inputs from the raw cache. |
| `python run_all.py --offline --results-only` | Reuse processed data, then run replication and every extension. Weekly feedback and IMPACT still need the daily WRDS partitions. |
| `python run_all.py --study h4` | Rebuild original predictive speculation from prepared commodity/CFTC inputs. Other group names appear in `--help`. H5 requires replication factor and test-asset tables. The carry group uses robust diagnostics and replication outputs; the positioning group uses H4 portfolios. |
| `python -m pytest -q` | Construction, timing and archived-result acceptance checks. Use the prepared cache for integration tests. |

Run order and estimator settings are in `configs/final_studies.yaml`; the two original H4 design files are `configs/extension1*.yaml`. Results use `results/replication/` and `results/extension/`. A full rebuild writes into those locations; use a fresh worktree for an independent replication. The optional author overlap benchmark requires the separately supplied author workbook. The BM group rebuilds the commodity variance levels from daily held-contract settlements and reconciles the regression effects against the slide 12 chart inputs.

### Ordered execution and observed runtimes

Run the four entry points from the installed checkout in the order below, or use the single command above. Estimates use output timestamps from the verified offline run. They describe one machine and exclude installation and live downloads.

| Order | Command | Work and approximate time |
|---|---|---|
| 1 | `python scripts/01_get_data.py` | Acquire raw inputs with WRDS access and internet. Skip with a complete authorized raw cache. Live duration unmeasured. |
| 2 | `python scripts/02_build_dataset.py` | Clean and align contracts, build monthly portfolios, prepare CFTC, equity and VIX inputs. About 20 seconds. |
| 3 | `python scripts/03_replicate.py` | Recreate replication tables and figures. About 20 seconds. |
| 4 | `python scripts/04_extend.py` | H4/H5 about 10 seconds combined, rolling SDF about 32 minutes, carry diagnostics about 16 minutes, positioning/BM/HP about 1 minute combined. |
| 5 | `python -m pytest -q` | Verify construction, timing, acquisition error handling and output benchmarks. About 13 seconds in the validated environment. |

The exact downloader is [01_get_data.py](scripts/01_get_data.py), calling [acquire_data](src/project/preparation.py). Futures come from WRDS `tr_ds_fut.wrds_contract_info` and `tr_ds_fut.wrds_fut_contract`. Country indices come from `tr_ds_equities.ds2indexdata` using [equity_map.csv](configs/equity_map.csv). Public inputs are the [Cboe daily VIX CSV](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv) and [CFTC Legacy futures-only data](https://publicreporting.cftc.gov/resource/6dca-aqww.csv). The [annual manifest](report/cftc_snapshot_manifest.csv) gives the exact 1986–2025 queries. Offline inputs use `data/raw/wrds_contracts/`, `data/raw/equity_indices/`, `data/raw/auxiliary/vix.csv` and `data/raw/auxiliary/cftc/YYYY.csv`. The optional author overlap check requires a separately supplied benchmark.

## Team

| Name | UNI |
|---|---|
| Xinyu WU | xw3186 |
| Zhitao QU | zq2272 |
| Anvesha Churi | asc2287 |

## Research design

### Replication

The replication reconstructs factor returns, Table 3 and Figure 2 asset-pricing
results, and the Table 8 relation between Carry and global equity-volatility
innovations. Rank Carry is long the five lowest-slope commodities and short the
five highest-slope commodities.

### Original proposal and subsequent studies

| Family | Matched question and conclusion |
|---|---|
| H4, original | With published-position timing reconstructed, adding speculative participation to the same-date factor forecast failed to improve next-month momentum forecasts. |
| H5, original | Conditional VIX loadings modestly reduced holdout error at the paper endpoint and increased it through 2025. Neither joint constant-loading null was rejected at 5%. |
| Robust SDF, exploratory | Rolling rejection clusters weaken under calibrated inference and diversified test portfolios. Concentration and finite-sample distortion affect interpretation. |
| Carry diagnostics, exploratory | Shrinkage, slope, maturity and seasonal sorts probe selected pricing errors. Matched-date diagnostics give no general improvement in cross-sectional fit. |
| Speculative positioning, exploratory | Winner–loser positioning diverges at formation. Delayed-release and weekly price tests offer little evidence of forecast gains. Four candidate pricing factors were compared against matched three-factor fits. |
| Basis momentum, exploratory | Matched paper-period alpha is 1.33% monthly. The factor loses value with commodity variance shocks; the post-2015 mean is imprecise. |
| Hedging pressure, exploratory | Primary spanning alpha is positive; the fourth-factor GMM loading is insignificant and alternate paper-sample signals give weaker evidence. |

### Robust rolling SDF design

The extension follows one connected sequence:

1. Identify instability with 120- and 180-month rolling GMM J-tests and unknown
   pricing-moment break tests.
2. Locate the rejection source using asset-level moments, leave-asset-out tests,
   and a construction audit of the sign-split backwardation portfolios P1/P2.
3. Diagnose concentration and finite-sample distortion using portfolio HHI,
   matched comparisons, null-imposing block bootstraps, and Monte Carlo size
   calibration.
4. Retain the paper-comparable two-step GMM estimator but use bootstrap-calibrated
   local and simultaneous inference. As a diversified test-asset robustness
   design, replace sign-split P1–P4 with four full-cross-section slope quartiles
   S1–S4 while leaving AVG, CARRY, CMOM, Q1–Q5, and sector portfolios unchanged.
5. Use high/low VIX states as a final robustness check, without adding VIX to the
   SDF or presuming a VIX-dependent mechanism.
6. Compare ordinary HAC weights with diagonal, PCA, and HHI-informed PCA
   covariance shrinkage, including a chronological holdout and paired block
   bootstrap.

## Main findings

The replication matches the paper closely: on the 427-month balanced sample,
the three-factor model has OLS and GLS cross-sectional R-squared values of
91.91% and 98.42%, and Figure 2 annualized MAE is 1.80%.

Conventional rolling inference is much less stable: the original assets reject
in 21/40 ten-year and 15/35 fifteen-year windows. P1/P2 account for most of the
2003–2014 episode. Their construction passes all implementation checks, but
their sign-conditioned cells are often highly concentrated. HHI predicts larger
absolute pricing moments, not persistent signed errors.

The nominal 5% two-step GMM J-test is severely oversized in short samples. A
null-imposing bootstrap reduces original-asset rejection counts to 5/40 and
8/35. With full-slope quartiles, conventional counts are 2/40 and 2/35 and
bootstrap-calibrated counts are 0/40 and 0/35. The diversified design also
preserves the paper-style cross-sectional and time-series conclusions. VIX-state
results are threshold-sensitive for the original assets but uniformly
non-rejecting for the full-slope design.

The extension therefore does not claim that concentration mechanically causes
mispricing or that the original SDF is universally valid. It shows that the
strongest apparent failures are amplified by concentrated test assets and
oversized asymptotic inference.

## Data access

WRDS futures and country equity index snapshots require authorized access. The downloader uses a local libpq password file or prompts interactively. Keep credentials outside the repository. Raw, interim and processed datasets and new generated results are ignored by Git. The branch retains selected derived result tables and figures for review.

## Repository layout

- `configs/`: sample dates, universe mappings, estimation parameters, and seed.
- `data/raw/`: untouched downloads; not committed.
- `data/interim/`: cleaned and aligned inputs, including monthly VIX; not committed.
- `data/processed/`: final analysis-ready panels; not committed.
- `src/project/`: importable acquisition, portfolio, estimation, evaluation, and
  extension code.
- `src/project/extension_analysis/`: ordered stability, mechanism, inference,
  table-robustness, and VIX-state modules.
- `scripts/`: thin entry points for acquisition, dataset construction,
  replication, and extension.
- `notebooks/`: exploration only.
- `results/replication/`: generated paper-replication tables and figures.
- `results/extension/`: generated extension tables and figures, organized by the final studies.
- `processing_exploration/`: ignored diagnostics, superseded experiments, and
  the recoverable legacy output layout.
- `tests/`: timing, construction, regression, and inference sanity checks.
- `report/`: methodology and replication documentation.

## Results map

The [script-to-output index](report/script_results_map.csv) names the entry point, package module and path of each submitted result CSV and figure. The [presentation index](report/deck_results_map.csv) gives the source row, sample, units and rounding for the final deck. See the [acceptance checklist](report/final_acceptance.md) for exceptions.

| Output | Primary result |
|---|---|
| Replication Table 3 | `results/replication/tables/asset_pricing/table3_model_fit_and_tests.csv` |
| Replication Figure 2 | `results/replication/figures/asset_pricing/figure2_realized_vs_fitted.png` |
| Replication Table 8 | `results/replication/tables/equity_volatility/table8_panel_b_cross_sectional_model.csv` |
| Rolling instability | `results/extension/tables/01_instability/rolling_gmm_j_tests.csv` |
| P1/P2 source diagnostic | `results/extension/tables/02_source/p1_p2_exclusion_rolling_summary.csv` |
| HHI mechanism | `results/extension/tables/03_mechanism/hhi_pricing_moment_regressions.csv` |
| J-test size calibration | `results/extension/tables/03_mechanism/null_block_bootstrap_size.csv` |
| Robust simultaneous tests | `results/extension/tables/04_robust_framework/robust_framework_simultaneous_tests.csv` |
| Paper-table robustness | `results/extension/tables/04_robust_framework/table3_model_fit_and_tests.csv` |
| VIX-state robustness | `results/extension/tables/05_vix_robustness/vix_state_j_tests.csv` |
| HHI-informed GMM shrinkage | `results/extension/tables/06_hhi_shrinkage/chronological_holdout.csv` |
| Slope screening | [Diagnostics and comparisons](results/extension/tables/07_slope_screen/) |
| Maturity and seasonal carry (08–11) | [Maturity attribution](results/extension/08_maturity_phase1/) · [Seasonality](results/extension/09_seasonality_phase1/) · [Factorial comparison](results/extension/10_seasonality_factorial/) · [Carry models](results/extension/11_seasonal_carry_models/) |
| H4 predictive speculation | [Baseline and delayed calendars](results/extension/extension1_20261102/) · [Directionality](results/extension/extension1_directionality_20261102/) · [Time stability](results/extension/extension1_time_stability/) |
| Monthly and weekly mechanisms | [Trend chasing](results/extension/extension1_trend_chasing/) · [Monthly contrasts](results/extension/extension1_paper_mechanism/) · [Weekly positioning](results/extension/extension1_weekly_positioning/) · [Weekly price feedback](results/extension/extension1_weekly_price_feedback/) |
| H5 dynamic SDF | [Paper sample](results/extension/dynamic_sdf/paper/) · [Extended sample](results/extension/dynamic_sdf/extended/) |
| Positioning and liquidity factors | [Positioning](results/extension/extension3_positioning_factor/) · [SP](results/extension/extension4_sp_factor/) · [Liquidity](results/extension/extension5_liquidity/) |
| Basis momentum and commodity volatility | [Factor, exposure, prediction and standardized shock effects](results/extension/tables/06_basis_momentum/) |
| Hedging pressure | [HP spanning, model comparisons and prediction](results/extension/tables/06_positioning/) |

See `results/extension/README.md` for the original robust SDF interpretation and
`report/replication_map.csv` for the paper-result mapping.

## Limitations

The reconstruction uses WRDS rather than the authors' CME files. Propane is
unavailable, early country-index coverage is thin, and some exchange-calendar
and global equity-volatility inputs require documented proxies. Rolling windows
overlap heavily, so they are not independent events; the extension addresses
this with full-sequence simultaneous bootstrap statistics. The HHI evidence is
observational and should not be interpreted causally. Full-slope quartiles are
a robustness design, not a literal replacement for the paper's economically
defined sign-split portfolios.
