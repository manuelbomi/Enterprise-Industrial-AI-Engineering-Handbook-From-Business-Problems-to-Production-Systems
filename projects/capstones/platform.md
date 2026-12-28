# Capstone 7 — Enterprise AI platform

**Decision:** Can the platform deliver a reproducible advisory prediction from validated, point-in-time scoped telemetry, with recoverable version and a trustworthy audit trail? This vertical slice integrates prior Volume 10 streaming and Volume 12 signed registry rather than creating a second disconnected notebook.

![Platform data and decision architecture](diagrams/platform.svg)

## Executed system

Run python -m projects.capstones.platform. [Source](platform.py) invokes the real Volume 10 SQLite stream processor with two gateway partitions and versioned telemetry contract. Ten fixture deliveries include delayed, duplicate and conflict-sensitive offset handling; an injected crash before commit rolls back both state and offset. Replay finalizes four windows, preserving scope, event bucket, count and pressure mean bar. A feature adapter selects only division-a, transforms mean/count using fixed normalizations. Other tenant windows are rejected. No actual broker.

Train candidate and incumbent logistic models from separate synthetic independent window cohorts (800/200/200, seeds 1461–1463) with shifted pressure. Constant prevalence baseline and validation cost threshold; test metrics measured on same population. Artifact JSON has only logistic coefficients, intercept and threshold, parity checked against sklearn probabilities (not pickle). Scope and contract bound to signed manifest, independent Ed25519 approver keys, generation and expiry via actual registry. Scripted promote v1→v2 then rollback v1 and restore backup; this is an authorization mechanism drill, not a candidate approved based on business result. Actual candidate can lose to incumbent. Scope/contract mismatch and expired pointer fail closed. Score finalized legitimate windows and queue advisory proposals, not service or equipment commands. Per-site delayed-label metrics show 160/200 outcomes early vs 200/200 later. Temporary DB/keys removed.

## Mathematics and business worksheet

Standardized features are (pressure_bar−125)/20 and (count−3)/2, dimensionless. 145 bar and count 5 → [1,1]. Logistic p=1/(1+exp(−(w·x+b))); p is estimated probability, not control input. Error proxy $50 FP/$500 FN. Service availability = successes / eligible requests, e.g. 999/1000=99.9%; define timeouts and abstentions separately. Model cost, release integrity and latency are independent gates. Track platform TCO, duplicate infrastructure avoided, onboarding time, cost per successful decision, storage/observability and support, not count of models alone.

## Deployment architecture

Read-only gateways → Kafka/Flink/Spark/Delta or managed ingestion → contract registry and bronze/silver/gold curated features → experiment tracking (MLflow) → registry & immutable artifact + policy approval → CPU/GPU/edge/cloud serving (KServe/Triton/FastAPI) → metrics/traces (Prometheus/Grafana/OTel), matured outcomes and governed retraining → explicit rollback/recovery. For small workloads batch SQL/warehouse and a signed artifact may be enough. Databricks/Snowflake and Azure/AWS are viable managed options with actual data rights/tenancy and cost controls. No live vendor/cluster deployment here; earlier volumes include actual local Spark/Flink/ONNX etc. as separately validated labs.

Use least privilege: training/approval/serving identities separated, source ACL, encryption, immutable manifests, signed exact approval, authorization independently checked, non-replayable generation, external audit/revocation authority, protected backups. Do not restore old revocations without reconciliation. Fail on stale contract, invalid integrity, absent scope, expired pointer or data gap; route to manual process/no advisory. Local fixture keys and SQLite are not enterprise IAM/KMS. Site controls remain outside advisory inference. SLO examples: freshness and late limits by source, p95 request <100 ms if required, label maturity and error budget, release expiry; validate target load and outages, no new site targets claimed.

## Practice

Repeat identical offsets (no extra state); inject offset gap/conflict. Try wrong tenant/contract/expiry, then rollback and restore with pinned keys. Compare incumbent/candidate test metrics: good signatures do not prove improved quality. Plan independent promotion and measured target latency using Volume 11/12; monitor drift and deferred labels after approved rollout.

[Evidence](../../reports/volume-14-validation.md) | [Data](../data_engineering/README.md) | [MLOps](../mlops/README.md) | [Return](README.md).
