"""Actual Spark 4.0.1 local-mode batch and file-stream checkpoint experiment.

No Kafka, cluster, cloud, connector download or network service. Spark's local
JVM communicates on loopback. Only use temporary synthetic files.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from projects.data_engineering.fixtures import START, make_deliveries
from projects.data_engineering.contracts_lab import normalize
from projects.data_engineering.medallion import decision_rows, reference_features, SQL


def run(root: Path):
    from pyspark.sql import SparkSession, functions as F, types as T
    import math

    os.environ.setdefault("SPARK_LOCAL_IP","127.0.0.1")
    spark=(SparkSession.builder.master("local[2]").appName("handbook-volume10")
           .config("spark.driver.host","127.0.0.1").config("spark.driver.bindAddress","127.0.0.1")
           .config("spark.ui.enabled","false").config("spark.sql.shuffle.partitions","2")
           .config("spark.sql.session.timeZone","UTC")
           .config("spark.sql.warehouse.dir",str(root/"warehouse"))
           .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    try:
        rows,_=normalize(make_deliveries())
        decisions=decision_rows()
        spark.createDataFrame(rows).createOrReplaceTempView("silver")
        spark.createDataFrame(decisions).createOrReplaceTempView("decisions")
        # ANSI SQL works unchanged here; real warehouse version/time semantics need review.
        result=spark.sql((SQL/"point_in_time.sql").read_text()).collect()
        oracle=reference_features(rows,decisions)
        for row,want in zip(result,oracle,strict=True):
            fields=("sample_count","mean_pressure_bar","max_temperature_c",
                    "mean_vibration_mm_s","vibration_count","last_event_time")
            for f,v in zip(fields,want,strict=True):
                got=row[f]
                assert got is None if v is None else got is not None and math.isclose(got,v,abs_tol=1e-9)
        # File stream with an explicit schema. Bronze validation is a separate gate.
        # All events here are prevalidated synthetic silver, including a retry.
        incoming=root/"incoming"
        incoming.mkdir()
        checkpoint=root/"checkpoint"
        output=root/"dedup"
        schema=T.StructType([
            T.StructField("tenant",T.StringType(),False),T.StructField("asset",T.StringType(),False),
            T.StructField("event_id",T.StringType(),False),T.StructField("event_seconds",T.LongType(),False),
            T.StructField("pressure_bar",T.DoubleType(),False),
        ])

        def publish(name, records):
            # Atomic local file arrival: a reader must not see a partial file.
            temp=root/(name+".tmp")
            temp.write_text("".join(json.dumps(r)+"\n" for r in records))
            temp.replace(incoming/(name+".json"))

        first=[dict(tenant="A",asset="pump",event_id="1",event_seconds=START+10,pressure_bar=100.0),
               dict(tenant="B",asset="pump",event_id="1",event_seconds=START+10,pressure_bar=200.0)]
        second=[dict(first[0]),dict(tenant="A",asset="pump",event_id="2",event_seconds=START+60,pressure_bar=120.0)]

        def trigger():
            df=spark.readStream.schema(schema).json(str(incoming)).withColumn("event_at",F.timestamp_seconds("event_seconds"))
            dedup=(df.withWatermark("event_at","10 minutes")
                   .dropDuplicatesWithinWatermark(["tenant","asset","event_id"]))
            # Same query + same source, sink, schema and checkpoint on restart.
            q=(dedup.writeStream.format("parquet").outputMode("append")
               .option("checkpointLocation",str(checkpoint))
               .trigger(availableNow=True).start(str(output)))
            if not q.awaitTermination(120):
                q.stop()
                raise TimeoutError("local stream did not terminate")
            if q.exception() is not None:
                raise RuntimeError(str(q.exception()))

        publish("part-1",first)
        trigger()
        count1=spark.read.parquet(str(output)).count()
        publish("part-2",second)
        trigger()
        count2=spark.read.parquet(str(output)).count()
        trigger()  # no new input, same checkpoint
        final=spark.read.parquet(str(output))
        observed=sorted((r.tenant,r.asset,r.event_id,float(r.pressure_bar)) for r in final.collect())
        assert count1==2 and count2==3 and final.count()==3
        assert observed==[("A","pump","1",100.0),("A","pump","2",120.0),("B","pump","1",200.0)]
        # Batch window on the materialized stream output, cross-checked below.
        aggregates=(final.groupBy("tenant",F.window("event_at","1 minute").alias("window"))
                    .agg(F.count("*").alias("count"),F.avg("pressure_bar").alias("mean")).collect())
        summary=sorted((r.tenant,r["count"],r["mean"]) for r in aggregates)
        assert summary==[("A",1,100.0),("A",1,120.0),("B",1,200.0)]
        return {"spark_version":spark.version,"silver_rows":len(rows),"batch_decisions":len(result),
                "oracle_matches":len(result),"stream_input_records":4,
                "output_after_first_trigger":count1,"output_after_restart":count2,
                "output_after_empty_restart":len(observed),"dedup_output":observed,
                "batch_windows_of_stream_output":summary}
    finally:
        spark.stop()


if __name__ == "__main__":
    with TemporaryDirectory(prefix="handbook-spark-") as directory:
        print(json.dumps(run(Path(directory)),indent=2))
