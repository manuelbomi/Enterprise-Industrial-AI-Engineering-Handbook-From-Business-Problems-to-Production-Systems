"""Independently specified controls and negative cases for Volume 15."""
import json
from dataclasses import replace
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from projects.field_reference.diagnostics import (
    FeatureRecord, feature_issues, partition_issues, service_slo, queue_pressure, decision_parity,
)
from projects.field_reference.search import search, CATALOG
from projects.field_reference.fault_lab import run


@pytest.mark.parametrize("change, expected", [
    ({"available_s": 12.1}, ["not available at decision"]),
    ({"available_s": 9}, ["not available at decision"]),
    ({"unit":"psi"}, ["wrong unit"]),
    ({"value":float("inf")}, ["invalid measurement"]),
    ({"value":True}, ["invalid measurement"]),
    ({"decision_s":float("nan")}, ["invalid timestamp"]),
    ({"decision_s":100}, ["stale measurement"]),
    ({}, []),
])
def test_contract(change, expected):
    record = replace(FeatureRecord("A","1",10,11,12,100,"bar"), **change)
    assert feature_issues([record], unit="bar", lower=0, upper=300, max_age_s=5) == expected


def test_same_packet_repeat_and_conflict():
    record = FeatureRecord("A","1",10,11,12,100,"bar")
    policy = dict(unit="bar",lower=0,upper=300,max_age_s=5)
    assert feature_issues([record,record],**policy) == []
    assert feature_issues([record,replace(record,value=101)],**policy) == ["conflicting replay"]
    assert feature_issues([],**policy) == ["empty evidence"]


def test_purged_split():
    assert partition_issues([("A",1)],[("B",9)],horizon_s=7) == []
    assert partition_issues([("A",1)],[("A",8)],horizon_s=7) == ["asset overlap","label horizon overlap"]


def test_percentile_not_slo():
    result = service_slo([20]*95+[120]*5,[True]*100,deadline_ms=100,target=.99)
    assert result["p95_ms"] == 20
    assert result["bad"] == 5 and result["budget_burn"] == pytest.approx(5)
    assert not result["meets_target"]


def test_fast_errors_count():
    assert service_slo([1,1],[True,False],deadline_ms=100,target=.99)["bad"] == 1


@pytest.mark.parametrize("latencies,success", [([],[]),([1],[1]),([float("nan")],[True]),([1,2],[True])])
def test_invalid_slo(latencies,success):
    with pytest.raises(ValueError):
        service_slo(latencies,success,deadline_ms=100,target=.99)


def test_queue_and_parity():
    assert queue_pressure(60,40,2,6)["little_law_seconds"] == pytest.approx(.1)
    assert queue_pressure(80,40,2,6)["little_law_seconds"] is None
    assert queue_pressure(0,40,2,0)["little_law_seconds"] is None
    result = decision_parity({"a":.51},{"a":.49},threshold=.5,tolerance=.03)
    assert result["decision_flips"] == 1 and not result["pass"]
    with pytest.raises(ValueError):
        decision_parity({"a":.51},{"b":.51},threshold=.5,tolerance=.03)


def test_catalog_and_links():
    rows = json.loads(CATALOG.read_text())
    assert {r["volume"] for r in rows} == set(range(1,16))
    root = CATALOG.parents[2]
    assert all((root/r["guide"]).is_file() for r in rows)
    assert search("vision",volume=5)[0]["volume"] == 5
    assert search("latency",volume=11)[0]["volume"] == 11
    assert search("nonsenseword") == []
    assert search("vision",volume=1) == []


def test_diagrams_parse():
    for diagram in (CATALOG.parent/"diagrams").glob("*.svg"):
        assert ET.parse(diagram).getroot().tag.endswith("svg")


def test_fault_exercise():
    report = run()
    assert report["cases"] == 32 and report["passed"] == 32 and report["failed"] == 0
    assert report["external_actions"] == 0
    cases = {row["case"]:row for row in report["trace"]}
    assert cases["robot nominal simulated step"]["observed"] is True
    assert cases["robot communication lost"]["observed"] is False
    assert cases["robot healthy still latched"]["observed"] is False
    assert cases["knowledge permission denied"]["observed"] == "abstain"
    assert cases["transport eligible message"]["observed"] == {"pressure_bar":190}
