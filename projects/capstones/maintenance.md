# Capstone 1 — Industrial predictive maintenance

**Decision:** Which hydraulic pump/rotating asset should a maintenance planner inspect in the next seven days? Unnecessary inspection consumes labor; missed failure may cause avoidable downtime. Begin with age/rule-based inspection and a simple prevalence predictor, not an LLM.

![Maintenance data and decision architecture](diagrams/maintenance.svg)

## Walk through the executed system

Run python -m projects.capstones.maintenance. The [source](maintenance.py) uses seeds 1401/1402/1403, independent simulated asset episodes (300 train, 100 validation, 150 shifted test). Each episode supplies 12 ordered pressure readings in bar and temperature in °C, plus a 256-sample uniformly sampled acceleration trace at 2,048 Hz (m/s²). A latent degradation driver affects observations and a sampled future seven-day label; it is not a model feature. Models never see test labels before policy selection. The acquisition time is a synthetic window-end day; real feature pipelines need calibrated sensors, timestamps, asset IDs, interventions and event-level failure definitions.

For test inference actual SQLite packet ingestion records a scoped asset/window ID, payload and availability. Identical replays are no-ops; conflicts, cross-scope requests or unavailable data at the cutoff fail closed. The tabular builder reuses Volume 03 DC-removed RMS, crest factor, kurtosis, PSD band power and wavelet detail; pressure mean/change and temperature mean complete the vector. Invalid pressure/flat signal is rejected. Compare XGBoost (45 trees), PyTorch LSTM (12 hidden units on pressure/temp sequence) and train prevalence. They use different sensor information, so not a controlled architecture-only comparison. Freeze thresholds and model choice on validation cost, evaluate both on holdout. The ledger writes maintenance-review proposals only. Metrics include recall, precision, AP, ROC AUC, Brier and FP/FN cost.

## Math and business worksheet

RMS of n DC-removed acceleration samples a_i is sqrt(Σa_i²/n) in m/s². Example [-2,2] gives 2 m/s². PSD integrates power over frequency band (m/s²)². Nyquist at 2,048 Hz sampling is 1,024 Hz; validate anti-aliasing and order tracking in field use. LSTM handles temporal dependence; boosted trees handle engineered interactions. Probability thresholds aren't physical control limits.

Illustrative error cost = $50×false-positive reviews + $500×missed failures; actual preventive action cost also includes correct inspections, parts, technician hours and causal effectiveness. Ten false positives and two misses cost $1,500. With capacity 30 inspections/week, a policy proposing 138 inspections needs optimization/narrower cohort, not draining the queue. Convert avoided failure claims into approved net cash only after prospective intervention evidence (Volume 13). Synthetic review count warns about capacity assumptions.

## Deployment and alternatives

Approved read-only sensor gateway → MQTT/Kafka → Flink/Spark event-time processing → point-in-time feature table → XGBoost/LSTM experiments in MLflow → signed artifacts → batch/edge/stream serving → human CMMS review. Integrate Volume 10 transactional windows/reconciliation and Volume 12 registry. Models here are in-memory, not signed artifacts; platform capstone separately exercises signed release. Benchmark edge CPU/GPU, compare FFT thresholds, Weibull survival, healthy-only AE, rules and vendor condition monitoring. Real Kafka/Flink/MLflow/CMMS integration is a target recipe, not default execution.

Illustrative SLO: agreed feature freshness <5 s online or daily batch cutoff; ≥99% expected data completeness, p95 inference <100 ms. Not measured site commitments. Monitor units/dropouts, PSI, matured labels, calibration, review backlog and action rate. Missing/stale packet → no new alert from invalid data; normal inspection still applies. Never modify protective controls based on failure probability.

## Practice

Change FP/FN costs using validation threshold selection; assess review capacity and event recall. Try a flat trace, conflicting packet or unavailable timestamp: tests reject instead of scoring. For drift check calibration/units/load before retraining. Benchmark bounded intervention using [Volume 07](../optimization/README.md); score is not causal benefit.

[Evidence](../../reports/volume-14-validation.md) | [Signals](../signal_iot/README.md) | [Sequences](../sequence_models/README.md) | [Return](README.md).
