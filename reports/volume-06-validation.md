# Volume 06 — local execution evidence

**Run date (US Eastern): 2026-12-27.** Synthetic monthly manufacturer/aftermarket panel: 15 SKUs, 96 periods, 1,440 rows, seed 42. CPU Intel Xeon Platinum 8573C, 9 visible CPUs, BLAS/model thread cap 2 (three optional framework jobs ran concurrently, so wall times are indicative, not isolated latency benchmarks). Python 3.12.16. Core: NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.8.0, statsmodels 0.15.0, XGBoost 3.5.0, pytest 9.2.0. Optional isolated CPU stack versions in [requirements-forecasting.txt](../requirements-forecasting.txt): NumPy 2.2.6, pandas 2.3.3, StatsForecast 2.1.1, Prophet 1.6.0, Darts 0.48.1, NeuralForecast 3.4.1, GluonTS 0.17.0, PyTorch Forecasting 1.8.0, Lightning 2.6.6 and PyTorch 2.16.0+cpu. No paid service, GPU, Actions, external dataset or pretrained weights.

**47 tests passed**, nine new tests; one unrelated anyio pytest plugin deprecation warning. Six optional framework commands completed exit 0. Lightning emitted low-worker, missing validation dataloader (fixed budget training), hyperparameter and LeafSpec deprecation messages; GluonTS emitted JSON/indexing compatibility warnings; Prophet noted optional plotly absent (interactive plotting not used). These are not deployment performance tests. Neural training budgets deliberately short; only training data is used for fixed budget or training-loss checkpoint. No hyperparameters selected using test data.

## Reproduce
Run the commands in the [Volume 06 guide](../projects/forecasting/README.md#run-actual-frameworks-and-all-core-experiments), using core and isolated optional environments. From root:
~~~bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
python -m projects.forecasting.evaluation
python -m projects.forecasting.global_ml
python -m projects.forecasting.probabilistic
python -m projects.forecasting.inventory
python -m projects.forecasting.visual_examples --output outputs/forecast-diagnostics.svg
python -m pytest -q
~~~
For optional libraries, activate the forecast environment before running each subcommand of projects.forecasting.library_benchmarks.

## 1. Point forecasts — four nonoverlapping test horizons
Origins 48,54,60,66 validation and 72,78,84,90 test, six months each. 360 observed SKU-month test targets, total 6,333 units. Local method selected on validation MAE by segment, not test. Fit times are combined measured fitting/prediction time where stated, not end-to-end SLA.

| Method / policy | MAE (units/month) | RMSE | WAPE | Average bias units | MASE |
|---|---:|---:|---:|---:|---:|
| Seasonal naïve | 4.719 | 7.463 | 26.83% | −0.808 | .952 |
| Segment-selected statistical | 3.821 | 5.941 | 21.72% | −0.183 | .796 |
| Global direct XGBoost | 4.042 | 6.354 | 22.98% | −0.921 | .802 |

Statistical fit sum 8.74 s; global XGB model fit sum 0.71 s (excludes features and inference; not a fair latency comparison). All statistical candidate fits completed, zero logged fallbacks. Segment choices: declining naïve, dense damped Holt, intermittent SBA, lumpy naïve, seasonal Holt-Winters. No need to use deep learning for every SKU. Portfolio WAPE bottom-up sums: global XGB 9.10%, seasonal naïve 8.95% (24 portfolio-month aggregates). Segment-specific errors and fallback records in raw JSON.

## 2. Probabilistic predictions
800 trajectories each, same four test origins. 72 monthly observations and 12 six-month aggregated totals per segment. Central 80% interval empirical coverage/mean width (units) and CRPS per monthly observation.

| Segment | Monthly coverage | Width | CRPS | Six-month total coverage |
|---|---:|---:|---:|---:|
| Declining | 91.67% | 3.31 | .777 | 83.33% |
| Dense | 70.83% | 17.83 | 4.958 | 66.67% |
| Intermittent | 90.28% | 5.49 | 1.204 | 66.67% |
| Lumpy | 88.89% | 6.79 | 1.676 | 75.00% |
| Seasonal | 75.00% | 25.37 | 6.118 | 75.00% |

Sparse discrete zeros can give intervals higher coverage; undercoverage of cumulative demand is important. With only 12 totals per segment, uncertainty in empirical coverage is substantial. Do not assert calibrated intervals. CRPS depends on scale; compare methods on the same rows. Raw JSON includes pinball, aggregate CRPS and widths.

## 3. Optional real forecasting libraries — two fixed test origins (84,90)
Each target has six months. Dense/seasonal = 72 rows, sparse = 108, full panel = 180. Same-row seasonal-naïve comparators prevent selecting by differing mixes. NHITS uses 60 optimizer steps, DeepAR and TFT three short CPU epochs; not tuned or comparable across different data.

| Actual model/library | Rows | MAE | Same-row naïve MAE | WAPE |
|---|---:|---:|---:|---:|
| AutoETS / StatsForecast | 72 | 6.432 | 8.514 | 15.03% |
| CrostonClassic / StatsForecast | 108 | 2.341 | 2.463 | 181.91% |
| CrostonSBA / StatsForecast | 108 | 2.285 | 2.463 | 177.51% |
| TSB / StatsForecast | 108 | 2.078 | 2.463 | 161.44% |
| Prophet | 72 | 5.925 | 8.514 | 13.85% |
| Darts ETS | 72 | 6.033 | 8.514 | 14.10% |
| N-HiTS / NeuralForecast | 180 | 6.169 | 4.883 | 34.49% |
| DeepAR NB / GluonTS | 180 | 5.696 | 4.883 | 31.85% |
| TFT / PyTorch Forecasting | 180 | 5.321 | 4.883 | 29.75% |

WAPE >100% means total absolute error exceeded actual demand; sparse observations make this possible. The neural demos underperform simple naïve on point MAE here; point summaries mix median vs mean objectives, so do not conclude algorithm superiority. DeepAR's P10–P90 empirical coverage 92.78%, mean width 34.99 units, CRPS 5.931; TFT coverage 83.89%, width 15.40, zero post-nonnegative-clipping quantile crossings in both. TFT median score is not directly the same decision objective as DeepAR's sample mean. No CRPS for TFT marginal quantiles without a full predictive distribution. For both TFT folds, changing decoder placeholder target from 0 to 999 produced identical results. Measured fit/predict wall seconds (including imports inside functions): StatsForecast 2.02, Prophet 4.03, Darts 1.27, N-HiTS 6.13, DeepAR 5.75, TFT 7.74. Do not extrapolate to a production workload.

## 4. Replenishment simulation
Validation months 60–71 selected quantile 0.85 on modeled cost; test months 72–95, 360 SKU-months. Identical initial inventory per SKU across policies, fixed deterministic two-month lead and no backorders. Costs: $2 ending unit/month, $40 per unmet unit, $12 per order. The 0.95 quantile is not retrospectively selected even though it had lower test cost.

| Test policy | Fill rate | Units unmet | Ending on-hand | Ending pipeline | Scenario cost $ |
|---|---:|---:|---:|---:|---:|
| Trailing mean | 87.97% | 762 | 118 | 436 | 38,336 |
| q70 | 93.94% | 384 | 143 | 524 | 24,924 |
| q85 (validation-selected) | 96.49% | 222 | 196 | 532 | 20,978 |
| q95 | 98.37% | 103 | 308 | 517 | 19,578 |

Difference $17,358 over 24 months under specified assumptions, not verified savings. Finite horizon/pipeline valuation, carrying cost and lost margin proxies, initial conditions, no capital/MOQ/capacity/variable lead-time or censoring limit the conclusion. Test selection prohibited. Run multi-period and lead-time sensitivity in Volume 07 and in a real pilot before procurement.

## Raw evidence
[Point](volume-06/point.json), [Global ML](volume-06/global_ml.json), [Probabilistic](volume-06/probabilistic.json), [Inventory](volume-06/inventory.json), [StatsForecast](volume-06/statsforecast.json), [Prophet](volume-06/prophet.json), [Darts](volume-06/darts.json), [N-HiTS](volume-06/nhits.json), [DeepAR](volume-06/deepar.json), [TFT](volume-06/tft.json). The generated diagnostic SVG derives from simulation; no company measurements. Versions/run times are a reproducibility snapshot, not a future compatibility guarantee. No claims of cross-platform deployment or real ERP integration.
