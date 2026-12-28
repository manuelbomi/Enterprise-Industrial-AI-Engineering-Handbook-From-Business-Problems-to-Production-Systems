# Volume 14 — Seven capstone validation, December 28, 2026

## Reproducibility and scope

Linux x86_64 CPU, Python 3.12.16; NumPy 2.2.6, SciPy 1.18.1, sklearn 1.10.0, torch 2.16.0+cpu, XGBoost 3.5.0, CatBoost 1.2.10, LightGBM 4.7.0, OpenCV 5.1.0, statsmodels 0.15.0, PyWavelets 1.8.0, cryptography 50.0.0, pytest 9.2.0. Local installed isolated environment. No real data, GPU, external network or paid credentials, equipment, live broker/ERP/MES/CMMS/WMS/ROS/MLflow/cloud service. Actual algorithms and local SQLite state; all observation and cost assumptions synthetic.

```bash
python -m pip install -r requirements-capstones.txt
python -m projects.capstones.run_all --output-dir /tmp/capstone-results
python -m pytest -q tests/test_capstones.py tests/test_principal_engineering.py tests/test_mlops_lifecycle.py tests/test_mlops_expanded.py
python -m compileall -q projects/capstones
```

The default run produced all seven JSON evidence files. Tests: **34 passed** (10 capstone tests plus 13 Volume 13 and 11 Volume 12 tests); no entire cross-volume regression. Existing pytest plugin deprecation and sklearn logistic C parameter future warnings are dependency warnings; the statsmodels SES convergence warning encountered on the first run is now explicitly intercepted and accounted for using a mean fallback. SVGs and local doc links checked.

| Project | Raw evidence | Actual local full module run wall time (seconds) | Pending human-review records |
|---|---|---:|---:|
| Maintenance | [JSON](volume-14/maintenance.json) | 7.893 | 138 |
| Quality | [JSON](volume-14/quality.json) | 4.004 | 47 |
| Inventory | [JSON](volume-14/inventory.json) | 1.718 | 4 |
| Supply chain | [JSON](volume-14/supply_chain.json) | .439 | 20 |
| Lifecycle | [JSON](volume-14/lifecycle.json) | .377 | 10 |
| Warehouse | [JSON](volume-14/warehouse.json) | .746 | 1 |
| Platform | [JSON](volume-14/platform.json) | .458 | 2 |

Actual total 222 pending records and 222 deduplicated identical retries across separate local ledgers, zero external actions. Times include model fit, simulation, imports (depending on prior loaded modules), optimization and SQLite, not endpoint latency, GPU or service SLO.

## Measured synthetic holdout comparison

| Prediction | Independent train/validation/test, seed | Matched baseline proxy cost USD | Alternative costs USD | Key observations |
|---|---|---:|---|---|
| Pump future failure | 300/100/150; 1401–1403 | prior 5,000 | XGB 4,550; LSTM 4,400 | AP .333/.545/.579; LSTM chosen on validation; 138/150 review requests reveal capacity concern; 150 test packets and 150 dedup replays |
| Defect | 320/100/160; 1411–1413 | prior 1,250 | OpenCV/logistic 760; CNN+sensor 120 | AP .219/.809/.981; CNN chosen on validation; artificial lighting shift |
| Supplier late | 800/300/160; 1431–1433, calibration 150/policy validation 150 | prior 9,800 | RF raw 9,800; RF calibrated 9,800 | AP .388/.651/.651; Brier .238/.199/.211 — calibration worsened Brier vs RF raw on shifted test |
| Platform | 800/200/200; 1461–1463 | prior 7,450 | incumbent 7,300; candidate 7,650 | candidate has better Brier but worse proxy cost; scripted activation/rollback is an approval drill, not performance-based promotion |

Cost assumptions differ between tasks; do not compare dollar magnitudes across rows. Precision, recall, ROC-AUC, Brier, prevalence, threshold and counts in raw JSON. Synthetic independent cohorts and heldout shifts, no actual site or asset histories. Training/challenger architectures may use differing features.

## Inventory and supply-chain policy outcomes

ERP panel seed 1421, 96 months, three selected SKUs from five-segment generator; validation origins 48/54/60/66, nonoverlapping heldout origins 84/90. One explicit SES fallback on lumpy SKU origin 84. Compared 24 empirical forecast paths/origin with deterministic trailing-mean baseline, same independent lot/budget/storage audit. Actual realized synthetic bucket proxy costs $3,507 vs $2,887 at origin 84; $2,716 vs $2,813 at origin 90. Fill .870→.908 and .912→.915. Keep both positive and negative outcomes. No sequential receipt timing, actual inventory savings, confidence or real PO.

Supplier policy same 160 heldout orders, 20 max proposals, $4,000 budget: no expedite $94,768 proxy total cost; probability rank $87,594 (18 orders, $3,966 spend, 7 simulated avoided delays); constrained $82,698 (20, $3,956 spend, 8 avoided). These are hypothetical shared potential-outcome draws, e=.6 assumption, not identified real effectiveness. Actual RF calibration did not lower error cost compared with prior; optimization under per-order costs is separate.

## Lifecycle, warehouse and platform

- Lifecycle seeds 1441–1443, 800/200/200 independent cohorts. CatBoost warranty conditional severity median baseline MAE $556.93 vs $279.89; LightGBM resale $11,462.86 vs $2,714.06. Nominal 90% residual intervals observed 81.5% warranty / 90.5% resale on shifted holdout; investigate undercoverage. Tenant-scoped fictional citation returned, unauthorized role and action request abstained.
- Warehouse seed 1451 degraded synthetic 500-step localization trajectory (not grid-mission coupling). Wheel-only position RMSE 14.1100 m; gated EKF .0957 m, ungated .2646 m. Discrete independent fleet shortest routes had one vertex conflict/makespan 6 ticks; prioritized reservations zero conflicts/makespan 8, valid independent audit. Recoverable grid mission reached goal in 81 abstract steps; four injected hazard/communication ticks blocked; closed aisle no goal, one injected fault tick blocked; zero denied advancements. No physical motion, timing, safety certification or ROS integration.
- Platform actual two-partition contract validation and crash/replay (10 deliveries, 4 finalized windows, 2 wrong-scope windows blocked), signed Ed25519 registry v1→v2→rollback v1 generation 3 and separate SQLite restore. Wrong scope/contract/expiry abstained; 160/200 then 200/200 matured synthetic labels. Candidate not automatically promoted on cost. This is a local pipeline, not Kafka/MLflow/KServe deployment.

## Gaps and industrial acceptance

Seven complete **local vertical slices** are not seven fully deployed enterprise applications. Actual Kafka/Flink cluster, full YOLO/U-Net/anomaly runtime, neural forecast→MILP, actual enterprise systems, live LLM, ROS2/Gazebo/Nav2, cluster serving and observability integrations remain target recipes/earlier separate labs, not executed end-to-end here. Most models are in-memory; the platform exercises signed JSON and durable registry, not a universal model artifact pipeline. Representative labeled data, actual intervention capacity/effectiveness, target parity/load, authenticated IAM, qualified independent protective systems, point-in-time integration with real sources, prospective business acceptance, and site recovery still required. See individual project docs. GitHub Actions inactive.
