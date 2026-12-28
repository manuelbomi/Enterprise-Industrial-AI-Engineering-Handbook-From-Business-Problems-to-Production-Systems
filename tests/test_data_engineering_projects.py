"""Independent checks of data products and failure behavior on synthetic inputs.

The core modules remain optional for the base handbook. Actual Spark/Flink/Scala
jobs are separate module commands, not heavyweight default pytest fixtures.
"""
from dataclasses import replace
import json
from pathlib import Path
import sqlite3

import pytest

pytest.importorskip("jsonschema",reason="Install requirements-data-engineering.txt")
from projects.data_engineering import (cdc, contracts_lab as contract, edge_spool as edge,
                                       fixtures, medallion, publication, quality, recovery,
                                       schema_evolution, streaming, temporal_features as temporal)


@pytest.fixture
def sample():
    return streaming.make_event("gateway-a","e",10)


@pytest.mark.parametrize("field,value,reason",[
    ("pressure_bar",float("nan"),"invalid-number"),
    ("pressure_bar",True,"invalid-number"),
    ("pressure_bar",351,"schema-violation"),
    ("temperature_c",-41,"schema-violation"),
    ("schema_version",True,"unsupported-version"),
    ("schema_version",3,"unsupported-version"),
    ("tenant","division-b","scope-violation"),
    ("asset","unknown","scope-violation"),
    ("event_time",fixtures.START+100,"clock-violation"),
    ("event_time",float(fixtures.START+10),"invalid-event-time"),
    ("unknown_column",0,"schema-violation"),
])
def test_invalid_payload(sample,field,value,reason):
    row,outcome=contract.validate(replace(sample,payload={**sample.payload,field:value}))
    assert row is None and outcome==reason


def test_unknown_gateway_and_missing_field(sample):
    assert contract.validate(replace(sample,gateway="not-registered"))==(None,"untrusted-gateway")
    assert contract.validate(replace(sample,payload={k:v for k,v in sample.payload.items() if k!="asset"}))==(None,"schema-violation")


def test_versioned_migration(sample):
    v1,_=contract.validate(sample)
    v2,_=contract.validate(replace(sample,payload={**sample.payload,"schema_version":2,"vibration_rms_mm_s":3.0}))
    assert v1["vibration_rms_mm_s"] is None and v2["vibration_rms_mm_s"]==3.0
    assert v1["available_at"]==sample.received_at
    assert v1["payload_sha256"]!=v2["payload_sha256"]


def test_retry_and_cross_tenant_identity(sample):
    retry=replace(sample,received_at=sample.received_at+10)
    conflict=replace(retry,payload={**retry.payload,"pressure_bar":300})
    other=streaming.make_event("gateway-b","e",10,200)
    rows,reasons=contract.normalize([conflict,other,retry,sample])
    # Same trusted receipt timestamp for retry and conflict. First admitted
    # payload still remains the original, conflict is recorded rather than overwritten.
    assert len(rows)==2 and sorted(reasons)==["accepted","accepted","conflicting-identity","duplicate"]
    assert {r["tenant"] for r in rows}=={"division-a","division-b"}
    assert next(r for r in rows if r["tenant"]=="division-a")["available_at"]==sample.received_at


def test_fixture_reconciliation():
    result=contract.run()
    assert result["deliveries"]==487 and result["accepted"]==480
    assert sum(result["dispositions"].values())==487
    assert result["old_version_null_vibration"]==240


def test_bitemporal_and_tombstone():
    results=temporal.run()
    assert results["correct_feature"]==pytest.approx([15,20,130/3,55])
    assert results["leaky_latest_feature"]==[55]*4
    assert results["labels_with_incomplete_outcomes"]==[0,None,None,None]
    assert results["purged_train_test"]==[5,4,1]


def test_revision_changes_effective_time():
    rows=[temporal.Revision("A","p","e",100,100,1,10),
          temporal.Revision("A","p","e",999,200,2,20)]
    assert temporal.as_of(rows,"A","p",150)
    assert temporal.as_of(rows,"A","p",250)==[]  # newer revision removes old row from window
    with pytest.raises(ValueError):
        temporal.as_of([rows[0],replace(rows[0],value=20)],"A","p",150)


def test_label_horizon_and_confirmation():
    result=temporal.labels_at([("A","p",100),("B","p",100),("A","p",200)],
                              [("A","p",110,125)],30,150)
    assert result==[1,0,None]
    assert temporal.labels_at([("A","p",100)],[("A","p",110,155)],30,150)==[None]


def test_sql_matches_independent_oracle(tmp_path):
    pytest.importorskip("duckdb")
    pytest.importorskip("pyarrow")
    report=medallion.run(tmp_path)
    assert report["oracle_matches"]==28 and report["event_time_only_wrong_counts"]==27
    assert report["missing_decisions"]==4 and report["operations"]["units_conserved"]


def test_scd2_overlap_rejected():
    key=dict(tenant="A",site="p",asset="1")
    with pytest.raises(ValueError,match="overlapping"):
        medallion.validate_dimension_intervals([{**key,"valid_from":0,"valid_to":5},{**key,"valid_from":4,"valid_to":10}])


def test_cdc_crash_and_replay(tmp_path):
    m=cdc.Mirror(tmp_path/"m.sqlite")
    c=cdc.changes()
    try:
        m.apply(c[0])
        with pytest.raises(cdc.SimulatedCrash):
            m.apply(c[2],crash=True)
        assert m.next_offset("A")==1 and m.live("A")==[("po-1",20)]
    finally:
        m.close()
    m=cdc.Mirror(tmp_path/"m.sqlite")
    try:
        assert m.apply(c[2])=="applied"
        assert m.apply(c[2])=="replayed-offset"
        assert m.next_offset("A")==2 and m.live("A")==[("po-1",25)]
    finally:
        m.close()


def test_cdc_delete_does_not_resurrect():
    report=cdc.run()
    assert report["live_A"]==[("po-2",8)]
    assert report["live_B"]==[("po-1",100)]
    assert report["full_replay"]==["replayed-offset"]*7


@pytest.mark.parametrize("attack",["gap","cross-scope","offset-conflict","version-conflict"])
def test_cdc_invalid_record_no_mutation(tmp_path,attack):
    m=cdc.Mirror(tmp_path/"m.sqlite")
    base=cdc.changes()[0]
    try:
        m.apply(base)
        bad={"gap":replace(base,offset=3),"cross-scope":replace(base,offset=1,tenant="B"),
             "offset-conflict":replace(base,quantity=21),
             "version-conflict":replace(base,offset=1,quantity=21)}[attack]
        with pytest.raises(ValueError): m.apply(bad)
        assert m.next_offset("A")==1 and m.live("A")==[("po-1",20)]
    finally:
        m.close()


def test_stream_fixture_replay_and_late_data():
    result=streaming.run()
    assert result["dispositions"].count("late-for-reconciliation")==1
    assert result["dispositions"].count("duplicate")==1
    assert len(result["finalized_windows"])==4 and result["open_windows"]==2


def test_watermark_waits_for_all_partitions(tmp_path):
    p=streaming.WindowProcessor(tmp_path/"s.sqlite")
    try:
        p.process("gateway-a",0,streaming.make_event("gateway-a","e",100))
        assert p.watermark() is None
        p.process("gateway-b",0,streaming.make_event("gateway-b","e",20))
        assert p.watermark()==fixtures.START-10
        # Invalid future event cannot advance a partition watermark.
        wrong=streaming.make_event("gateway-b","bad",1000,receipt=30)
        assert p.process("gateway-b",1,wrong)=="clock-violation"
        assert p.watermark()==fixtures.START-10
    finally: p.close()


def test_stream_partition_gap_and_checkpoint_change(tmp_path,sample):
    path=tmp_path/"s.sqlite"
    p=streaming.WindowProcessor(path)
    try:
        with pytest.raises(ValueError): p.process("gateway-a",1,sample)
        assert p.process("gateway-a",0,sample)=="accepted"
        with pytest.raises(ValueError):
            p.process("gateway-a",0,replace(sample,received_at=sample.received_at+1))
        assert p.process("gateway-b",0,sample)=="partition-scope"
    finally: p.close()
    with pytest.raises(ValueError,match="policy mismatch"):
        streaming.WindowProcessor(path,width=120)


def test_stream_exact_watermark_boundary(tmp_path):
    p=streaming.WindowProcessor(tmp_path/"s.sqlite")
    try:
        for gateway in ("gateway-a","gateway-b"):
            p.process(gateway,0,streaming.make_event(gateway,"e",90))
        assert p.watermark()==fixtures.START+60
        assert p.process("gateway-a",1,streaming.make_event("gateway-a","late",60,receipt=100))=="late-for-reconciliation"
    finally: p.close()


def test_layout_predicate_parity(tmp_path):
    pytest.importorskip("duckdb")
    pytest.importorskip("pyarrow")
    from projects.data_engineering import layout_benchmark
    result=layout_benchmark.run(tmp_path,days=6,per_day=1500)["results"]
    assert result["unpartitioned"]["count"]==result["partitioned"]["count"]==1500
    assert result["unpartitioned"]["mean_pressure"]==pytest.approx(result["partitioned"]["mean_pressure"])
    assert result["partitioned"]["candidate_file_bytes"]<result["unpartitioned"]["candidate_file_bytes"]


def test_avro_reader_writer_compatibility():
    pytest.importorskip("fastavro")
    result=schema_evolution.run()
    assert result["incompatible_reader_rejected"] and result["v1_writer_v2_reader"]["vibration_mm_s"] is None


def test_actual_delta_and_iceberg(tmp_path):
    pytest.importorskip("deltalake")
    pytest.importorskip("pyiceberg")
    pytest.importorskip("sqlalchemy")
    from projects.data_engineering import lakehouse
    result=lakehouse.run(tmp_path)
    assert result["delta"]["retry_updated"]==0 and result["delta"]["same_version_conflict_blocked"]
    assert result["iceberg"]["snapshots"]==2 and result["iceberg"]["schema_field_ids"]["supplier"]==4


def test_quality_outage_and_empty_data():
    report=quality.run()
    assert report["clean"]["publish_gate"] is True
    assert report["degraded"]["publish_gate"] is False
    assert report["degraded"]["missing"]==10
    assert report["degraded"]["scope_health"]["division-a/plant-1/pump-01"]["latest_age_seconds"]==790
    assert quality.profile([],120,fixtures.START+100)["publish_gate"] is False


def test_duplicate_sampling_slot_is_not_green(sample):
    two=replace(sample,payload={**sample.payload,"event_id":"other"})
    result=quality.profile([sample,two],1,fixtures.START+100)
    assert result["duplicate_sample_slots"]==1 and not result["publish_gate"]


def test_publication_gate_rollback_and_auth():
    report=publication.run()
    assert report["first_quality_pass"] and not report["bad_quality_pass"]
    assert report["denied_attempts"]==5 and report["generation"]==3
    assert report["rollback_version"]=="v1"


def test_publication_blocks_tampered_candidate(tmp_path):
    cat=publication.Catalog(tmp_path/"catalog.sqlite")
    tenant="division-a"; now=fixtures.START+1000
    prod=publication.Principal("engineer",tenant,"producer")
    review=publication.Principal("steward",tenant,"steward")
    ops=publication.Principal("operator",tenant,"operator")
    consumer=publication.Principal("consumer",tenant,"consumer")
    good=[d for d in fixtures.make_deliveries(samples=10,inject_faults=False) if d.gateway=="gateway-a"]
    try:
        h,ok=cat.stage(prod,"v1",good,20,now+100,now)
        assert ok
        cat.approve(review,"v1",h,now)
        cat.activate(ops,"v1",0,now)
        # privileged DB tamper to exercise hash gate (not adversary-proof signature).
        cat.db.execute("UPDATE versions SET body=body||' ' WHERE tenant=? AND version='v1'",(tenant,))
        with pytest.raises(PermissionError): cat.read(consumer,now)
        with pytest.raises(PermissionError): cat.activate(ops,"v1",1,now)
    finally: cat.close()


def test_publication_rejects_mixed_scope(tmp_path):
    cat=publication.Catalog(tmp_path/"catalog.sqlite")
    try:
        with pytest.raises(PermissionError):
            cat.stage(publication.Principal("engineer","division-a","producer"),"v1",
                      fixtures.make_deliveries(samples=10),20,fixtures.START+2000,fixtures.START+1000)
        assert not cat.db.execute("SELECT * FROM versions").fetchall()
    finally: cat.close()


def test_edge_capacity_ack_loss_and_tamper():
    result=edge.run()
    assert result["enqueue_results"]==[True,True,True,False]
    assert result["tamper_denied"] and result["unique_sink_records"]==3
    assert result["restart_ack_results"][0]=="duplicate-ack"


def test_edge_wrong_ack_does_not_remove_pending(tmp_path,sample):
    e=edge.Edge(tmp_path/"edge.sqlite",b"ephemeral-test-key")
    try:
        assert e.enqueue(sample)
        with pytest.raises(ValueError): e.acknowledge(0,"wrong")
        assert len(e.pending())==1
    finally: e.close()


def test_restore_replay_and_corruption():
    result=recovery.run()
    assert result["corrupt_snapshot_rejected"] and result["matches_active"]
    assert result["source_records_after_snapshot"]==3
