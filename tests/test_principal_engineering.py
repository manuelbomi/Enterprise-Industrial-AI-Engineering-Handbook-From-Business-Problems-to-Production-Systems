import math
import pytest
from projects.principal_engineering.economics import (
    Maintenance,evaluate_cashflows,inventory_value,conversion_margin,maintenance_sensitivity,
)
from projects.principal_engineering.portfolio import Initiative,select_portfolio
from projects.principal_engineering.sourcing import Option,compare,REQUIRED_GATES
from projects.principal_engineering.pilot import Pair,simulate,analyze
from projects.principal_engineering.kpis import oee,inventory_turns
from projects.principal_engineering.demo import run


def test_finance_known_arithmetic():
    m=Maintenance(100,1000,.5,.8,.5,100,50,1000).annual_cash()
    assert m["expected_prevented_incidents"]==20
    assert m["net_operating_cash_usd"]==14000
    f=evaluate_cashflows(100,[60,60],0)
    assert f=={"npv_usd":20,"undiscounted_net_usd":20,"simple_roi":.2,"payback_years":pytest.approx(1+40/60)}
    assert evaluate_cashflows(100,[110],.1)["npv_usd"]==pytest.approx(0)
    assert evaluate_cashflows(100,[-10,50],0)["payback_years"] is None
    assert evaluate_cashflows(0,[5],.1)["simple_roi"] is None


@pytest.mark.parametrize("case",[
    Maintenance(100,1000,1.1,.8,.5,100,50,1000),
    Maintenance(100,1000,.5,-.8,.5,100,50,1000),
    Maintenance(100,float("nan"),.5,.8,.5,100,50,1000),
])
def test_finance_invalid_inputs(case):
    with pytest.raises(ValueError): case.annual_cash()


def test_inventory_and_incrementality():
    assert inventory_value(50_000_000,.1,.22)=={
        "one_time_working_capital_usd":5_000_000,"annual_carrying_cash_usd":1_100_000}
    assert conversion_margin(1000,.01,200,300)==1700
    assert conversion_margin(1000,-.01,200,300)==-2300
    with pytest.raises(ValueError): inventory_value(100,1.2,.1)
    with pytest.raises(ValueError): evaluate_cashflows(100,[10],-1)


def test_scenario_replay():
    a=maintenance_sensitivity(13,100)
    assert a==maintenance_sensitivity(13,100)
    assert a["p10_npv_usd"]<=a["median_npv_usd"]<=a["p90_npv_usd"]
    assert 0<=a["fraction_npv_negative"]<=1


def test_portfolio_dependency_and_hard_gate():
    projects=[Initiative("platform",2,1,-1),Initiative("vision",3,2,6,("platform",)),
              Initiative("blocked",1,1,100,(),False),Initiative("forecast",2,2,3)]
    # Independently checked by hand: platform+vision=5 value, forecast=3,
    # vision without platform impossible, blocked cannot win.
    p=select_portfolio(projects,5,3)
    assert p["selected"]==["platform","vision"] and p["npv_kusd"]==5
    assert select_portfolio(projects,2,2)["selected"]==["forecast"]
    assert select_portfolio(projects,0,0)["selected"]==[]


def test_portfolio_cycles_and_duplicates():
    with pytest.raises(ValueError):
        select_portfolio([Initiative("a",1,1,2,("b",)),Initiative("b",1,1,2,("a",))],10,10)
    with pytest.raises(ValueError):
        select_portfolio([Initiative("a",1,1,2),Initiative("a",1,1,2)],10,10)


def test_sourcing_security_not_compensatory():
    good={g:True for g in REQUIRED_GATES}
    scores={"fit":2,"operability":2}
    a=Option("build",100,(100,),10,good,scores)
    b=Option("cheap",0,(1,),0,dict(good,security=None),{"fit":5,"operability":5})
    rows=compare([b,a],{"fit":.5,"operability":.5},0)
    assert rows[0]["option"]=="build" and rows[0]["discounted_tco_usd"]==210
    assert not rows[1]["eligible"] and rows[1]["blockers"]==["security"]
    with pytest.raises(ValueError): compare([a],{"fit":.5,"operability":.6})
    with pytest.raises(ValueError): compare([a,Option("other",100,(100,100),10,good,scores)],
                                           {"fit":.5,"operability":.5})


def test_pilot_exact_oracle_and_null():
    pairs=[Pair("a",20,10,20,20),Pair("b",20,10,20,20)]
    result=analyze(pairs,bootstrap_draws=100)
    assert result["effect_scrap_per_1000"]==-10
    # Four possible sign patterns, two equally extreme.
    assert result["exact_randomization_p"]==.5
    assert result["bootstrap_pair_interval_95"]==[-10,-10]
    null=[Pair("a",20,20,20,20),Pair("b",20,20,20,20)]
    assert analyze(null,bootstrap_draws=20)["exact_randomization_p"]==1
    with pytest.raises(ValueError): analyze([pairs[0],pairs[0]])
    with pytest.raises(ValueError): analyze([Pair("a",20,-1,20,20),pairs[1]])


def test_kpis():
    assert oee(480,420,.5,760,722)["oee"]==pytest.approx(361/480)
    assert inventory_turns(120,50)==2.4
    with pytest.raises(ValueError): oee(480,420,1,760,722)
    with pytest.raises(ValueError): inventory_turns(120,0)


def test_full_case_reproducible():
    a=run()
    assert a==run()
    assert a["pilot"]["pairs"]==12
    assert a["pilot_review"]["status"]=="HOLD"
    assert "insufficient matched pairs" in a["pilot_review"]["blockers"]
    assert a["portfolio"]["investment_kusd"]<=300
    assert a["portfolio"]["engineer_months"]<=15
    assert "unapproved-autonomy" not in a["portfolio"]["selected"]
    assert all(r["option"]!="buy" or not r["eligible"] for r in a["sourcing"])
    assert math.isfinite(a["maintenance_financials"]["npv_usd"])


def test_planning_and_review_fail_closed():
    from projects.principal_engineering.pilot import planning_pairs,review_pilot
    assert planning_pairs(5,8)==21
    r={"pairs":12,"effect_scrap_per_1000":-8,"bootstrap_pair_interval_95":[-10,-6]}
    required={g:True for g in ("site_safety","security","quality_escape","workflow_acceptance","data_rights")}
    assert review_pilot(r,5,{},minimum_pairs=12)["status"]=="HOLD"
    assert review_pilot(r,5,required,minimum_pairs=12)["status"]=="ELIGIBLE_FOR_INDEPENDENT_REVIEW"
    assert review_pilot(r,7,required,minimum_pairs=12)["status"]=="HOLD"
    assert review_pilot(r,5,required,minimum_pairs=13)["status"]=="HOLD"
    with pytest.raises(ValueError): planning_pairs(0,8)
