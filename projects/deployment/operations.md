# Operating industrial AI inference responsibly

## 1. Reliability and security gates

NIST SP 800-82 Rev. 3, ISA/IEC 62443 and applicable machinery/functional-safety standards (see Volume 09) inform the distinction between IT model service and industrial control. Standards are not a checklist that certifies code. Security, safety, regulatory, privacy and site teams determine applicable requirements. This handbook cannot approve an industrial system.

| Concern | Design control | Evidence before release |
|---|---|---|
| Model supply chain | Immutable artifact, signed digest and canonical manifest, trust keys distributed out of band, verified release scope/version, SBOM, reviewed graph/operator subset | Reject corrupted, unknown key, mismatched contract, stale artifact; parser sandbox/limits; approved builds and revocation drill |
| Workload identity | mTLS/short-lived workload identity, least privilege, source and asset scopes at gateway and service, tenant partition | Denial of cross-site, wrong key/token, revoked identity, replay; logs scrub payloads |
| OT separation | Read-only validated gateway/DMZ; deny-by-default network; no inbound control from model service | Network review, independent protective controls, failure injection and site change approval |
| Data integrity | Units/type/order, sensor quality, schema/version, event timestamp, freshness; verify upstream authority | Incorrect units, stale/out-of-order/duplicate, missing readings; abstain |
| Resource exhaustion | Bounded input bytes/dimensions, queues, batch/max concurrency and deadlines, per-scope quota | Burst, malformed images, huge tensor, GPU OOM, backpressure and overload drill |
| Activation | Two-phase verified staging then atomic generation update; durable approved rollback and anti-replay policy | Process restart/power loss, bad signature, stale generation, expiry, interrupted release |
| Privacy | Minimize payload, redact logs, access-control metrics/artifacts, encryption/retention and audit | Review real data flows, logs/metrics access, backup retention and incident response |
| Recovery | Independent normal/manual processes, approved rollback, persistent spool and reconciled acknowledgments | Offline scenario, reconnect without duplicates, restore and escalation exercises |

The signed lab is intentionally limited: Ed25519 verifies a small canonical manifest before parsing, hashes immutable model bytes, allowlists graph subset, checks contract and golden case. A golden test detects only one failure class. Signed malicious graphs can still be risky; do not load arbitrary models. Real code needs independently managed trust, revocation/rotation, persistent rollback protection, sandboxing, bounded tensor dimensions and operator execution resources; do not claim the example is a secure artifact platform. The single-process generation CAS prevents a stale local activation, not distributed split-brain. A process restart loses local state; design persistent transaction and protect clock/trust policy. A rollback is a newly approved activation of a known version, with expiry enforced. Offline edge releases need a predetermined validity window; loss of network does not extend it.

## 2. SLO design and dashboards

Use agreed service-level indicators, SLO and business KPI. Example **illustrative** SLO for noncritical maintenance advisory: 99.5% of eligible authenticated observations receive a valid versioned result within 2 s over a month; stale/invalid/overloaded counts separately visible. In 30 days, 0.005×43,200=216 minutes error budget only if the indicator is time-based availability; request-based indicators count eligible requests, not minutes. Do not hide error spikes by excluding overloaded eligible traffic. Safety-related deadlines are site-engineered separately.

| Metric family | What to collect | Owner / response |
|---|---|---|
| Data | Freshness, lag, missing %, invalid units/schema, duplicate/out-of-order, per-camera expected/emitted/dropped | Data/OT owner repairs source; unknown result, no fabricated healthy status |
| Compute | P50/P95/P99 end-to-end; queue, preprocessing/decode, kernel, transfer and postprocess; goodput and rejections | Platform engineer changes capacity/route after qualification |
| Capacity | CPU/memory, GPU utilization/VRAM/power/thermal, streams, GPU errors, disk spool, network | Platform/site, cap queue/admission, isolate faulty node |
| Model | Version, input drift, score distribution, decision rate, calibration/PR-AUC after labels mature, threshold flips/shadow disagreement | Model owner investigates concept/data drift, retraining candidate not automatic activation |
| Business | Inspection burden, false negatives with lead time, downtime hours, warranty cost, scrap/escapes, labor, actual marginal benefit | Domain/finance, confirm benefit; compare control baseline and confounders |
| Security | Denials, expired/invalid signatures, release and permission changes, unexpected egress | Security owner; quarantine suspected artifact/network, preserve evidence |

Use structured logs with correlation ID (non-sensitive), model version, contract ID, scope, result disposition and timing. Avoid raw telemetry, images, tokens, document text or customer identifiers in untrusted logs. Metrics label cardinality must be bounded (do not label by unique request ID). Trace across gateway, feature lookup, runtime, response and decision as allowed. Track denominator explicitly and join delayed labels by time/version.

## 3. Runbook — symptom to decision

| Symptom | First discriminating check | Safe response / follow-up |
|---|---|---|
| Fast GPU kernel, slow line | End-to-end traces: decode, queue, transfers, CPU NMS, camera timestamps | Keep independent manual path; profile stages, change one variable and retest |
| CPU beats GPU | Batch size, warm/cold, provider placement, copies and unsupported op fallback | Use CPU if meets SLO; no GPU requirement for its own sake |
| ONNX fails | Opset, dtype, input name/order, shape bounds, custom ops, external data; exporter/target version | Re-export supported graph and rerun parity; no arbitrary operator/plugin loading |
| INT8 misses important cases | Distribution of raw scales, calibration coverage, saturation, threshold flips by cohort | Revert approved FP32; normalize before quantization or use mixed precision; independent test |
| CUDA OOM | Actual peak device memory, model replicas/KV cache, batch and fragmentation | Reject queue, reduce batch or approved alternate runtime; don't retry indefinitely |
| DeepStream camera dropout | Per-source frame rate, mux timeout, decoder and timestamp/stream ID | Mark camera unavailable; manual inspection/approved independent control; do not silently pass missing frame |
| KServe pod ready but bad scores | Model/version, contract/golden test, operator fallback, request routing | Remove from readiness, roll back or abstain; inspect artifact provenance |
| Cold start exceeds deadline | Startup/init logs, model load and scaling policy | Maintain approved warm capacity or route to valid alternate; do not stretch stale deadlines |
| Signed model rejected | Key ID/trust, canonical metadata, hash, expiry, scope, clock, approved version | Stop promotion; obtain valid package via authorized release process; never bypass verification |
| Offline edge / spool fills | Local disk, expiry, authorized source and acknowledged sequence | Preserve bounded data/explicit loss; continue only valid advisory; manual process on expiry |
| Drift or quality complaint | Data contract, shifted population, label delay, actual process/tool/lens change | Investigate with owner, compare qualified baseline; do not auto-retrain into production |
| Suspected compromise | Unexpected authorization/egress or artifact digest change | Isolate through authorized security/site procedures, incident evidence, independent normal process |

## 4. Deployment release checklist

- Data and business owner approve purpose, fields and baseline; approved threat/hazard analysis and independent safety controls.
- Immutable code, weights, preprocessing, calibration, environment, model card, schema, version and expiry; no secrets or proprietary fixture data committed.
- Identical holdout and parity; subgroup/critical cases, label maturity, system failure cases; site-grade acceptance has separate required metrics.
- Target load and fault test: thermal, restart, network partition, camera dropout, resource exhaustion, stale/invalid inputs and credential/revocation failure, queue and timeouts.
- Role-aware access, controlled egress, signed provenance, parser and workload isolation, dependency review and patch/rotation schedule.
- Shadow first, compare baseline, canary only after documented review. No active AI control of machinery. Approval for relevant change class, defined stop criteria and manual path.
- Restore/drill rollback and independent protective operation. Observe model impact and costs, retention, support ownership and incident escalation.

## 5. ROI and total cost of ownership

A simple business example: a vision site reviews 200,000 parts/year. Assume an improved system avoids 400 false rejects at $40 incremental scrap cost each and 20 downstream escapes at $1,500 each, with 300 additional manual reviews costing $8 each. Annual gross benefit = 400×40 + 20×1500 − 300×8 = $43,600. Suppose annual runtime/energy/network/platform/support/maintenance cost is $12,000 and one-time build/integration/validation/training is $45,000. Net recurring benefit = $31,600/year; simple payback = 45,000/31,600≈1.42 years. All assumptions; no field savings claim. Avoid counting the same downtime and lost revenue twice. Validate opportunity estimates with plant/product finance, paired line/shift comparisons or controlled trial and confidence ranges. Define intervention cost, capacity and harms.

For discount rate r and net cash flows CF_t dollars at end of year t, NPV=−I+Σ CF_t/(1+r)^t. With I=$45k, CF=$31.6k per year, r=8%, horizon 3 years, NPV≈$36.4k (rounded). Break-even analyze uncertain defect cost, avoided events and utilization. E.g. if benefit is half ($21.8k) but recurring cost stays $12k, yearly net $9.8k and payback≈4.59 years. That may favor a less costly rule or vendor offering. For GPU runtime estimate usage cost hours×$/hour plus idle, data egress, storage, managed capacity, monitoring, support, electricity/cooling and refresh. An always-on edge device can beat cloud video costs but requires field support and replacement. Do not invent current prices; get vendor quotes.

## 6. Exercises with solutions

1. **Same graph, wrong column order:** reorder pressure and Celsius in a valid numeric array, some rows remain within fixture ranges. Why is the array insufficient? The schema contract names/units and upstream mapping matter; service uses explicit names to order columns. Add source mapping tests and golden vectors. Never infer units from ranges alone.
2. **Quantization:** read [LiteRT evidence](../../reports/volume-11/litert-benchmarks.json). Which candidate should you reject first? Raw INT8 has huge max probability deviation and many flips, even when clipping is rare. Normalized INT8 improves but still flips decisions; keep FP32 for no unapproved action change and qualify separately.
3. **Queue:** change arrival interval and deadline in [batching.py](batching.py). Check one disposition per input, per-scope separation, completion counts and P95. A high completed-only P95 can hide many expired items; compare goodput and rejection first.
4. **Expiry:** run service demo and test asset denial and stale data. What happens when the model expires offline? Readiness false and inference unavailable; no extension. Durable and qualified normal/manual maintenance path remains independent.
5. **Vendor vs local:** for one low-rate classifier, compare ORT CPU with shared Kubernetes GPU capacity. Cost a full year including support, security, network and recovery. Pick CPU if KPI/SLO met, not GPU by default.
6. **Vision target:** design recorded synthetic camera replay, then approved representative real sample, measure end-to-end plus miss/false-review rate. Compare OpenCV, CPU ONNX, and TensorRT only on matched accepted images. Missing or corrupted frame is unknown, not a good part.
7. **Operating incident:** a signed but older artifact is offered. Signature alone does not approve rollback; check release authority, correct scope, version, schema, expiry and generation. Retain evidence and refuse stale activation.
