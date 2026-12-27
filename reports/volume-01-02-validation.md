# Volumes 01–02: observed local validation

**Run date: 2026-12-27.** CPU-only local executor, Intel Xeon Platinum 8573C (9 visible CPUs; model threads capped at 2), Python 3.12.16. Installed NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.8.0, XGBoost 3.5.0, CatBoost 1.2.10, LightGBM 4.7.0, statsmodels 0.15.0, pytest 9.2.0. No GPU inference or paid cloud. Package versions describe this run, not a universal compatibility lock.

All datasets are **synthetic**, not actual industrial data. Seeds are fixed in each source (42 for the new case generators; introductory lab has its own seeds). Metrics and timings are measurements of these runs only. Timing is model fitting, not end-to-end latency; device-specific latency and memory benchmarks remain unmeasured. No realized value or production safety claim.

## Commands

From repository root with dependencies installed:

~~~bash
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
python -m labs.industrial_statistics
python -m labs.advanced_industrial_statistics
python -m labs.structured_study
for case in pump_failure warranty_cost supplier_delay resale_value purchase_propensity scrap_risk; do
  python -m projects.structured_ml.$case.run
done
python -m projects.structured_ml.scrap_risk.batch_inference
python -m pytest -q
~~~

**Observed tests:** 26 passed, one unrelated pytest plugin deprecation warning (anyio); no failed tests. The test suite exercises numeric calculations, fold separation, input validation, threshold/no-action policies, interval expansion and synthetic data reproducibility. The actual experiment commands above were also executed; tests alone do not imply training/serving validity.

## Volume 01 results

| Lab | Observed result |
|---|---|
| Introductory quality | Cp 1.70, Cpk 1.67; two out-of-control positions |
| Crossed gauge R&R | 14.69% study variation on 12×3×3 synthetic readings |
| Blocked factorial | A×B effect +1.037, 95% CI [0.843, 1.230] (8 shifts × 4 conditions) |
| Bayesian defect estimate | Posterior mean 1.78%; 95% credible interval [0.77%, 3.19%] |
| Censored Weibull | 331 events and 269 censored; shape 1.906, scale 5141 h |
| Energy estimation | Holdout MAE 12.38 kWh versus mean baseline 79.38 kWh (220/80 shifts) |

See [advanced output](volume-01-02/advanced_stats.json) and [introductory output](volume-01-02/intro_stats.txt).

## Volume 02 classification comparisons

AP = average precision, Brier = mean squared probability error. For pump, Brier is raw; for the remaining three cases, the primary and logistic model use calibration on a dedicated fold. Prior remains the training prevalence. Precision and recall follow a policy selected on validation only. Raw and calibrated Brier plus bin counts are in the JSON outputs.

| Case | Fold sizes | Test prevalence | Model | AP | ROC-AUC | Brier | Precision | Recall |
|---|---|---:|---|---:|---:|---:|---:|---:|
| [pump_failure](volume-01-02/pump_failure.json) | 7378 / 655 / 655 | 0.056 | prior | 0.056 | 0.500 | 0.053 | 0.056 | 1.000 |
| [pump_failure](volume-01-02/pump_failure.json) | 7378 / 655 / 655 | 0.056 | logistic | 0.419 | 0.935 | 0.044 | 0.098 | 1.000 |
| [pump_failure](volume-01-02/pump_failure.json) | 7378 / 655 / 655 | 0.056 | xgboost | 0.329 | 0.919 | 0.046 | 0.098 | 1.000 |
| [supplier_delay](volume-01-02/supplier_delay.json) | 2875 / 577 / 532 / 1274 | 0.227 | training_prior | 0.227 | 0.500 | 0.179 | 0.000 | 0.000 |
| [supplier_delay](volume-01-02/supplier_delay.json) | 2875 / 577 / 532 / 1274 | 0.227 | logistic_baseline | 0.426 | 0.706 | 0.161 | 0.348 | 0.668 |
| [supplier_delay](volume-01-02/supplier_delay.json) | 2875 / 577 / 532 / 1274 | 0.227 | primary | 0.522 | 0.739 | 0.147 | 0.451 | 0.599 |
| [purchase_propensity](volume-01-02/purchase_propensity.json) | 3024 / 710 / 685 / 1274 | 0.214 | training_prior | 0.214 | 0.500 | 0.168 | 0.214 | 1.000 |
| [purchase_propensity](volume-01-02/purchase_propensity.json) | 3024 / 710 / 685 / 1274 | 0.214 | logistic_baseline | 0.495 | 0.771 | 0.139 | 0.354 | 0.772 |
| [purchase_propensity](volume-01-02/purchase_propensity.json) | 3024 / 710 / 685 / 1274 | 0.214 | primary | 0.495 | 0.771 | 0.139 | 0.354 | 0.772 |
| [scrap_risk](volume-01-02/scrap_risk.json) | 3126 / 898 / 919 / 1365 | 0.275 | training_prior | 0.275 | 0.500 | 0.200 | 0.275 | 1.000 |
| [scrap_risk](volume-01-02/scrap_risk.json) | 3126 / 898 / 919 / 1365 | 0.275 | logistic_baseline | 0.417 | 0.667 | 0.187 | 0.341 | 0.843 |
| [scrap_risk](volume-01-02/scrap_risk.json) | 3126 / 898 / 919 / 1365 | 0.275 | primary | 0.544 | 0.733 | 0.169 | 0.374 | 0.809 |

Pump uses 120 simulated assets × 180 days (before exclusions), with disjoint assets and times plus seven-day purge. The other three each generate 6,500 snapshots over 720 artificial days, with train/calibration/policy/test gaps of 45, 30 and 7 days respectively. The synthetic prior and candidate models share the same evaluation folds within each case. The pump logistic baseline achieved higher AP than XGBoost. The two purchase logistic variants were virtually indistinguishable; the simpler choice is credible. The supplier tuned minimum leaf size only in an inner training fold. Calibration did not uniformly improve Brier, a useful caution about uncertainty and drift.

## Regression and uncertainty

| Case | Baseline | Candidate | Observed test MAE |
|---|---:|---|---:|
| [Resale](volume-01-02/resale_value.json) | $19,155.55 | median | $19,155.55 |
| [Resale](volume-01-02/resale_value.json) | $19,155.55 | ridge | $6,652.74 |
| [Resale](volume-01-02/resale_value.json) | $19,155.55 | primary | $3,602.79 |
| [Warranty](volume-01-02/warranty_cost.json) | $1,124.37 | CatBoost median | $427.35 |
| Warranty | $1,124.37 | CatBoost mean | $426.41 |

Warranty: 6,000 independent artificial claims split 4,200/900/900; 80% target interval test coverage 81.9%, width $1,503.96, no quantile crossing on this run. Conformal expansion was zero on this specific calibration set, not proof of future coverage. Coverage varies by component. Resale: 6,500 generated appraisals, 2895 train and 1257 test, time gap 45 days. See the JSON outputs for bias and segment errors.

## Local deployment-check result

The [scrap artifact hand-off](volume-01-02/batch_inference.json) serialized an XGBoost native JSON artifact, checked SHA-256 and schema, reloaded it and scored 10 held-out rows: maximum raw probability round-trip error = 0.0. This is a local trusted-artifact demonstration, not an authenticated service or calibrated policy. No model artifact is committed.

The [earlier shared six-case comparison](volume-01-02/shared-synthetic-comparison.txt) also ran successfully. The outputs include elapsed fit seconds, not appliance latency. Retain the original [V1 report](local-run.txt).

## Explicit limitations and future acceptance

- Synthetic examples simplify process, labels and economics; no field accuracy or business savings.
- Expediting, inspections and outreach use assumed effectiveness, not measured causal uplift. Pump row-level value duplicates overlapping failure horizons; event/work-order economics are not implemented.
- Pump has no separate calibration set; warranty exchangeability is intentional for the simulation, not assumed for real claim inflation. Later model drift, rare-event calibration, label maturity and new asset/vendor grouping need representative real data.
- Global hyperparameter tuning, authenticated API/container, registry promotion, drift/rollback and CPU/GPU latency benchmarks belong to subsequent expansion. No Actions workflow triggered or needed.
