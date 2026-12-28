"""Actual Avro writer/reader resolution with fastavro; not a live registry."""
from __future__ import annotations

from copy import deepcopy
from io import BytesIO
import json


def schemas():
    v1={"type":"record","name":"Telemetry","namespace":"handbook","fields":[
        {"name":"event_id","type":"string"},
        {"name":"pressure_bar","type":"double"}]}
    v2=deepcopy(v1)
    v2["fields"].append({"name":"vibration_mm_s","type":["null","double"],"default":None})
    breaking=deepcopy(v1)
    breaking["fields"].append({"name":"required_calibration_id","type":"string"})
    wrong_unit=deepcopy(v1)  # same wire type: semantic change equally dangerous
    return v1,v2,breaking,wrong_unit


def resolve(record, writer, reader):
    from fastavro import schemaless_reader, schemaless_writer
    buffer=BytesIO()
    schemaless_writer(buffer,writer,record)
    size=buffer.tell()
    buffer.seek(0)
    return schemaless_reader(buffer,writer,reader),size


def run():
    from fastavro._read_common import SchemaResolutionError
    v1,v2,breaking,_=schemas()
    old={"event_id":"e1","pressure_bar":120.0}
    new={"event_id":"e2","pressure_bar":130.0,"vibration_mm_s":3.2}
    upgraded,old_size=resolve(old,v1,v2)
    downgraded,new_size=resolve(new,v2,v1)
    try:
        resolve(old,v1,breaking)
    except SchemaResolutionError:
        rejected=True
    else:
        rejected=False
    assert upgraded["vibration_mm_s"] is None and "vibration_mm_s" not in downgraded and rejected
    return {"v1_writer_v2_reader":upgraded,"v2_writer_v1_reader":downgraded,
            "incompatible_reader_rejected":rejected,"sample_avro_bytes":[old_size,new_size],
            "semantic_compatibility":"unit changes need a separate governed test even when wire types match"}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
