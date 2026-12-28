# Architecting deployment in an industrial enterprise

## 1. The decision boundary

Separate the model plane from the physical control plane: read-only approved sensor/camera ingestion; quality and time gates; validated model inference; advisory MES/CMMS/ERP interface; human decision. Safety-rated PLC, emergency stop, interlocks, lockout/tagout, machine guarding and qualified protection must not depend on cloud, GPU, this model, or an LLM. Business-unit owners retain control of their data and plant safety obligations. A green readiness probe never means equipment is safe.

### Reference patterns

| Pattern | Appropriate workload | Architecture and failure behavior | Avoid when |
|---|---|---|---|
| Batch job | Overnight demand, resale, warranty, weekly fleet scoring | Snapshot/versioned inputs → container/job → validate counts and as-of → atomic publish manifest → approved decision; partial output not visible | Response needed per part |
| Request API | Maintenance advisory, service knowledge | Gateway identity → contract → bounded queue → approved runtime → versioned response; explicit 4xx/5xx | Offline site or hard real-time control |
| Streaming feature + microbatch | Telemetry fleets | Kafka/Flink/Spark (Vol 10) → point-in-time features → per-tenant queues → inference → dedupe and audit → CMMS review | Missing/stale feature semantics unhandled |
| Edge | Camera inspection, disconnected fleet | Camera/approved gateway → local decode/quality → signed release + CPU/Jetson runtime → advisory; encrypted durable spool and bounded retention | Site maintenance, patching or physical access cannot be managed |
| Central shared serving | Many models, bursty workloads | Internal gateway → model/version routing → CPU/GPU server and registry → health and autoscale → per-team usage accounting | Single small model; overhead dominates |
| Hybrid fleet | Mixed OT sites and cloud analytics | Edge local approved release, signed outbound telemetry across DMZ; cloud train, registry, validated canary package; restore local operation independently | Inbound cloud-to-PLC route or uncontrolled remote activation |

The reference SVG shows trust boundaries, model lifecycle and degraded-mode branch. In distributed systems, keep event time, arrival time, model version, feature schema, source identity, sequence/dedupe key and data-quality status through all hops. Use time synchronization and bounded clock uncertainty; ignore stale/duplicate or unauthorized records, never extrapolate past expiry. Independent site rules remain active during loss of AI.

## 2. Hardware placement and capacity planning

**CPU industrial IPC:** low volume tabular prediction or OpenCV rule, Intel x86 often good with ORT/OpenVINO. Fit fanless thermal envelope, vibration rating, service lifecycle, NIC/camera compatibility, spare availability, secure boot. Memory and storage endurance matter. Production acceptance uses peak line rate, temperatures, shift workload, hardware failure and maintenance windows.

**NVIDIA edge (Jetson or x86 GPU):** decode/encode support, TensorRT engine profiles, DeepStream for multiple cameras; evaluate power modes, heat, camera FPS, startup/recovery, image format and supported JetPack/SDK release. Verify compatibility on the actual target, not a laptop alone.

**Central GPU:** use when volume/parallelism or neural models justify utilization. Size GPU by memory (weights, activations, runtime workspace, concurrent requests/KV cache), then benchmark mixed workload. Share only where identity/data separation and runtime isolation permit. Separate GPU pools by criticality, avoid noisy neighbors; MIG only on supported hardware and configurations. Multi-GPU replication improves throughput; tensor/model parallelism addresses model fit and communication, not guaranteed faster single inference. DDP is usually training, not a serving scaling strategy.

**Laptop development:** Emmanuel's RTX 4070 laptop is useful for CUDA/TensorRT experiments after compatibility checks; not an industrial acceptance target. Compare CPU first. Windows/WSL passthrough, drivers and VRAM differ from Jetson/production nodes. See [framework recipes](framework-recipes.md).

For example, if load is 600 requests/s and measured sustainable goodput for a replica at the agreed latency/error SLO is 150 requests/s, minimum four replicas; redundant headroom could use six with N+1 and load variation. Use measured *goodput*, include degraded node and rolling deployments; actual sizing needs memory, queues and cost. For multi-camera 12 × 15 FPS = 180 decoded frames/s; if a tested pipeline maintains 60 FPS under the same encoded material, three equivalent pipelines are theoretical minimum, not capacity assurance. Across cameras verify ordering and fairness, independent timeouts and drop counters.

## 3. Cloud options: AWS, Azure and managed alternatives

These are design patterns, not deployed or quoted services. Validate regions, SLAs and actual pricing in the organization.

| Layer | AWS example | Azure example | Neutral/on-prem choice |
|---|---|---|---|
| Approved telemetry / event ingestion | IoT Core / Kinesis / MSK | IoT Hub / Event Hubs | Gateway, MQTT/Kafka |
| Versioned data / artifacts | S3; KMS, IAM roles | ADLS/Blob; Key Vault, managed identities | Object store, per-scope access |
| Feature/training orchestration | SageMaker jobs; EMR/Spark | Azure ML jobs; Databricks | Spark/Flink, MLflow and private compute |
| HTTP serving | SageMaker real-time endpoints, EKS Triton/KServe | Azure ML managed online endpoints, AKS | Private FastAPI + ORT/Triton |
| Scheduled prediction | SageMaker batch transform or jobs | Azure ML batch endpoints | Kubernetes Job / Airflow / Spark |
| Monitoring | CloudWatch, private logs | Azure Monitor, private logs | OpenTelemetry, Prometheus, dashboards |
| Network | VPC, endpoint policies, private connectivity | VNet/private links, private DNS | Segmented OT DMZ and internal networks |

**Databricks/Snowflake placement:** curated gold/features, train/retrain, lineage and batch scoring; managed private serving if the company has the capability and SLA. Do not ship every high-rate camera frame to the data warehouse. Warehouse or cloud unavailability must not remove independent local machine protection. For sensitive workloads require organization-approved storage region, encryption keys, service identity, data residency, network isolation, logging scopes, retention, backup and disaster recovery. Confirm private ingress *and* egress, no unrestricted vendor callback, least privilege, permission for model/package pull. Avoid committing tokens or placing actual customer data in a public repo.

Managed online endpoints reduce server patching and operational burden; tradeoffs include supported image/runtime versions, limits, tenant/network configuration, data residency, endpoint pricing, idle cost, egress, autoscaling lag and portability. Kubernetes provides control, but brings cluster, scheduler, driver and platform staffing costs. A bare CPU API or scheduled batch often wins for one team. Run a make/buy/partner scorecard: business KPI, deployment latency, data exposure, legal/IP, hardware, vendor exit/export, support/patch SLAs, validation evidence, five-year TCO, change process and fallback. Require procurement, security and site owner approval *before* moving real data.

## 4. Reference service deployment

Use as a release sequence, not a one-click production install.

1. Data owner approves contract and as-of inputs (Vol 10); domain owner approves label and the decision.
2. Train in isolated environment; baseline rules/statistics, independent holdout, calibration and subgroup evaluation. Package graph, preprocessing contract, provenance and dependency SBOM; register immutable release candidate.
3. Validate conversion and hardware-specific performance; qualify golden/negative cases, corruption, batch dimensions and CPU/GPU compatibility. Generate signed artifact and verification record. Target trusts independently managed public keys plus approval/version policy. Keep private keys in approved KMS/HSM.
4. Stage an isolated canary or shadow that does not change operational decisions. Observe data freshness, local tails, overload, safety boundary, errors and cost. Approve promotion from review.
5. Deliver by authorized management plane; edge verify hash/signature/expiry/contract, offline golden test and activation generation. No remote actuator paths. Record active model and version. Rollback uses separately approved nonexpired artifact and independent policy, not whichever file is local.
6. Continue observability, security patches and compatibility reviews. Disable/abstain on expired/invalid models or failing quality gate. Operations owner rehearses restore and manual path.

The local [artifact implementation](artifact.py) deliberately uses ephemeral keys and single-process memory; production requires secure key rotation/revocation, persistent monotonic/fenced state across restart, immutable storage/metadata, signed policy and time integrity. Protect the model parser with resource limits and sandboxing. The [service](serving.py) does not implement real IAM, worker cancellation, process supervisor, a public server or active maintenance actions.

## 5. System acceptance matrix

| Requirement | Lab evidence | Site acceptance |
|---|---|---|
| Runtime compatibility | CPU FP32 parity, int8 evaluation | Approved hardware/driver/SDK/OS, exact ops and shape variants, artifact hashes |
| Authorization | Local fixture scope & asset denial | Workload identity, mTLS, ACLs, tenant and service boundaries, penetration test |
| Performance | Synchronous local calls, synthetic queue | Event-to-decision representative sustained and burst load, thermal, network loss, capacity goodput |
| Offline/rollback | Manifest and generation tests | Durable atomic activation after reboot/power failure; approved previous release, expiry, time integrity, revocation |
| Camera | Synthetic JPEG, stale/duplicate rejection | Real optics, lighting, material defects, missing frame/overload handling, calibration and manual path |
| Observability | JSON run evidence | Metrics/traces/logs with versions, alert owners, SLOs, privacy; drills and escalation |
| Safety | Advisory-only architecture | Site hazard analysis, independent safety functions, engineering validation, approvals and change management |
