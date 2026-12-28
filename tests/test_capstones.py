"""Offline integrated acceptance: each real vertical slice is exercised."""
import json
from pathlib import Path
import numpy as np
import pytest
from projects.capstones.common import AdvisoryLedger, metric, choose_threshold
from projects.capstones import maintenance, quality, inventory, supply_chain, lifecycle, warehouse, platform
from projects.optimization.inventory import evaluate, LOTS, STORAGE, BUDGET, UNIT_COST


def check_reviews(result):
    assert result["ledger"]["external_actions"]==0
    assert result["ledger"]["pending_human_review"]==result["ledger"]["deduplicated_retries"]
    json.dumps(result,allow_nan=False)


def test_ledger_replay_scope_and_conflict(tmp_path):
    p=tmp_path/"ledger.db"
    a=AdvisoryLedger(p)
    kwargs=dict(scope="A",event_id="e",kind="quality-review",model="v1",payload={"risk":.8})
    assert a.propose(**kwargs)=="pending"
    a=AdvisoryLedger(p)
    assert a.propose(**kwargs)=="duplicate"
    assert a.propose(**dict(kwargs,scope="B"))=="pending"
    assert a.count("A")==a.count("B")==1
    with pytest.raises(ValueError):a.propose(**dict(kwargs,payload={"risk":.1}))
    with pytest.raises(ValueError):a.propose(**dict(kwargs,kind="actuate"))


def test_metric_guards():
    with pytest.raises(ValueError):metric([0,1],[.5,np.nan],.5,50,500)
    with pytest.raises(ValueError):metric([0],[.1,.2],.5,50,500)
    assert metric([0,1],[.8,.7],.75,50,500)["error_cost_usd"]==550
    assert 0<=choose_threshold(np.array([0,1]),np.array([.1,.9]),50,500)<=1


def test_maintenance_integrated():
    r=maintenance.run();check_reviews(r)
    assert r["sizes"]==[300,100,150]
    assert set(r["holdout"])=={"prior","xgboost","lstm"}
    for name,m in r["holdout"].items():
        assert m["n"]==150 and m["threshold"]==r["validation"][name]["threshold"]
    assert r["ledger"]["pending_human_review"]==r["holdout"][r["policy_selected_on_validation"]]["reviews"]
    from projects.signal_iot.spectral import features
    with pytest.raises(ValueError):features(np.zeros(256))


def test_quality_integrated():
    r=quality.run();check_reviews(r)
    assert set(r["holdout"])=={"prior","opencv_tabular","tiny_cnn_sensor"}
    assert r["ledger"]["pending_human_review"]==r["holdout"][r["selected_on_validation"]]["reviews"]
    with pytest.raises(ValueError):quality.image_features(np.zeros((10,10),dtype=np.uint8),0)
    with pytest.raises(ValueError):quality.image_features(np.zeros((32,32),dtype=np.uint8),np.nan)


def test_inventory_integrated():
    r=inventory.run();check_reviews(r)
    for row in r["planning"]:
        for key in ("baseline_order","candidate_order"):
            q=np.array(row[key]);stock=np.array(row["stock"])
            assert q@UNIT_COST<=BUDGET+1e-6 and (q+stock).sum()<=STORAGE+1e-6
            assert np.all(q%LOTS==0)
    with pytest.raises(ValueError):evaluate([1,1,1],[0,0,0],[[4,4,4]])


def test_supply_chain_integrated():
    r=supply_chain.run();check_reviews(r)
    for key in ("probability_rank","constrained"):
        assert r["policy"][key]["orders"]<=20 and r["policy"][key]["spend_usd"]<=4000
    with pytest.raises(ValueError):supply_chain.constrained(np.array([float("nan")]),np.array([1]),np.array([2]),1,10)
    assert supply_chain.constrained(np.array([.2]),np.array([100]),np.array([50]),1,100).sum()==0


def test_lifecycle_integrated():
    r=lifecycle.run();check_reviews(r)
    for m in r["holdout"].values():
        assert 0<=m["empirical_90_interval_coverage"]<=1
    assert r["retrieval"]["allowed"]["citation"].startswith("north_demo-")
    assert r["retrieval"]["role_denied"]["status"]=="abstain"
    assert r["retrieval"]["action_denied"]["status"]=="abstain"


def test_warehouse_integrated():
    r=warehouse.run();check_reviews(r)
    assert r["fleet"]["prioritized_reservations"]["valid"]
    assert not r["fleet"]["independent_shortest_paths"]["valid"]
    assert r["recoverable_mission"]["reached_goal"] and not r["closed_aisle_mission"]["reached_goal"]
    assert r["closed_aisle_mission"]["denied_progressions"]==0
    assert r["recoverable_mission"]["denied_progressions"]==0


def test_platform_integrated():
    r=platform.run();check_reviews(r)
    assert r["restored_generation"]==3
    assert r["cross_scope_windows_blocked"]==2
    assert set(r["failure_gates"].values())=={"abstained"}
    assert r["maturity_early"]["division-a/candidate"]["matured"]==160
    assert r["maturity_final"]["division-a/candidate"]["matured"]==200
    assert len(r["stream"]["finalized_windows"])==4
    with pytest.raises(ValueError):platform.features(("wrong","site","asset",0,1,100),"division-a")


def test_telemetry_availability_and_conflict(tmp_path):
    from projects.capstones.common import TelemetryInbox
    inbox=TelemetryInbox(tmp_path/"inbox.db","A")
    assert inbox.append("A","pump",10,12,{"pressure":100})=="accepted"
    assert inbox.append("A","pump",10,12,{"pressure":100})=="duplicate"
    with pytest.raises(ValueError):inbox.as_of("A","pump",10,11)
    assert inbox.as_of("A","pump",10,12)=={"pressure":100}
    with pytest.raises(ValueError):inbox.as_of("B","pump",10,12)
    with pytest.raises(ValueError):inbox.append("A","pump",10,12,{"pressure":200})
