"""Actual local Delta Lake and Iceberg commits, schema evolution and snapshots.

Use an isolated temporary path and local SQLite catalog. No object store,
remote catalog or multi-writer concurrency guarantee was tested.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory


def delta_demo(root: Path):
    import pyarrow as pa
    from deltalake import DeltaTable, write_deltalake

    path=str(root/"delta")
    schema=pa.schema([("tenant",pa.string()),("asset",pa.string()),("version",pa.int64()),
                      ("stock",pa.int64()),("deleted",pa.bool_())])
    def table(rows):
        return pa.Table.from_pylist(rows,schema=schema)
    def row(tenant,asset,version,stock,deleted=False):
        return dict(tenant=tenant,asset=asset,version=version,stock=stock,deleted=deleted)

    write_deltalake(path,table([row("A","part-1",1,10),row("B","part-1",1,99)]))
    d=DeltaTable(path)
    initial=d.version()
    # Input staging enforces one record per business key, avoiding ambiguous MERGE.
    stage=table([row("A","part-1",2,12),row("A","part-2",1,5)])
    def merge(source):
        records=source.to_pylist()
        keys=[(r["tenant"],r["asset"]) for r in records]
        if len(keys)!=len(set(keys)):
            raise ValueError("ambiguous source business key")
        # Compare same-version payloads before MERGE in this single-writer lab.
        # Production must fence the check against concurrent commits.
        current={(r["tenant"],r["asset"]):r for r in d.to_pyarrow_table(engine="datafusion").to_pylist()}
        for r,key in zip(records,keys):
            old=current.get(key)
            if old and old["version"]==r["version"] and any(old[k]!=r[k] for k in ("stock","deleted")):
                raise ValueError("conflicting same version")
        # Explicit condition prevents stale retry from overwriting newer value.
        return (d.merge(source=source,predicate="t.tenant = s.tenant AND t.asset = s.asset",
                        source_alias="s",target_alias="t")
                .when_matched_update_all(predicate="s.version > t.version")
                .when_not_matched_insert_all().execute())
    first=merge(stage)
    replay=merge(stage)
    assert first["num_target_rows_updated"]==1 and first["num_target_rows_inserted"]==1
    assert replay["num_target_rows_updated"]==0 and replay["num_target_rows_inserted"]==0
    try:
        merge(table([row("A","part-1",2,999)]))
    except ValueError:
        conflict_blocked=True
    else:
        raise AssertionError("conflicting revision accepted")
    # Retain tombstone version so the old event cannot recreate a deleted key.
    merge(table([row("A","part-1",3,None,True)]))
    stale=merge(table([row("A","part-1",2,12)]))
    assert stale["num_target_rows_updated"]==0
    before_evolution=d.version()
    # Strict by default; additive nullable field only after schema-review.
    extended=pa.Table.from_pylist([dict(row("A","part-3",1,8),supplier="S-01")],
                                schema=schema.append(pa.field("supplier",pa.string())))
    d=None  # reload after writer commits
    write_deltalake(path,extended,mode="append",schema_mode="merge")
    latest=DeltaTable(path)
    historic=DeltaTable(path,version=initial).to_pyarrow_table(engine="datafusion").to_pylist()
    current=sorted(latest.to_pyarrow_table(engine="datafusion").to_pylist(),key=lambda r:(r["tenant"],r["asset"]))
    assert len(historic)==2 and len(current)==4
    assert current[0]["deleted"] and current[0]["stock"] is None and current[0]["supplier"] is None
    assert current[-1]["tenant"]=="B" and current[-1]["stock"]==99
    return {"initial_version":initial,"before_evolution":before_evolution,
            "latest_version":latest.version(),"first_merge_inserted":first["num_target_rows_inserted"],
            "first_merge_updated":first["num_target_rows_updated"],
            "retry_inserted":replay["num_target_rows_inserted"],"retry_updated":replay["num_target_rows_updated"],
            "same_version_conflict_blocked":conflict_blocked,"stale_updated":stale["num_target_rows_updated"],"historical":historic,"current":current}


def iceberg_demo(root: Path):
    import pyarrow as pa
    from pyiceberg.catalog import load_catalog
    from pyiceberg.schema import Schema
    from pyiceberg.types import NestedField, StringType, LongType

    local=root/"iceberg-warehouse"
    local.mkdir()
    catalog=load_catalog("lab",type="sql",uri=f"sqlite:///{root/'catalog.sqlite'}",
                         warehouse=local.as_uri())
    catalog.create_namespace("industrial")
    schema=Schema(NestedField(1,"tenant",StringType(),required=False),
                  NestedField(2,"part",StringType(),required=False),
                  NestedField(3,"quantity",LongType(),required=False))
    table=catalog.create_table("industrial.inventory",schema=schema)
    table.append(pa.table({"tenant":["A","B"],"part":["p1","p1"],"quantity":pa.array([10,99],type=pa.int64())}))
    first=table.current_snapshot().snapshot_id
    with table.update_schema() as updater:
        updater.add_column("supplier",StringType())
    table.append(pa.table({"tenant":["A"],"part":["p2"],"quantity":pa.array([5],type=pa.int64()),
                           "supplier":["S-01"]}))
    last=table.current_snapshot().snapshot_id
    historic=table.scan(snapshot_id=first).to_arrow().to_pylist()
    current=sorted(table.scan().to_arrow().to_pylist(),key=lambda r:(r["tenant"],r["part"]))
    assert len(historic)==2 and len(current)==3
    assert current[0]["supplier"] is None and current[1]["supplier"]=="S-01"
    assert current[2]["quantity"]==99
    return {"snapshots":len(table.snapshots()),"initial_snapshot":first,"latest_snapshot":last,
            "schema_field_ids":{f.name:f.field_id for f in table.schema().fields},
            "historical":historic,"current":current}


def run(root: Path):
    return {"delta":delta_demo(root),"iceberg":iceberg_demo(root)}


if __name__=="__main__":
    with TemporaryDirectory(prefix="handbook-lakehouse-") as folder:
        print(json.dumps(run(Path(folder)),indent=2))
