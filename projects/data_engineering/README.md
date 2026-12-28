# Volume 10 — Enterprise data engineering for industrial AI and analytics

Imagine a plant manager asks, "Why did the predictive maintenance dashboard say everything was healthy when a sensor stopped transmitting?" Before changing the ML model, check the information chain. Was the measurement correctly identified, measured in the intended units, authenticated, delivered, retained and available when the decision was made? Did an old value get replayed as a fresh one? Could a different business unit's identically named pump have leaked into the prediction?

Data engineering answers those questions. A beautifully trained model cannot repair unreliable inputs, missing history, broken joins or an untrustworthy release process. Start here before building any of Volumes 02–09 on real enterprise data.

**Scope:** independent, fictional industrial learning examples. No connection to an industrial controller, CNC machine, robot, real ERP, customer database or managed cloud. Numerical thresholds describe this fixture, not safe equipment operating ranges. These labs are not certified production software.

## 1. Start with a business decision

| Decision | Data you need | First baseline | Failure cost / success KPI |
|---|---|---|---|
| Inspect a pump before a failure | Timestamped pressure, temperature, vibration, confirmed CMMS jobs | Latest validated reading + trend, manual inspection | Missed failure, unnecessary work; actionable lead time, alert precision and availability |
| Find scrap by material, machine and shift | MES cycle IDs, QMS dispositions, lot genealogy, recipe revision | Scoped SQL defect rate, SPC (Volume 01) | Wrong root cause and rework; scrap per produced unit, reconciled counts |
| Buy replacement parts | ERP order lines, stock movements, lead-time distributions, stockout flags | Daily stock reconciliation and reorder point (Volume 06) | Excess inventory, stockout lost margin; fill rate, working capital, data freshness |
| Assess suppliers | Versioned promised dates, actual receipts, supplier capabilities | On-time-in-full at agreed definition | False late label, expediting cost; cost and on-time delivery |
| Improve throughput | MES state durations, planned time, ideal cycle definition, good counts | OEE and bottleneck time accounting | Double counted production and poor capital decision; throughput and clearly scoped OEE |
| Estimate warranty exposure | Claim versions, approved cost, asset install base, service history | Costs and exposure by cohort | Inflated reserve or incorrect customer action; reconciled payable cost and censoring |
| Support technician knowledge | Approved service manuals, effective dates, ACLs, equipment/model ID | Document catalog and keyword search | Outdated advice, unauthorized data; grounded answers and access violations |
| Coordinate edge data across sites | Gateway health, scheduled sampling, source clocks, authenticated asset registry | Read-only ingestion, queue health and missing samples | Silent loss or interference with production; completeness, lag, fault containment |

Business owner first, technology second. If an hourly SQL extract meets the decision horizon, a 24/7 streaming cluster may be expensive complexity. If an outage requires timely local decisions, keep independently validated controls local; this enterprise analytics platform is not a safety system.

![Enterprise platform architecture](architecture.svg)

## 2. Navigate this volume

| Guide | Purpose |
|---|---|
| [Mathematics and data semantics](foundations.md) | Event time, availability, watermarks, windows, feature leakage, SCD2, reconciliation, capacity and ROI calculations |
| [Industrial deployment design](systems-design.md) | OT edge, on-premises, cloud, data contracts, streaming architecture, managed options, schema evolution, feature stores, orchestration |
| [Operational assurance and security](operations.md) | Data ownership, IT/OT segregation, security, SLIs/SLOs, recovery, lineage, change management, incident playbooks |
| [Framework recipes](framework-recipes.md) | Actual Spark/Flink/Scala/Delta/Iceberg examples; clearly unexecuted Kafka, OPC UA, MQTT, Debezium, Databricks, Snowflake, Airflow/Feast recipes |
| [Measured results](../../reports/volume-10-validation.md) | Independent synthetic evidence, observed failures, runtime versions and explicit gaps |

## 3. Run the examples locally

Use Python 3.12 and a clean CPU venv. Install from the repository root.

```bash
python -m venv .venv-data
source .venv-data/bin/activate  # Windows PowerShell: .venv-data\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-data-engineering.txt
python -m projects.data_engineering.contracts_lab
python -m projects.data_engineering.schema_evolution
python -m projects.data_engineering.medallion
python -m projects.data_engineering.temporal_features
python -m projects.data_engineering.cdc
python -m projects.data_engineering.streaming
python -m projects.data_engineering.edge_spool
python -m projects.data_engineering.layout_benchmark
python -m projects.data_engineering.lakehouse
python -m projects.data_engineering.quality
python -m projects.data_engineering.publication
python -m projects.data_engineering.recovery
python -m pytest tests/test_data_engineering_projects.py -q
```

The modules use temporary local resources and emit JSON. Default imports do not create network services or contact remote systems. Actual Spark and Flink have distinct optional requirements and launch local JVM processes, not external clusters. See their instructions in [framework recipes](framework-recipes.md#actual-local-spark-and-scala). Reproduce the earlier volumes' optional environments separately as needed; the root requirements stay unchanged. Version selections reflect the measured environment, not a hardened long-term dependency lock; review package support and vulnerabilities before real deployments.

## 4. Standalone learning projects

| Module | Learn by doing | Check to perform |
|---|---|---|
| [contracts_lab](contracts_lab.py) | Explicit JSON Schema registry, V1/V2 adapters, finite values, scoped identity, quality dispositions | 487 deliveries reconcile to 480 accepted + 7 nonaccepted; missing vibration is null |
| [schema_evolution](schema_evolution.py) | Actual Avro old/new reader compatibility and semantic contract risk | Add optional nullable field; reader requiring nonexistent field fails |
| [medallion](medallion.py) | Actual JSONL bronze, Arrow/Parquet silver, DuckDB SQL gold; window functions, OEE, SCD2 | All 28 feature rows agree with an independent Python oracle |
| [temporal_features](temporal_features.py) | Late arrivals, bitemporal correction/tombstone, label maturation, purge interval | Offline/online parity at four decisions; no later revisions in earlier decisions |
| [cdc](cdc.py) | Durable offset, versions, tombstones, failed transaction rollback and replay | Seven replays cause no extra effects; stale update cannot resurrect delete |
| [streaming](streaming.py) | Per-partition watermark, event-time window, late data, identity and offset deduplication | Four closed windows, two open, lost transaction recoverable |
| [edge_spool](edge_spool.py) | Persistent bounded store-and-forward, lost ack, HMAC integrity, no silent eviction | Three durable unique records, explicit one full-queue rejection; tamper blocked |
| [layout_benchmark](layout_benchmark.py) | Parquet pruning, distribution skew, file sizes and actual query timings | Equal 5,000-row aggregate; compare candidate bytes and warm times |
| [lakehouse](lakehouse.py) | Actual delta-rs MERGE/replay/tombstone/time travel; local Iceberg catalog, append, evolution, snapshot | No stale update or duplicate merge effect; old snapshot remains readable |
| [quality](quality.py) | Expected cadence, valid fraction, lag, completeness, per-asset freshness, gate | Clean gate passes; ten missing readings in one scoped stream cause failure |
| [publication](publication.py) | Immutable candidate hash, scoped role, simulated review, CAS pointer, expiry, rollback | Five denied attempts, last-good product retained, explicit rollback audit |
| [recovery](recovery.py) | SQLite online backup, integrity check, isolated restore, offset-based replay | Exact final state after replay; corrupted snapshot rejected |
| [spark_lab](spark_lab.py) | Real Spark 4.0.1 batch SQL + file-stream watermark dedup and checkpoint restarts | 28 reference features; 4 inputs → 3 unique outputs, unchanged empty restart |
| [flink_lab](flink_lab.py) | Real PyFlink 2.1.0 streaming SQL event-time tumbling windows from bounded CSV | Four window rows from six prevalidated records |
| [Scala Spark shell](recipes/scala_batch.scala) | Actual Scala case classes, Dataset encoders, DataFrame join and orchestration boundaries | Scoped result A=100, B=999; late reading excluded |

More detail: [raw report outputs](../../reports/volume-10). Benchmarks are synthetic workstation measurements, not vendor comparison or industrial guarantees.

![Observed synthetic diagnostics](diagnostics.svg)

## 5. Data products and fixtures

The telemetry contract is in [version 1 JSON Schema](contracts/telemetry-v1.json), [version 2](contracts/telemetry-v2.json) and [contract metadata](contracts/telemetry-contract.yaml). The YAML is an illustrative repository-specific artifact, not a standard data contract specification.

| Field | Meaning | Rule / use |
|---|---|---|
| tenant, site, asset | Canonical scoped entity | Local asset names repeat between business units; producer authorization from trusted registry, not body |
| event_id | Immutable logical sensor event ID | Unique only within tenant/site/asset, stable on retry |
| schema_version | Source contract revision | Explicit allowlist and adapters; unknown version quarantined |
| event_time | Device-reported time, UTC seconds | Validate against trustworthy receive time, monitor drift |
| gateway received_at | Trusted gateway receipt, UTC seconds | Local decision availability; actual enterprise decisions additionally require durable enterprise ingest and materialization time |
| pressure_bar | Synthetic pressure in bar | Finite fixture bound 0–350; not an engineering limit |
| temperature_c | Synthetic temperature in °C | Finite fixture bound –40 to 150; not a safety threshold |
| vibration_rms_mm_s | Optional RMS velocity in mm/s | Added in V2; null means unavailable, never impute zero by default |
| payload_sha256 | Hash of canonical validated payload | Retry/collision diagnostics, not identity authentication |

Four assets across two divisions and one same-named site per division, 120 one-minute synthetic samples each (seed 41). The same event IDs deliberately repeat across scopes; late samples arrive 180 seconds after their event time while typical samples arrive after 1–18 seconds. A fixture repeats one event unchanged and injects conflict, wrong scope, unknown gateway/version, invalid pressure and future time. Source values are deterministic fiction, no machine behavior inferred. Other labs use explicit small fixture rows or seed 172 layout experiment.

**Bronze**: restricted original deliveries + authenticated source/receipt metadata, not globally readable, retention governed. **Silver**: contract-validated normalized facts, identity checks, disjoint disposition ledger, canonical units. **Gold**: decision-time features, quality/operations KPIs, reconciled business grain. Certification is a product-release state, not a storage bucket. Actual labels need independent CMMS/quality/order confirmation and completed outcome windows (Volume 02).

For real data use approved anonymized exports or permitted public datasets. [NASA C-MAPSS](https://data.nasa.gov/dataset/c-mapss-aircraft-engine-simulator-data) can help study synthetic degradation, [UCI hydraulic system condition monitoring](https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems) can help with multisensor parsing; verify dataset license, experimental settings/units and separation before adapting. Neither is a replacement for a real site's SLO, security review or representative equipment outcomes. Do not put proprietary records in Git.

## 6. Pick the simplest reasonable technology

| Use | Good first option | Escalate when | Avoid when |
|---|---|---|---|
| Small analytical extract | SQL + Python/DuckDB | Spark if distributed resource/volume need proven | Dataset fits locally; no shared service requirement |
| Transactional source of truth | Relational DB with constraints | CDC for incremental downstream history | Using lake Parquet as transactional application store |
| Decoupled durable event transport | Kafka or managed Event Hubs/Kinesis | Many producers/subscribers need retention/replay | An hourly export solves problem; broker alone does not compute features |
| Stateful event-time streaming | Flink | Long-lived windows/join state, low latency and recovery matter | Batch/micro-batch meets freshness cheaper |
| Batch and micro-batch lakehouse | Spark | Heavy joins/ETL, multiple TB, scalable distributed pipelines | Small jobs dominated by cluster startup; tiny files |
| Table versioning | Delta Lake or Iceberg | Multi-engine/catalog/writer compatibility validated | Flat, immutable standalone export with no table mutations |
| Governed SQL analytics | Snowflake, Databricks SQL, existing warehouse | Enterprise IAM, audit, scaling and SQL workloads justify managed cost | OT requires disconnected local handling |
| Live inference features | Scoped online KV with TTL + offline history | Low-latency feature serving and parity need dedicated store | Batch scoring; serving DB unnecessary |
| Pipeline orchestration | Scheduler + explicit dependencies | Airflow/Dagster/managed platform for retries, SLAs, backfill, lineage | Scheduler isn't a stream source/sink or transactions engine |
| Knowledge discovery | Catalog and SQL search | RAG for approved unstructured documents after ACL-aware evaluation | LLM to calculate authoritative ERP totals or bypass contracts |

Business users need trusted decisions, not an indiscriminate list of frameworks.

## 7. Exercises and expected solutions

1. Add the new optional calibration ID to V2 using a nullable schema, explicit default if the wire format needs it, contract review, and tests for old readers. **Expected:** old records remain interpretable; unknown major versions do not silently flow.
2. Remove the availability predicate in the SQL as a comparison only. **Expected:** 27 of 28 counts change under the fixed seed. Restore the predicate; all rows match the oracle.
3. Move a dimension interval start one day earlier. **Expected:** overlap detection fails before the join; do not fix by arbitrary DISTINCT.
4. Inject an offset gap or conflicting retry in the CDC/streaming experiments. **Expected:** transaction fails without advancing the cursor or mutating state.
5. Change the watermark policy with existing state. **Expected:** checkpoint mismatch is rejected; plan a parallel versioned run and reconciliation.
6. Disable one simulated gateway. **Expected:** minimum watermark stalls; track lag and decide site-approved idleness/reconciliation policy, not fabricated progress.
7. Run layout benchmark with a small dataset. **Expected:** predicate still returns the same counts; timing may reverse due to overhead/cache; do not generalize.
8. Use a mismatched acknowledgment or corrupt a synthetic snapshot. **Expected:** pending record retained or restore rejected; last good remains intact.
9. Delay a correction past the training cutoff. **Expected:** offline historical features match what the consumer knew at that time; labels that have not matured stay unknown.
10. Make a cross-scope product stage attempt. **Expected:** gate rejects it; audit without printing sensitive payload.
11. Design a plant quality report using different ideal cycle times per product. **Expected:** use summed ideal good minutes / total planned minutes; not simple average of per-asset OEE.
12. Pick a hypothetical new business unit, an RPO/RTO, maximum edge disconnected time and approved telemetry rates. Calculate buffer and required recovery rate using [foundations](foundations.md#capacity-backlog-and-cost); verify with representative load and restore tests before release.

## 8. Next steps

Connect these governed features to [traditional ML](../structured_ml/README.md), [time-series forecasting](../forecasting/README.md), [optimization](../optimization/README.md), [permission-aware retrieval](../generative_ai/README.md) and the future cloud/edge and MLOps volumes. Next volume: [Cloud, edge and GPU deployment](../../chapters/11-deployment/README.md). The production capstone will integrate data products, training, registry, evaluation, serving and operations; current examples do not claim this large distributed integration.

[Return to handbook](../../README.md) · [Glossary](../../GLOSSARY.md) · [Troubleshooting](../../TROUBLESHOOTING.md) · [Roadmap](../../ROADMAP.md)
