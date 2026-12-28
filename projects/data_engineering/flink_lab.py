"""Actual PyFlink local streaming SQL event-time tumbling window on bounded files.

No production broker, remote catalog or failover cluster. Bounded source reaches
end-of-input, so all remaining windows can close. Durable recovery was tested
separately in the SQLite lab, not claimed for this Flink job.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory


def run(root: Path):
    from pyflink.table import EnvironmentSettings, TableEnvironment
    from projects.data_engineering.fixtures import START

    # Bounded input in deliberately nonchronological order within allowed lateness.
    # Epoch seconds to milliseconds conversion is explicit. Source is prevalidated.
    records=[("A","pump",START+5,100.0),("B","pump",START+8,200.0),
             ("A","pump",START+30,120.0),("A","pump",START+12,110.0),
             ("B","pump",START+65,210.0),("A","pump",START+70,130.0)]
    input_file=root/"input.csv"
    input_file.write_text("".join(",".join(map(str,row))+"\n" for row in records))
    t=TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
    config=t.get_config().get_configuration()
    config.set_string("parallelism.default","1")
    config.set_string("table.local-time-zone","UTC")
    config.set_string("rest.bind-address","127.0.0.1")
    config.set_string("jobmanager.bind-host","127.0.0.1")
    config.set_string("taskmanager.bind-host","127.0.0.1")
    config.set_string("rest.bind-port","0")
    config.set_string("execution.checkpointing.interval","1000 ms")
    # Connector and CSV format included in the distribution used in this lab.
    t.execute_sql(f"""CREATE TABLE signals (
          tenant STRING, asset STRING, event_seconds BIGINT, pressure_bar DOUBLE,
          event_at AS TO_TIMESTAMP_LTZ(event_seconds * 1000, 3),
          WATERMARK FOR event_at AS event_at - INTERVAL '2' MINUTE
        ) WITH ('connector'='filesystem','path'='{input_file.as_uri()}','format'='csv')""")
    query="""SELECT tenant, asset, window_start, COUNT(*) AS samples, AVG(pressure_bar) AS pressure
      FROM TABLE(TUMBLE(TABLE signals, DESCRIPTOR(event_at), INTERVAL '1' MINUTE))
      GROUP BY tenant,asset,window_start,window_end"""
    result=t.execute_sql(query)
    with result.collect() as iterator:
        output=sorted((str(row[0]),str(row[1]),row[2].isoformat(),int(row[3]),float(row[4])) for row in iterator)
    values=sorted((r[0],r[3],r[4]) for r in output)
    assert values==[("A",1,130.0),("A",3,110.0),("B",1,200.0),("B",1,210.0)]
    return {"engine":"PyFlink 2.1.0","input_records":len(records),"window_rows":len(output),
            "out_of_order_allowed_seconds":120,"results":output,
            "scope":"bounded file source, streaming SQL, no Kafka or induced cluster failover"}


if __name__=="__main__":
    with TemporaryDirectory(prefix="handbook-flink-") as folder:
        print(json.dumps(run(Path(folder)),indent=2))
