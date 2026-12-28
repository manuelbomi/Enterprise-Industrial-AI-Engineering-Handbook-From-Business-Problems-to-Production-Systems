# Framework and deployment recipes

This page separates **actually executed** local frameworks from integration examples that require approved infrastructure. Do not run remote recipes in a plant, corporate account or cloud subscription merely to learn. All default examples use synthetic data and no credentials. Review the versions/capabilities of the actual deployed edition and isolation policies.

## Actual local Spark and Scala

Spark uses a distribution runtime to execute SQL/DataFrame transformations across partitions. Driver plans DAGs, executors compute tasks, shuffle redistributes data for joins and aggregates; avoid Python UDFs for expressions already expressible using Spark's optimizer. Use explicit time units and schemas, sensible partitions and explain plans. Spark local mode uses a JVM on your workstation, not real multi-node resilience.

**Tested:** Python 3.12, Java 21, PySpark 4.0.1, on CPU. Standalone venv so Kafka connector/Py4J/Arrow version changes don't affect other chapters.

```bash
python -m venv .venv-spark
source .venv-spark/bin/activate
python -m pip install -r requirements-spark-lab.txt
# From repository root, with Java installed and available on PATH:
python -m projects.data_engineering.spark_lab
```

The lab actually performs a batch join using the same [scoped SQL](sql/point_in_time.sql) as DuckDB and independent oracle. It writes two bounded JSON files through atomic local file arrival, processes the first file to a Parquet sink with checkpoint, restarts the same query for second file with duplicate, then restarts with no input. Results 2 → 3 → 3 unique rows. Batch window aggregation over the materialized stream output yields expected means. It does **not** demonstrate a live broker, streaming window aggregation, process kill during checkpoint, remote distributed driver failover or real-time performance. A separate SQLite lab injects transaction rollback; do not conflate guarantees.

Important code (full executable in [spark_lab.py](spark_lab.py)):

```python
from pyspark.sql import functions as F
# df already validated and backed by replayable source, event_seconds LongType.
timed = df.withColumn("event_at", F.timestamp_seconds("event_seconds"))
scoped = timed.withWatermark("event_at", "10 minutes").dropDuplicatesWithinWatermark(
    ["tenant", "asset", "event_id"]
)
# File stream can use append mode with checkpoint as implemented in the lab.
# In real deployments include site in key if IDs repeat by site; fixture has no site field.
# Never rely on dedup to hide conflicts: validate payload digest/key before this stage.
```

For event-time rolling aggregates use `groupBy(F.window("event_at","1 minute"),"tenant","site","asset")`. Select output mode and supported stateful-operation combination based on runtime. Do not expect to chain arbitrary stateful operators and modes. Streaming source quality gating and dedup, sink update/append semantics and checkpoint recovery are separate. Spark's watermark is engine-specific; late data threshold and eligible records need tests, not a blanket "all buffered events accepted". See [Spark Structured Streaming documentation](https://spark.apache.org/docs/4.0.1/streaming/index.html).

### Scala

Scala strongly typed case classes/Dataset encoders on the JVM can express transforms and integrations in Spark. Python is often faster for learning, ML and orchestration; use Scala/Java for codebases and connectors where team/runtime requirements warrant. Native SQL/DataFrame transformations can use the same optimizer in both languages; don't assume Scala gives speedup for every equivalent plan.

Actual [Scala script](recipes/scala_batch.scala) was loaded in Spark shell (bundled with installed Spark 4.0.1). From repo root with Spark venv active, use a fresh temporary working directory to keep warehouse/metadata files out of Git:

```bash
root="$PWD"
tmp="$(mktemp -d)"
(
  cd "$tmp" || exit 1
  printf ':load %s/projects/data_engineering/recipes/scala_batch.scala\n:quit\n' "$root" |
    SPARK_LOCAL_IP=127.0.0.1 spark-shell --master 'local[2]' \
      --conf spark.ui.enabled=false --conf spark.driver.host=127.0.0.1 \
      --conf spark.driver.bindAddress=127.0.0.1 --conf spark.sql.shuffle.partitions=2
)
# Expected marker: SCALA_LAB_SUCCESS A=100.0 B=999.0
# Remove only your own temporary test directory after reviewing outputs.
```

Tested marker A=100.0 and B=999.0 proves scoped join and late-value exclusion on three readings, not distributed scaling. Spark shell must resolve the correct Spark install from activated environment. For enterprise code package compatible Scala binary version and Spark distribution; test artifacts, serialization, integration, schema and deployment compatibility.

## Actual local Flink

Flink supports event-time clocks and stateful streaming with keyed state. Use window/table SQL for declarative aggregation; DataStream API when custom timed state/event processing required. The [Flink example](flink_lab.py) uses real PyFlink 2.1.0, local JVM, built-in bounded filesystem CSV, computed event-time field and watermark, tumbling aggregations. Install **separately** from Spark/data labs because PyFlink/Beam and Py4J/Arrow dependencies differ.

```bash
python -m venv .venv-flink
source .venv-flink/bin/activate
python -m pip install -r requirements-flink-lab.txt
python -m projects.data_engineering.flink_lab
```

Six prevalidated rows in nonchronological order; event-time windows produce four results. The bounded input closes with end-of-input, which triggers final windows. Not proof of live checkpoint-based failure recovery or late data behaviors on idle real partitions. Configured checkpoint interval isn't proof a job produced a durable checkpoint. Consult [Flink event time](https://nightlies.apache.org/flink/flink-docs-release-2.1/docs/concepts/time/) and [fault tolerance](https://nightlies.apache.org/flink/flink-docs-release-2.1/docs/learn-flink/fault_tolerance/).

### Kafka, Flink and external sink — reference only

No live broker, Kafka Connect, Debezium, Schema Registry or remote connectors were executed. Use actual version-matched clients/connectors and approved isolated synthetic broker, not this notebook against production. See [Kafka design and delivery semantics](https://kafka.apache.org/design/) and [Debezium docs](https://debezium.io/documentation/).

A Kafka producer can use TLS/SASL and an approved credential provider, with acknowledged sends. This snippet is **integration pattern only**; `producer` is a configured authenticated confluent-kafka Producer in an isolated environment, `encoded_record` is a validated JSON/Avro payload (compatible registry encoding), `topic` is an authorized scoped test topic:

```python
def publish_validated(producer, topic, tenant, site, asset, encoded_record, on_delivery):
    # Use stable, unambiguous composite key; key selection isn't authorization.
    import json
    key = json.dumps([tenant, site, asset], separators=(",", ":")).encode()
    producer.produce(topic, key=key, value=encoded_record, on_delivery=on_delivery)
    producer.poll(0)  # Drive delivery callbacks, including asynchronous errors.
    # Batch flush with deadline in lifecycle code and check outstanding messages
    # and callback results; enqueue success != acknowledged broker delivery.
```

Approved producer configuration typically includes `enable.idempotence=true`, appropriate acknowledgments, timeout/retry and TLS/auth configuration. Managed service may expose different settings. Source record includes immutable business key and revision. Don't log payloads or credentials; do not disable certificate verification or authentication.

Consumer reference contract:

```python
def handle_record(consumer, message, authorized_decoder, transactional_sink):
    # authorized_decoder validates trusted source/scope, wire schema, record identity,
    # and allowed table/operation. Reject or quarantine per explicit policy.
    change = authorized_decoder(message)
    # Durable sink method must use appropriate scoped identity/version, source
    # position and transaction/replay ledger. Assume it either commits or raises.
    transactional_sink.apply_once(change)
    # External cursor only advances after durable sink success. A crash before
    # this commit causes a retry, safe only if sink has idempotent effect.
    consumer.commit(message=message, asynchronous=False)
```

Required client setup: no automatic commits or automatic offset storage for this manual commit policy; correct offset reset policy by explicit initial snapshot, scope-aware subscription, partition rebalances/fencing, timeout/backpressure, errors checked, revocation handles in-flight effects, receiver idempotency and source retention. Don't treat source offsets as continuously consecutive or global; real broker can skip offsets. A broker transaction can atomically publish records/offsets within supported broker workflows; external sink effects still need support. `transactional_sink` is an abstract interface that deliberately fails until implemented; use actual source-specific CDC semantics, not the contiguous SQLite fixture as-is.

Flink SQL pattern (requires approved Kafka connector JAR version installed, broker/topic/format credentials provisioned by site admin; illustrative non-runnable placeholders and **read only** source):

```sql
CREATE TABLE telemetry (
  tenant STRING, site STRING, asset STRING, event_id STRING,
  event_seconds BIGINT, pressure_bar DOUBLE,
  event_at AS TO_TIMESTAMP_LTZ(event_seconds * 1000, 3),
  WATERMARK FOR event_at AS event_at - INTERVAL '2' MINUTE
) WITH (
  'connector'='kafka',
  'topic'='<authorized-synthetic-topic>',
  'properties.bootstrap.servers'='<approved-isolated-broker>',
  'properties.group.id'='<approved-dedicated-group>',
  'scan.startup.mode'='group-offsets',
  'format'='json'
);
SELECT tenant, site, asset, window_start, window_end,
       COUNT(*) AS samples, AVG(pressure_bar) AS pressure_mean
FROM TABLE(TUMBLE(TABLE telemetry, DESCRIPTOR(event_at), INTERVAL '1' MINUTE))
GROUP BY tenant,site,asset,window_start,window_end;
```

Only use the query on a prevalidated input topic with trusted scoped identities, dedup and quarantine strategy. Required checkpoint durable state storage, source retention, aligned/bounded retry, secure connectors, explicit watermark/idleness, sink uniqueness/upsert semantics as appropriate and failover/rebalance tests. Spark Kafka source equivalent pattern is `spark.readStream.format("kafka")` with version-compatible connector, approved bootstrap/subscription/security options and explicit decoded schema; do not call `from_json` and silently drop parse-null/unknown versions. Choose Flink for stateful low-latency workload when justified, Spark for micro-batches and lakehouse, inspect actual processing and cost.

### OPC UA and MQTT — read-only reference patterns

Neither protocol runtime was connected in this volume; [edge spool](edge_spool.py) executes the durability/integrity model locally. OPC UA client is an already connected, authenticated and secured client, with approved read-only node IDs and sampling rate mapped by authority; no discovery, command, setpoint, certificate bypass or hardware connection in sample.

```python
async def sample_one_read_only(client, approved_node, source_meta):
    # approved_node and source_meta come from approved registry, not arbitrary requests.
    node = client.get_node(approved_node)
    data_value = await node.read_data_value()
    if not data_value.StatusCode.is_good() or data_value.SourceTimestamp is None:
        raise ValueError("unusable source quality or timestamp")
    return {
        "source_node": approved_node,
        "asset": source_meta["asset"],
        "value": data_value.Value.Value,
        "source_time_utc": data_value.SourceTimestamp.isoformat(),
        # Normalize explicitly to contract units, UTC and finite scalar types
        # in ingestion; trusted receiver adds receipt time and producer scope.
    }
```

In a real approved adapter, asyncua security channel configured for appropriate signing/encryption with verified server certificate and trusted client cert/local identity, approved read-only user and explicit node list. Source timestamp conversion must confirm timezone/clock quality. Registry determines units and asset scope, producer/consumer both validate. Use approved gateway/historian where direct reads could impede production.

MQTT message handler conceptual Paho pattern: use authenticated TLS MQTT broker and exact authorized topic filter; use scoped broker ACL and *authenticated producer identity from trusted gateway/register mapping*, never trust topic/payload alone; retained old messages carry original timestamps. Manual-ack QoS≥1 configured in supported runtime, ack after durable store. Don't assume a subscriber receives actual authenticated publisher principal in an MQTT callback, so use separate authorized gateway topic credentials or cryptographically verified envelope via ingress. Do not publish any control topics.

```python
def on_validated_message(client, message, validate_from_trusted_ingress, durable_sink):
    event = validate_from_trusted_ingress(message.topic, message.payload, message.retain)
    durable_sink.apply_once(event)
    # Paho manual acknowledgement configured by application. Verify return code,
    # disconnect/retry policy and QoS/session behavior before relying on this.
    if message.qos:
        result = client.ack(message.mid, message.qos)
        if result != 0:
            raise RuntimeError("ack failed; durable sink must tolerate redelivery")
```

Review OASIS MQTT 5.0, OPC Foundation and deployed client docs. Actual [edge-spool simulator](edge_spool.py) uses bounded SQLite and ephemeral HMAC, not MQTT delivery, actual TLS or OPC server.

## Actual local Delta and Iceberg

```bash
# In core Volume 10 environment:
python -m projects.data_engineering.lakehouse
python -m projects.data_engineering.layout_benchmark
```

Delta-rs writes Arrow tables to local Delta table folder, MERGEs scoped IDs conditional on newer version, prevents same-version conflict and stale resurrection, keeps tombstone. Add nullable field with explicit tested schema evolution, read initial snapshot. Single writer check prior to MERGE is not concurrency-safe; production needs atomic/serialized checks and approved retry/fence. Iceberg actual local PyIceberg SQL catalog on SQLite + table snapshot/field IDs, add optional supplier column, append and read old snapshot. No shared object store/cloud IAM/concurrent commit/compaction/vacuum test. File layout benchmark uses actual Arrow metadata and DuckDB SQL, both equal answers. [Delta-rs](https://delta-io.github.io/delta-rs/latest/usage/writing/), [Delta Lake merge](https://docs.delta.io/delta-update/), [Iceberg schema evolution](https://iceberg.apache.org/docs/latest/evolution/), [PyIceberg](https://py.iceberg.apache.org/).

## Databricks and Snowflake — reference only, no cloud usage

Databricks-oriented: scoped catalog+schema permissions (including external locations/storage credentials and cluster policy), bronze append accepted authorized source versions, silver normalized payloads+quarantine+dedup, gold point-in-time governed features. Example logical scoped SQL MERGE on a prevalidated staged relation (do not run against actual target; identifiers illustrative):
```sql
MERGE INTO approved_silver.telemetry AS t
USING approved_stage.normalized_unique AS s
ON t.tenant=s.tenant AND t.site=s.site AND t.asset=s.asset AND t.event_id=s.event_id
WHEN NOT MATCHED THEN INSERT (tenant,site,asset,event_id,event_time,available_at,pressure_bar)
VALUES (s.tenant,s.site,s.asset,s.event_id,s.event_time,s.available_at,s.pressure_bar);
```
Upstream reject conflicting payloads for matching immutable keys, stage unique input and enforce source scope. A mutable product requires source version/tombstone and independently proven multi-writer conflict behavior; use explicit columns instead of broad automatic schema merge. Use Unity Catalog governance/lineage/access, workflows and authorized compute, version manifest/snapshot IDs and cost limits; supported features depend on release/edition. [Databricks medallion](https://docs.databricks.com/aws/en/lakehouse/medallion), [Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/).

Snowflake supports Streams for change tracking and Tasks for scheduled/triggered processing. Use explicit transaction boundaries for consumer DML and stream consumption, ensure source version ordering, no duplicate MERGE source keys, inspect change metadata, deletes and retention/staleness (update may be represented as paired delete/insert). Keep source version/tombstone for late updates; handle records from a stream in a consistent transaction before downstream publication. The following is a **generic logical SQL** batch MERGE of already reconciled, scoped changes with tombstones (not a complete Snowflake stream, no account exercised):
```sql
MERGE INTO approved_inventory AS t USING normalized_inventory_changes AS s
ON t.tenant=s.tenant AND t.part_id=s.part_id
WHEN MATCHED AND s.source_version>t.source_version
 THEN UPDATE SET source_version=s.source_version, quantity=s.quantity, deleted=s.deleted
WHEN NOT MATCHED THEN INSERT(tenant,part_id,source_version,quantity,deleted)
 VALUES(s.tenant,s.part_id,s.source_version,s.quantity,s.deleted);
```
Verify staged rows one per key, source same-version conflicts separately, source stream ordering/atomicity, scope row access policies, column masking, private connectivity, workload role, query tagging and warehouse auto-suspend/budget. Use durable audit and read only validated views, not raw streams for model training. [Snowflake Streams and Tasks](https://docs.snowflake.com/en/user-guide/data-pipelines-intro). Managed cloud options: [AWS Greengrass streams](https://docs.aws.amazon.com/greengrass/v2/developerguide/manage-data-streams.html), [Azure IoT Operations OPC UA connector](https://learn.microsoft.com/en-us/azure/iot-operations/manage-devices-assets/overview-opcua-broker). Many such connectors support writes; explicitly remove that permission/path for this use.

## Orchestration and feature store — reference only

Airflow/Dagster/managed orchestration: logical data interval and source snapshot, unique run version, complete stage then explicit assertions then publish; idempotent tasks and retry only on recoverable failure. Pass dataset version and scoped artifact references, not raw data/credentials through orchestration metadata. Use supported framework version and secrets provider. [Apache Airflow best practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html). Use this pseudocode:
```python
# Interfaces intentionally abstract; implement within your governed runtime.
candidate = materialize_version(input_snapshot, contract_version, logical_interval)
checks = reconcile_and_validate(candidate)
if checks.accepted and verified_review(candidate.digest):
    publish_if_current_generation(candidate, expected_generation)
else:
    quarantine_candidate_and_notify_owner(candidate, checks)
```
The actual [publication.py](publication.py) demonstrates isolated SQLite pointer/quality/approval/expiry behavior; not an Airflow DAG or identity service.

Feast or managed feature store: define entity composed/scoped key, event timestamp, feature transformation version/TTL, offline source; point-in-time training joins and online materialization. Verify dual event/availability time and revisions explicitly (not all feature-store historical APIs enforce ingestion time automatically). Example conceptual call to existing governed store with approved scoped entity dataframe and feature references: `store.get_historical_features(entity_df=decisions, features=["pump_features:mean_pressure"]).to_df()`. This is not executed; configure per-release provider, registry, entity keys, online store and access policy before using. Benchmark parity with [temporal_features.py](temporal_features.py), stale data/unknown tenant, access controls, TTL and rollback; never put uncontrolled raw datasets in online cache. [Feast point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins).

[Return to Volume 10](README.md)
