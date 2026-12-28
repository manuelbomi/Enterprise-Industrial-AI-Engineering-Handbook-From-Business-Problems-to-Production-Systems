# Shared architecture, security and acceptance

These capstones are small, runnable vertical slices. They connect actual inputs, decisions, metrics and local review ledgers; they deliberately avoid installing or deploying dozens of infrastructure products. Use the detailed earlier volumes to replace boundaries with approved production components.

## 1. Interfaces and state

| Boundary | Required production contract | Local evidence |
|---|---|---|
| Source → data | tenant/site/asset/record ID, schema/version, acquisition and receipt clocks, units, rights, quality, immutable lineage | maintenance inbox timestamps/replays; platform validated telemetry/transactional windows; other synthetic generators and type checks |
| Data → model | cutoff, feature schema, ordered fields, preprocessing, version, label horizon | explicit independent cohorts, rolling forecast origins, prior feature modules |
| Prediction → decision | model ID/digest, score and calibration, policy version, budget/capacity, uncertainty, owner and expiry | validation threshold; constrained optimization; separate signed platform artifact |
| Decision → review | immutable scoped idempotency key, evidence digests, state, action semantics, authorization | actual local SQLite PENDING_HUMAN_REVIEW and retry; no write to business systems |
| Review → execution | independent authenticated decision authority, transactional gateway, current approved workflow, rejection/fallback | not implemented; no external actions |
| Feedback → monitoring | actual event, availability and horizon, retrospective cost, operator adoption, quality/safety | heldout labels, platform maturity; no real causal benefits |

Use transaction and outbox patterns to publish once per immutable business event; deduplicate downstream at the approved transactional sink. A local uniqueness constraint alone is not distributed exactly-once execution. An event replay with different model/payload requires reconciliation or a new reviewed event revision; never silently overwrite. Trusted scope in these demos comes from fixture configuration; production identity from authenticated service—not a request field or LLM. Never put customer or proprietary data/raw prompts in metrics.

## 2. Framework crosswalk (default vs target)

| Capstone | Executed here | Target/extension (unexecuted here) |
|---|---|---|
| Maintenance | SQLite window inbox, SciPy/FFT/PyWavelets, XGBoost, PyTorch LSTM | Kafka/MQTT/Flink, actual sensors, MLflow, CMMS, ONNX/TensorRT |
| Quality | OpenCV, PyTorch CNN, logistic fusion | YOLO/RT-DETR/U-Net/PatchCore/EfficientAD, DeepStream/TensorRT, camera rig/MES |
| Inventory | statistical forecast family, residual/hurdle paths, SciPy MILP | neural forecasting/variable lead, multiechelon, ERP transaction |
| Supply chain | RF + logistic calibration, SciPy MILP | live supplier/ERP, scenario/survival, ERP expedition workflow |
| Lifecycle | CatBoost, LightGBM, scoped hybrid citation extraction | real manuals and LLM/VLM, vector DB, managed search, authenticated claim system |
| Warehouse | fleet reservations, EKF benchmark, mapping/planning, fault latch | ROS 2/Gazebo/Nav2, real sensor drivers and physical qualified safety |
| Platform | contract, transactional stream, SQLite, Ed25519 registry, local JSON inference and monitoring | Kafka/Flink cluster, MLflow, KServe/Triton, Prometheus/Grafana/OTel, managed warehouse/cloud |

Technology names in target column are design options, not claims of execution. Before version-sensitive implementation read official docs and approved versions. Earlier chapters provide additional actual framework trials. Reuse rather than copy duplicate implementations.

## 3. Engineering acceptance before any real deployment

- Sponsor and actor, baseline, meaningful operational KPI and approved cost/causal assumptions; review capacity.
- Data authorization and privacy, quality/measurement system, timestamp and site coverage, comparable independent holdout, baseline, calibration and guardrails.
- Model/optimization artifact version, approved dependencies, vulnerability/license review, SBOM/provenance/signature, immutable config, independent release authority.
- Target runtime parity and resource/load tests, latency error budget, fallback, human workflow, authorization, resilience, rollback, backup restore and revocation freshness.
- OT/IT boundaries, approved read-only acquisition, restricted connectivity and independent qualified protection. A successful software test isn't site safety acceptance.
- Actual owner, on-call and incident escalation, approved acceptance and training/operating procedures. Document retention, monitoring, cost, change and decommissioning.

Use NIST AI RMF, NIST SP 800-82 OT security and SSDF as standards-informed starting points (see [Volume 12 governance](../mlops/governance.md)); actual applicable editions, regulations, site risk review and standards compliance require authorized specialists. No claims of certification here.

## 4. SLOs, errors and on-call runbook

| Incident | Detect | Containment | Recovery review |
|---|---|---|---|
| late/conflicting telemetry | event/receipt gap, duplicate conflict | reject/quarantine, ordinary inspection remains | reconcile source and replay at correct cutoff |
| camera quality/shift | shape, calibration, blur, defect rate | manual inspection/hold approved by site | target acceptance; no raw model reject |
| ERP history gaps / MILP infeasible | contract, solver status, feasibility | no new proposal | planner and data owner reconcile constraints |
| cost calibration or interval drift | matured labels, error cost, slice coverage | hold/return to compatible baseline | candidate revalidation; independent approval |
| unknown or unauthorized knowledge | ACL/citation validation | abstain, approved manual search | source/rights fix and golden regression |
| route/protective/communication fault | independent signals and route revision | deny abstract progression; actual protective controls independent | qualified site response; verify before reset |
| revoked/expired/incorrect release | signature, contract, scope, generation | fail closed; no unsafe rollback | authoritative revocation + verified eligible replacement |

Set actual SLO targets with operations (freshness, uptime, queue wait, latency, label coverage), not generic values. Record request counts, outcome denominators, p95/p99, invalids, abstentions, model/policy versions, alert and action capacity. Local timings include fit/framework import in run_all, not serving load/response deadlines. A cloud or GPU deployment is never required just because it is fashionable. Review outcomes with finance; do not assert ROI from offline error reduction. See [Volume 13 economics](../principal_engineering/economics.md) and [Volume 12 operations](../mlops/systems-design.md).

## 5. Deployment and acceptance test plan

Use a test bench or synthetic fixture, then authorized representative data, target-device load, outage/replay drills and approved site integration. Keep traditional safe procedures intact. Vendor evaluation must compare the same use case and baseline with gates and TCO. Development tests local; never put workflow examples inside .github/workflows for this handbook. Default no external credential, paid service or physical action.

[Return](README.md).
