# Benchmark evidence and reproducibility

**Not all example metrics are benchmarks.** A benchmark compares alternatives under equivalent data splits, hardware, targets and evaluation budgets. The initial synthetic numbers from the V1 repository are recorded in [reports/local-run.txt](reports/local-run.txt); they are educational smoke-run measurements, not predictive performance guarantees.

## Benchmark reporting template

| Field | Fill this in |
|---|---|
| Business decision and horizon | e.g. flag pump failure *before* the next 7 days |
| Data source and permissions | public dataset URL/version or synthetic generation code |
| Observation unit | asset/event/inspection/order rather than repeated rows |
| Dataset size / prevalence | positive events, assets, time spans, missingness |
| Leakage controls | chronology, grouping, purge/embargo length, label availability |
| Baseline | engineering rule or seasonal naïve |
| Algorithms and versions | exact package/environment versions |
| Hyperparameter/tuning budget | same training and tuning constraints |
| Threshold and calibration | calibration method, validation period, costs |
| Metrics | PR-AUC/recall/false alerts per asset-month or MAE/quantile coverage |
| Hardware/latency | CPU/GPU model, RAM, cold/warm inference p50/p95 |
| Robustness tests | unseen assets, domains, missing sensors, drift |
| ROI | prevention effectiveness, operating cost, counterfactual assumptions |
| Evidence | run command, timestamp, raw local log/artifact |

## Reporting language
- Say "simulated on 4,000 independent synthetic rows", not "works in production".
- Say "expected cost under stated assumptions", not "verified savings".
- Compare an LSTM against a feature-engineered boosted-tree baseline; compare neural forecasting against seasonal naïve / ETS and intermittent-demand methods.
- For safety-relevant cases, document explicit safe fallback and independent engineering checks.

## Repeatable commands
`python -m pytest -q`
`python -m labs.structured`
`python -m labs.statistics_signals`
`python -m labs.forecasting`
`python -m labs.optimization`
`python -m labs.industrial_statistics`

This handbook uses local validation only; no active GitHub Actions. See [observed Volumes 01–02 runs](reports/volume-01-02-validation.md) for versioned execution evidence and limitations. Record local commands, environment and raw logs before claiming execution.

[Volumes 03–05 observed evaluation](reports/volume-03-05-validation.md): sensor classification, sequence prediction, healthy-only anomaly, camera geometry and visual inspection. Compare scores only on identical folds; distinguish image-level AP, pixel AP, IoU and box precision/recall.

[Volume 06 observed evaluation](reports/volume-06-validation.md): rolling statistical/ML, same-row library models, marginal/total uncertainty, policy simulation. No field ROI; do not compare differing SKU populations or pick policies on test.

[Volume 07 observed evaluation](reports/volume-07-validation.md): LP vs indivisible lots, solver/oracle agreement, CP-SAT, independently audited VRP heuristic, expected/robust/CVaR inventory with fresh paths, paired SimPy replications and offline MPC. Report feasibility/status/bounds, compare matched policies and cost assumptions, not hypothetical provider rankings or real business savings.

[Volume 08 observed evaluation](reports/volume-08-validation.md): matched holdout retrieval, deterministic citation/abstention, scratch BERT contrastive, Llama full SFT/LoRA, ViT closed-answer IID and shift/blank-image cases, 4/8-bit numerical agreement, bounded tool and service tests. Negative model results retained; no foundation-model or vendor quality comparison.

[Volume 09 observed evaluation](reports/volume-09-validation.md): matched synthetic localization and tracking fault regimes, known-pose occupancy, particle and graph errors incl. false loops, route/assignment audits, P/PID/MPC, passive MuJoCo, rosbag contracts and abstract fault mission. No real sensor, ROS runtime, field latency, protective function or site acceptance claim.

[Volume 10 observed data engineering](reports/volume-10-validation.md): dual event/availability cutoff oracle, contract disposition and lineage, replay/tombstones, real local Parquet predicate/pruning comparisons, Spark/Flink, Delta/Iceberg, edge ACK and backup/restore. Candidate compressed metadata bytes are not actual I/O or billed bytes; distinguish local recovery drill from site RPO/RTO.

[Volume 11 locally observed deployment](reports/volume-11-validation.md): matched CPU PyTorch/ONNX/ORT/OpenVINO/LiteRT holdout, raw vs normalized INT8, bytes, parity and decision flips, warm batch timings, actual CPU matrix/camera lab, hypothetical queue simulation and signed ASGI checks. No GPU or field performance claim.

[Volume 12 locally observed lifecycle](reports/volume-12-validation.md): synthetic matched holdout, lagged label completeness, cost, local JSON inference timing, signed release recovery and fixture-based LLM checks. Not a field ROI/SLO or LLM benchmark.

[Volume 13 local decision packet](reports/volume-13-validation.md): deterministic illustrative cash flows, 2,000 scenario draws, exact feasible portfolio enumeration, comparable TCO and gated scorecard, 12 synthetic randomized matched pairs with exact test and bootstrap. Not real company savings or field evidence.

[Volume 14 capstone evidence](reports/volume-14-validation.md): seven executed local slices; matched holdout and scenario costs, interval undercoverage, exact feasible policy audit, grid fault/replay and signed registry; no external service or industrial savings claim.

## Volume 15 incident evidence

[Local validation](reports/volume-15-validation.md) compares explicitly expected vs actual outcomes for synthetic fault fixtures. Counts are test outcomes, not field detection rates. Timing is local wall time only.
