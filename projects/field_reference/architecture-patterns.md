# Choose an architecture before choosing a framework

A **data plane** moves data and runs computations; a **control plane** publishes configuration, approved releases and policy; a **decision plane** turns evidence into an accountable business action. Keep them separate. An ML prediction is not a work order or a safety permission.

![Architecture planes](diagrams/architecture-planes.svg)

## Reference patterns

| Pattern | Good fit and path | Alternative / avoid | Evidence before promotion |
|---|---|---|---|
| Batch decision support | ERP snapshot → contract → point-in-time features → model → human review → proposed order | SQL/rules for transparent stable cases; avoid streaming when daily decisions suffice | Snapshot grain, baseline, split, cost, reconciliation |
| Event-time monitoring | Sensors → read-only gateway → durable broker → causal features → model → reviewed alert | Edge-only where disconnected; avoid uncontrolled replay | Clock, schema, lag, duplicate/future events, alert load |
| Inline vision advisory | Fixed camera/lighting → quality gate → detection/segmentation → calibrated review → MES advisory | OpenCV geometry for measurement, anomaly models for scarce labels; avoid VLM as metrology | Gauge study, part-level splits, defect recall, frame age, independent reject protection |
| Forecast then optimize | ERP demand/lead history → rolling forecast → scenarios → MILP/CP-SAT → feasibility audit → buyer | Order-up-to or heuristic policy; avoid independent point estimates for joint risks | Censoring, interval coverage, service/cost, capacity and integrality |
| Knowledge assistant | identity → authorized sources → retrieval → model/extraction → citation and tool gate → reviewer | SQL/key lookup or search for exact fact; avoid model as access-control authority | ACL, source revision, abstention, injection tests |
| Robotics perception | sensor capture → synchronization/fusion → pose/map → simulated planning → independent protective system | Deterministic automation for predictable work; avoid learned policy as safety controller | Frame/time, localization confidence, route feasibility, qualified field acceptance |
| Multi-business platform | shared contract and release plane → scoped tenant data stores → isolated inference → audit | Managed platform/vendor when controls validated; avoid one shared unscoped cache | Isolation, key ownership, release/revocation, backup and recovery |

## Deployment decision

Batch is often cheapest and easiest to reconcile. Cloud endpoints centralize updates but depend on connectivity, egress and access policies. Edge inference preserves latency or privacy, but introduces hardware qualification, offline expiry and fleet maintenance. A hybrid architecture keeps fast decisions local and sends only permitted telemetry to central analytics; it needs explicit loss-of-link behavior and release authenticity. For heavy camera workloads examine GPU memory, decode throughput and per-stream deadline separately.

Use a contract at every boundary: schema/version, event ID, scope, units, event and availability timestamp, model version, acceptance reason, expiry, expected consumer, owner. Store raw records with restricted access; never silently rewrite evidence. A stream's exactly-once processing claim does not guarantee exactly-once external side effects. Reserve an idempotency key at the business interface, detect conflicting retries, and reconcile the downstream result.

### Multi-site scaling

Start with one plant and a deliberately varied holdout plant. Define common contract and metric names; allow site-specific calibration and approved configuration. Partition by security scope, not just query filter. Avoid a global threshold selected from average performance that hides a high-risk site. Use infrastructure-as-code and independently reviewed release manifests in an approved environment. A fleet rollout is progressive by hardware/site cohort, with rollback to a still-authorized version only.

## Worked design choice

Suppose inspections arrive at 60 frames/s. Two workers each sustain 40 frames/s on the exact candidate hardware in a representative measurement. Utilization is arrival rate divided by aggregate service capacity = 60/(2×40)=0.75. That is not a guarantee of p95 latency: variable arrivals, decode, copies and batching can create queues. If arrival increases to 100, utilization is 1.25 and excess work accumulates. Prefer a bounded queue, explicit late/missing disposition and a qualified fallback; do not silently drop important inspections. See [queue diagnostic](diagnostics.py) and [deployment volumes](../deployment/README.md).
 
Compare a simple baseline and a vendor before building. Make security, deterministic traceability, operator usability and target performance hard gates. Compare lifecycle cost and measured benefit only after hard gates pass. See [Volume 13](../principal_engineering/README.md) and [seven target designs](../capstones/integration-guide.md).
