# Troubleshooting guide — diagnose the actual failure

| Symptom | First investigation | Avoid |
|---|---|---|
| `ModuleNotFoundError` | Check `python -m pip --version` uses the active environment; install `requirements.txt` | Blindly reinstalling every optional GPU SDK |
| Model scores suspiciously well | Check feature timestamps, label construction, duplicated assets and train/test overlap | Declaring 99.9% accuracy proof of readiness |
| High ROC-AUC but too many false alarms | Check prevalence, precision, PR-AUC, alert threshold, false positives per asset-month and calibration | Using accuracy as the sole metric |
| Control chart flags everything | Confirm stable reference subgroup, sampling independence and changed operating conditions | Treating tolerance limits as control limits |
| Cpk changes dramatically | Confirm stable process, compatible units, distribution and within/between sigma estimate | Reporting capability for an unstable process |
| FFT peaks in unexpected locations | Confirm sensor rate, anti-alias filtering, sample clock, units, window, RPM and spectral leakage | Interpreting a single spectral peak as a fault |
| LSTM training loss falls but test metrics collapse | Review grouped time split, sensor normalization fit on training only, imbalance and model capacity | Using randomly overlapped windows in both partitions |
| Vision false positives under new lighting | Lock camera geometry and illumination, validate optics, review domain shift | Claiming a VLM can replace calibrated measurement |
| Forecast error is too good | Rebuild rolling-origin split; check future covariates, lagged targets, and stable item/warehouse IDs | Randomly splitting a time series |
| Optimizer proposes impossible allocation | Print each hard constraint, units, integrality and feasible status; use a tiny hand-checkable case | Asking an LLM to fix infeasible math without constraints |
| Unreliable LLM recommendations | Inspect retrieval permissions, trusted sources, citations and tool authorization | Allowing an agent to execute unrestricted actions |
| CI passes but deployment fails | Compare actual device runtime, model export opset, drivers, data schema, auth and rollback plan | Treating unit tests as end-to-end certification |

## Minimal investigation sequence
1. Reproduce with a small deterministic synthetic input.
2. Print version, units, input shape, and failing assertion.
3. Test a baseline or handwritten expected result.
4. Fix the cause; add a regression test.
5. Only then repeat training or deployment.

For hardware-specific problems, check the deployed device's manufacturer documentation and runtime version. Never issue physical machine commands from these educational examples.

## Volumes 03–05 lab-specific troubleshooting

- [Signal processing](projects/signal_iot/README.md#7-troubleshooting-and-exercises) — Nyquist, order tracking, state, watermark and physical units.
- [Sequence learning](projects/sequence_models/README.md#7-exercises-and-troubleshooting) — leakage, tensor shapes, healthy-only thresholds, rare events.
- [Vision](projects/industrial_vision/README.md#8-troubleshooting-and-exercises) — optical scale, fixture mask, lighting, memory and latency.

## Forecasting

[Volume 06 troubleshooting](projects/forecasting/README.md#9-troubleshooting-and-worked-practice): future-target leakage, zero denominators, SARIMA nonconvergence, column/plan availability, quantile crossing, reconciliation, stockout censoring, and service/cost disagreement. Use version-separated CPU environments; do not silently substitute a different framework.

## Optimization

[Volume 07 failure/recovery and exercises](projects/optimization/systems-design.md#5-failure-modes-and-how-to-recover): infeasible/unbounded models, deadline and gap, bad capacity/units, integer rounding and row audits, schedule overlaps, scenario error, queue variability, stale inputs and idempotent ERP review. Never remove a hard constraint, silently substitute a solver or issue a physical action to make an optimization run appear successful.

## Language and knowledge systems

[Volume 08](projects/generative_ai/README.md#7-deployment-troubleshooting-and-practice) and [incident runbook](projects/generative_ai/systems-design.md#6-exercises-and-common-incident-runbook): verify source/version/scope before ranking, revalidate citations, expire stale actions, isolate permission failures, avoid cross-tenant cache, compare baseline/reranker on same holdout, reject blank images independently of model confidence.

## Robotics and industrial automation

[Volume 09 troubleshooting](projects/robotics/README.md#7-troubleshooting-and-practice), [ROS 2 reference](projects/robotics/ros2-and-deployment.md), [industrial operations](projects/robotics/industrial-safety-and-operations.md): verify frames/timestamp/units/covariance, map and footprint revision, independent route feasibility, sensor/clock/network failures and no-route status. Never bypass protective functions, issue hardware commands or infer field safety from these labs; follow approved qualified site/OEM procedures.

## Data engineering and data products

[Volume 10 incident playbook](projects/data_engineering/operations.md#practical-incident-playbook): check scoped grain, producer identity, event vs availability, one-to-many join, per-asset completeness, source position, watermark/idle partitions, schema version, tombstones, checkpoint compatibility, resource skew and verified restore. Keep invalid/raw data access restricted, stop bad publication, retain approved fresh version or abstain. No real plant access or protective-control changes from labs.

## Inference deployment troubleshooting

[Volume 11 runbook](projects/deployment/operations.md#3-runbook--symptom-to-decision): CPU vs GPU, ONNX compatibility, raw INT8 resolution, CUDA OOM, camera dropout, cold starts, signed artifact rejection and offline expiry. Use matched target data; never weaken security or safety checks to recover inference.

- [Volume 12 runbooks](projects/mlops/systems-design.md#suggested-incident-runbook): drift, delayed labels, stale/revoked artifact, latency, prompt injection and recovery.

- [Volume 13 leadership troubleshooting](projects/principal_engineering/leadership.md#7-common-traps-and-troubleshooting): KPI disputes, adoption, blocked data, vendor and portfolio decisions.

- [Volume 14 shared incident, interface and acceptance guide](projects/capstones/integration-guide.md): late telemetry, invalid frames, infeasibility, authorization, route faults and stale releases.

## Full expanded field reference — Volume 15

[Open runbooks, architectures, searchable catalog, code and templates](projects/field_reference/README.md). From the root: python -m projects.field_reference.search "latency" or python -m projects.field_reference.fault_lab. See [local evidence](reports/volume-15-validation.md).
