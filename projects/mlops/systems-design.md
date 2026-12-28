# Deployment architecture, rollout and runbooks

## End-to-end architecture

![Release path and fallback](release.svg)

Separate the data plane (sensor ingestion, features and inference) from the release control plane (training, evaluation, artifact signing, policy approval and rollout). The approval plane must not share the inference service's permission to update its own release. Persist exact code commit, environment digest, data snapshot/feature query and timestamp, model digest, signature, input/output contract, evaluation set and threshold.

| Deployment | Recommended architecture | Failure and fallback |
|---|---|---|
| Pump failure advisory | Read-only edge gateway → broker → point-in-time windows → XGBoost/LSTM batch or stream scoring → CMMS review | stale/missing telemetry → abstain and standard inspection; never override protective PLC |
| Visual QA | Cameras → acquisition and calibration → local ONNX/TensorRT/OpenVINO → quality review/MES | missing frame, camera drift, wrong SKU → hold/review under independently validated line policy |
| Inventory | daily ERP snapshot → forecast → MILP → planner approves purchase | incomplete ERP, infeasible optimization → last approved plan or manual planning |
| Warranty | secure warehouse → scheduled CatBoost scoring → analyst queue | contract mismatch → no automated decision, analyst review |
| Technician assistant | identity → ACL-filtered retrieval → prompt/model → citation verification → human approval/tool gateway | no authorized evidence, timeout, injection → abstain; no machine commands |

Edge gateways keep an approved, time-limited artifact and preprocessor, trust roots and revocation freshness policy. Disconnected sites must not silently extend expiry; independent safe operating procedures remain available. Batch jobs resolve model version once per job, log it for reproducibility and publish only complete output. Streaming systems use event IDs and idempotent sinks; preserve labels and version across replay. Cloud serving should have scoped identities, private endpoints, quotas and tenant isolation. A registry alias is not an atomic multi-site deployment.

## Deployment strategies

- **Shadow:** candidate gets identical eligible inputs, never controls the response. Record pairs with same ID, model version and feature digest; budget compute and restrict sensitive payloads. For delayed labels wait for comparable maturity. Beware feedback: the champion's intervention could alter observed outcomes.
- **Canary:** choose stable asset/site cohorts rather than splitting successive requests from one machine. Sample by regime and predefine exposure, stop rules, minimum labels, capacity and owner. The code hashes scope and asset to a deterministic bucket; it is not a randomized causal experiment or a proxy for exposure under correlated assets. Start with advisory-only and no safety changes.
- **Blue/green:** run two independently health-checked stacks, switch routing after authorized readiness; keep previous model and compatible feature contract. Requires duplicate capacity; verify DB migrations and reverse compatibility, not just image rollback.
- **Champion/challenger:** compare same-row costs/calibration and uncertainty by site, then request authorization. A challenger with lower aggregate cost but unacceptable site performance remains blocked. Retraining can be scheduled, drift-triggered or manually requested; candidate creation is separate from signing and promotion.
- **GitOps:** commit desired immutable deployment state (digest, contract, policy version, rollback reference) to a restricted deployment repo; reconcile using Argo CD or Flux. Make rollout and rollback explicit audited transactions, avoid conflicting controllers and automatic self-heal undoing an emergency rollback.

## Suggested incident runbook

| Symptom | Diagnosis | Containment | Recovery/evidence |
|---|---|---|---|
| PSI rises suddenly | Compare sensor units, missingness, firmware and seasonal cohorts | freeze changes; quarantine invalid contract | repair ingestion, replay, compare stable reference and mature outcomes |
| Model cost or recall degrades | matched mature labels, policy changes and calibration | hold candidate; return to last approved compatible advisory | retrain from approved snapshot, independent test and new authorization |
| p95 or errors breach | queue depth, saturation, timeout, upstream outage | stop expansion, shed load or abstain | test capacity and fallback, audit SLO window |
| Invalid artifact, expired or revoked | trust root, manifest digest, clock and provenance | deny activation, no unsafe fallback | security incident, isolate, reissue approved artifact |
| Missing labels | work order delays, source lag, selection bias | stop outcome-based promotion | reconcile labels with available timestamps, recalculate coverage |
| Prompt injection or leakage | ACLs, retrieved content, tool call, audit | disable unsafe tool route, revoke credentials if applicable | security investigation, replay redacted fixtures, reapproval |

Severity and escalation ownership must be set by the organization: model owner, business decision owner, site operations, OT security and incident command. In a safety-related event, site emergency procedures and qualified safety controls take priority. Do not use AI output as authority for protective actuation.

## Disaster recovery exercise

RPO: tolerated data loss, measured against committed events and last backup; RTO: tolerated elapsed recovery time. Inventory metadata, immutable artifacts, data contracts, key custody, feature versions and serving configuration. Back up SQLite atomically, then restore to a new isolated file, reopen using independently pinned public keys and resolve the known active version. The lab performs this restore; it does not exercise regional failover or certify RPO/RTO. Production drills must simulate unavailable dependencies, backup corruption, restored stale revocations, key rotation, health checks and approval of the recovered generation. A stale backup must not resurrect a revoked release: reconcile with an independent authoritative revocation/audit ledger before serving. Record elapsed recovery, verified loss, owner and exceptions.

## SLO and observability

Monitor per model version and bounded approved site labels, with separate alerting on invalid inputs, coverage, error rates and fallback. Watch model freshness and policy decisions, not just CPU. Use structured logs and trace IDs linking ingestion, feature version and inference without logging personal or proprietary content. Trace sampling and metric cardinality must be deliberate; separate security audit records from diagnostic logs. Alert on multi-window budget burn and independent safety incidents; do not let automatic retraining conceal a bad upstream contract.

[Return to Volume 12](README.md)
