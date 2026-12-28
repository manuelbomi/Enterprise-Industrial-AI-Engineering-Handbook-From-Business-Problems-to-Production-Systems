# Enterprise and industrial data platform architecture

## 1. Draw the boundaries before picking services

Imagine four manufacturing divisions with shared design engineering, different MES vendors, independently administered sites, and strict restrictions around some customers' records. Build a common contract and product vocabulary, not a single flat database accessible to everyone.

| Boundary | Responsibility |
|---|---|
| Machine / cell control | OEM/controls-owned process and independently engineered protective functions. Analytics cannot change interlocks, PLC values, motion commands or setpoints. |
| OT collection | OT-approved read-only historian/OPC UA collection, asset IDs, timestamps, quality codes, data minimization, buffering. Do not introduce load or discover endpoints on a live network casually. |
| Industrial DMZ / gateway | Explicit allowlisted transfer, device/connector identity, bounded queues, traffic/security monitoring; one-way transfer where risk assessment requires it. No enterprise-initiated control path. |
| Regional/enterprise ingestion | Durable scoped events, source cursor, schema validation, quarantine, retention, ingress authorization and trusted receipt time. |
| Data products / lakehouse | Bronze/silver/gold tables, reproducible history, domain stewardship, quality and reconciliation, catalog/lineage, staged release. |
| Consumption | Governed SQL, isolated offline feature generation/model training, scoped online feature store, reports, service technician retrieval. Human validates actions for sensitive work. |
| Control plane | Identity, catalog, keys, code/data artifact versions, operations, SLO alerts, DR and change process. Independent from machine protective systems. |

Architecture: [SVG](architecture.svg). See [Volume 09](../robotics/industrial-safety-and-operations.md) for physical risk-reduction boundaries.

A plant historian is often the authoritative source for high-rate process values, alarms, quality flags. MES is production order and operation fact authority; ERP source is purchase/sales movements and finance/master data; CMMS owns maintenance work orders; QMS owns quality dispositions and calibrated inspection records. CRM and warranties bring protected customer commercial information. Agree authoritative field, relationship, effective version, grain, permitted downstream use, freshness and completeness. Never join across equivalent-looking IDs without a canonical map/version.

## 2. Contracts are shared artifacts—not just an ETL concern

Place the data contract next to source producer and consumer interface specification under version-controlled, governed access (for example, a dedicated enterprise catalog or authorized schema registry backed by repository contracts). Define structural schema, units, business grain, keys, null/default semantics, event/availability times, quality and source identity, classification and authorized roles, routes, retention, ownership, SLOs and compatibility policy.

- Producer validates shape/units and stable identity; trusted gateway adds scope and receipt metadata. Schema registry handles compatible wire schemas (Avro, JSON Schema, Protobuf) but unit/scope semantics require reviews and fixtures.
- Ingestion verifies producer identity and permission, validates contract, records disposition and quarantine without leaking sensitive raw payload. Consumers must verify expected contract revision and accepted product version, not assume all silver data is safe.
- Silver data engineering handles dedup, unit conversions approved by domain owner, key mapping effective versions and invalid input quarantine. Gold aggregate and AI teams enforce feature-specific contract (grain, version, event/availability, missingness, quality and training/serving parity). MLOps must bind model version to feature contract and lineage. Volume 12 will extend these gates.
- For backward compatibility a new reader can read older records; forward compatibility an old reader can read newer records. Full compatibility requires both; transitive means against all supported prior versions, not just immediately previous. Optional nullable new measurement with default null is a candidate additive change. An old strict JSON validator with additionalProperties=false does not automatically accept V2; approved adapters or parallel topic/schema migration explicitly handle this. See actual [Avro lab](schema_evolution.py).
- Breaking change: rename/semantic change, unit change bar to kPa without conversion, new required field, altered granularity or key/time type. Adopt versioned schema and data-product release, migration and dual-publish/reconciliation, not in-place silent mutation.
- Catalog owner registers product purpose, permitted consumers, source mapping, review date, deprecation schedule. Build compatibility tests before publishing; stage old/new record replays and producer/consumer agreement. Human stewards approve semantic changes with domain expertise. If contract fails, quarantine, retain raw evidence restricted and notify producer; never fill an impossible reading or a missing "good" label with zero.

A model learns from the contract, not from whatever columns happen to arrive. No need to expose production credentials or unrestricted access to every engineering consumer.

## 3. Batch, CDC and streaming selection

| Pattern | Data flow | Use | Key tradeoff |
|---|---|---|---|
| Nightly file export | approved source snapshot → object landing → checksum + manifest → batch transform → table version | Aftermarket parts, warranty costs, daily margin | Simplicity; stale between runs and full scans |
| Incremental pull | trusted update cursor or change feed → staged delta → version-aware merge | Hourly supplier scores, master-data sync | Cursor correctness, deletions, updates arriving with same timestamp |
| Log CDC | consistent snapshot+log position → CDC connector (e.g. Debezium) → durable broker → transactional/idempotent sink | ERP order changes, stock movements | Source permissions, log retention, state, ordering/schema evolution |
| Event-time stream | scoped MQTT/OPC gateway → Kafka/event service → Flink keyed operators + checkpoints or Spark microbatch → versioned features | Near-real-time maintenance advisory, quality dashboard | Late events, backpressure, state size, output correctness |
| Hybrid | edge signal DSP/FFT → summarized features plus authorized waveform retention → enterprise asynchronous ingestion, batch retraining | High-rate signals, intermittent networks, data residency | Multiple clocks, parity, software/device version control |
| Request-response | API serves fresh versioned features or abstains, no slow data warehouse dependency in critical path | Low-latency approved model scoring | Online store lifecycle, TTL and availability |

Start with a bounded data flow. For high frequency industrial IoT, keep raw waveform fidelity where legitimate and economic, extract frequency bands/RMS locally (Volume 03) when approved. Train on representative raw and feature histories, capture calibration version/temperature/operating regime; do not infer missing data is normal. Sampling strategy depends on physical needs. Decouple collection errors from control.

### Kafka and Flink/Spark deployment

Kafka record key should be a stable scoped entity if ordering per entity is necessary. Choose partitions based on measured load and parallelism, replication and failure domains, not one partition per high-cardinality machine. Partition order is limited to the partition plus source ordering, not global business order. Partition count/key changes need migration plan (may reorder events). Producer idempotence addresses some producer retries, not downstream side effects. Consumer group rebalances, retention, compaction, offsets, producer fencing and permissions matter. Store authoritative IDs and version separately from offset. Monitor lag by partition, throughput, errors, leader health, oldest backlog, retention margin.

Flink maintains keyed event-time state, watermarks and checkpoints; use low-latency windows/joins where warranted, configure allowed lateness, backpressure and state size/TTL, exactly-once checkpointing only with replayable source and compatible transactional/idempotent sink. Some outputs are update/retract changelogs rather than append-only—configure sinks accordingly. Validate savepoint schema upgrades and state recovery. Run separated failure drills (restart, partition loss, rebalance, duplicates, out-of-order and disk pressure). Spark Structured Streaming uses compatible streaming sources/sinks and checkpoint metadata for recoverable microbatch processing; replay semantics depend on sink. `foreachBatch` can rerun the same batch, so write idempotently with a stable batch ID and business keys scoped to query generation. Never reuse checkpoints for incompatible flows. Use batch SQL for historical joins, offline ML features and backfills; microbatch as needed. Local fixture stream uses event-time dedup with a file sink and checkpoint, not production Kafka connector. Flink uses a bounded file with event-time windows—not a failover cluster.

### OPC UA, MQTT, gateways

OPC UA offers structured types, address spaces, quality/status, source/server timestamps, authentication and secure-channel facilities. MQTT is lightweight pub/sub transport; QoS 0/1/2 govern protocol delivery properties and do not prove downstream exactly-once financial/feature effects. Client reconnect, session expiry, retained messages, duplicate delivery, gateway clock/reset and identity are separate concerns. A retained old measurement is not a fresh sensor event; carry original timestamp and quality. Use encrypted authenticated transport and topic authorization; avoid wildcard subscriptions mixing sites, unauthenticated broker or certificate bypass. Never enable southbound write/control paths for this analytics ingestion. On-offline/insecure device integration must be reviewed by controls and OT security and isolated. See [edge spool lab](edge_spool.py) and reference code in [framework recipes](framework-recipes.md).

Use authenticated device or gateway identity mapped server-side to tenant/site/assets; do not let an untrusted device specify its own tenant or topic authorization. Include local sequence/boot epoch + event UUID + timestamps, inspect clock skew and replay, validate source node ID and units against asset contract. HMAC demo shows tamper detection only, not actual TLS and certificate/attestation infrastructure. Maintain verified acknowledgments from trusted sink after durable acceptance; source spool capacity/retention and overflow policy explicitly sized. If sink disconnected, continue independent controls and notify operators of missing advisory data; no analytic feedback loop bypass.

## 4. Data lake, warehouse, and lakehouse

Object storage holds data files (Parquet columnar storage, optionally raw JSON/Avro binary events). A table format/catalog tracks schema, snapshots, transaction log/manifests, statistics and table operations. A warehouse adds managed workloads, SQL compute, governance and operational controls. It's not enough to copy Parquet files into a folder and call them a transactionally consistent table. Use Delta or Iceberg through supported catalog+engine protocol; don't mutate files under managed tables externally.

| Choice | Strong fit | Watch for |
|---|---|---|
| Parquet + governed catalog | Immutable batch extracts, open columnar analytics and interoperability | No transaction log by itself; manage manifests, schemas, atomic publication |
| Delta Lake | MERGE/UPDATE/DELETE, versioned snapshots, lakehouse with Spark or compatible engines | Reader/writer table feature compatibility, metadata/log retention, concurrent conflicts, vacuum effects; validate commit store |
| Apache Iceberg | Multi-engine object-store tables, field IDs, evolution, snapshot-based planning | Catalog/locking and writer capabilities, compaction, manifest/snapshot lifecycle |
| Snowflake | Governed SQL workloads, dimensional analytics, data sharing within approved boundaries | Warehouse credit and idle cost, roles/policies, refresh/time travel retention, vendor-specific query/CDC semantics |
| Databricks | Spark-centric lakehouse across SQL, pipeline and ML workflows, Unity Catalog | Workspace/compute policy, platform/version compatibility, catalog/external storage credential isolation, cost; verify open interoperability |
| OLTP PostgreSQL/SQL Server | Source applications and low-latency transactional CRUD | Avoid massive analytics scans disrupting transactions; replica/CDC and source owner-approved rate |

Delta and Iceberg can support multi-writer transactions in supported configurations, but tests here are local single-writer, not evidence of cloud concurrency, conflict retry, governance, compaction or cross-engine compatibility. Do not retain snapshots forever by accident; don't delete versions needed by models/investigations either. A policy must balance replay, legal hold/privacy/controlled-data deletion and reproducibility. Test vacuum/expire operations in isolated clone and verify all reader dependencies. Time travel is not backup: deleted/expired snapshots, compromised catalog or underlying data loss can make historic reads impossible.

### Warehouse grain, dimensional model and lineage

Define fact grain before joins:
- telemetry per event; rolling features per scoped entity + decision time + feature version;
- production per unit/operation or shift fact; MES job/part revision and QMS defect may have one-to-many relationships; aggregate first at correct grain;
- ERP PO per line/revision plus separate receipt events; don't join to multiple invoice/receipt lines then sum order quantity again;
- warranties per claim/revision, reimbursements modeled as ledger transactions; stable equipment key;
- customer sales per order/line with customer access boundaries, cancellations and returns separate.

Dimensions: effective dates, identity and source-system crosswalk, version and approvals. Use left joins for measurable omissions, unique key assertions, anti-join or exception table for unresolved references, count and sum reconciliation before/after joins. Star schema efficient for reporting. Bitemporal dimension (effective and transaction/known time) important in model training. Data products may be published by domain teams (data mesh operating model) while platform provides governed contracts, shared observability, identity and self-service; organizational independence does not permit uncontrolled data sharing.

### Physical design

Partition low-to-moderate cardinality filters (often date/hour; scope only when data size and access justify it), not millions of asset IDs. Clustering/sorting improves statistics/predicate skipping on event date and entity. Avoid tiny files written per sensor; aggregate batches and compact with snapshot-aware readers (Iceberg rewrite, Delta optimize where appropriate, engine-specific). Use column pruning, predicate pushdown, select needed columns, filter prior to joins, explain plans to detect skew, spill and unbounded shuffle. Broadcast only genuinely small dimensions and verify advisor; skew can be handled by local pre-aggregation or carefully designed salting for associative aggregations, then merge partial sums/counts. Salting non-associative operations can alter results. Compare equality of counts and sums and latency under cold and warm caches, real distributions, execution budgets. [Layout evidence](../../reports/volume-10/layout_benchmark.json) illustrates one synthetic date query; candidate file bytes are not disk telemetry or billed bytes.

## 5. Platform deployment patterns

All paths below are illustrative choices, not prescriptions or deployed examples. Review capabilities, private networking, tenancy, regions/residency, certification needs, approved vendor terms and operational costs. Do not send sensitive manufacturing data or regulated customer datasets out of approved boundaries.

| Option | Typical approved path | Appropriate when |
|---|---|---|
| Offline/on-premise | Historian/authorized gateway → isolated broker → Flink/Spark → local object store/catalog/warehouse → approved consumer | Plant cannot rely on WAN, data sovereignty or control network restrictions |
| Azure-oriented | OT-approved gateway / Azure IoT Operations read-only OPC UA/MQTT → approved data flow/DMZ → Event Hubs → private ADLS → Databricks/Delta or approved SQL → managed identity | Existing Azure and governed enterprise landing zone; check actual IoT Operations prerequisites and avoid all write/control features |
| AWS-oriented | Approved Greengrass collection + local retained queue or existing historian → authorized AWS IoT Core/Kinesis/MSK → S3 curated lake → Glue/EMR/Spark/Athena or Lake Formation-governed analytics → private consumers | Existing AWS governance and local store-and-forward needs |
| Snowflake-oriented | Approved staging into object storage/account → Snowpipe/ingestion or scoped CDC → Streams/Tasks/SQL MERGE with suitable ordering → secure marts/features | Business analytics already centralized in Snowflake; check edition/access and transaction behavior |
| Hybrid | Local operational feature cache and dashboards; approved replication of minimized features, offline training data versioned centrally, signed reviewed model distribution | WAN-exposure limits and local continuity; monitor cross-boundary freshness |

Define source/sink contracts before vendor choice. Compare compute, networking, service levels, multi-business access control, catalog portability, lineage, data deletion, workload isolation, cost controls, offline operation, engineering skills, migration/exit cost and support. For high-throughput commercial data, vendors can simplify operation; for isolated OT or specialized data needs, build/partner with controls expertise. Compare local reference, managed and vendor solution by same approved fixture and decision KPI. No paid resource is needed for this handbook.

## 6. Feature platform, orchestration and training/serving

Offline store is historic versioned facts/features (Delta/Iceberg/warehouse) and consistent training snapshots. Online store is low-latency point materialization (e.g. scoped relational/KV store, managed feature serving or Feast configured per release); use TTL based on feature validity and event/availability clocks, entity scope, feature contract version, training lineage. Data product version/cutoff, model registry run and feature transformation code must be traceable. Missing/stale value is explicit; consumers either validated fallback or abstain and route to human, not use arbitrary zero or cross-tenant nearest entity. Replay into shadow namespace with new feature version; verify offline/online parity at exact as-of cutoffs, no future data, unchanged values after unrelated partition update. Test multi-region replication and consistent policy separately.

Orchestrate dependent workflow: receive/check manifest → bronze/silver contract checks → gold build → quality & reconciliation → candidate metadata and review → atomic publish → downstream refresh/ML evaluation. Independent branches for quarantined data, late reconciliation, approved backfill. Use Airflow/Dagster/Prefect/Databricks workflows or existing scheduler; checkpoint streaming service independently. Retry idempotent tasks using logical interval, not execution wall-clock. Materialize output in candidate version before advancing published pointer. Retry only recoverable errors; resource/time caps, exponential backoff with jitter as policy, no unmanaged endless retries. Alert owner with run ID and scoped metadata. Restore and reprocess isolated until independent reconciliation passed. Lineage (OpenLineage or vendor catalog) records job identity, run ID, input dataset versions, output snapshot/version, git SHA, schema/contract, metrics and owner; no secret tokens or raw proprietary fields in lineage events.

[Return to Volume 10](README.md)
