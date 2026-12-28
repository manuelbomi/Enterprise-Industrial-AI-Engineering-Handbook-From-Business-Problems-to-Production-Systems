"""Independent audits, exact oracles, as-of invariants and failure cases."""
from copy import deepcopy
import numpy as np
import pytest
from projects.optimization.model import Model
from projects.optimization import production, sourcing, workforce, transportation, interventions
from projects.optimization import inventory, scheduling, routing, queueing, mpc
from projects.forecasting.data import generate


def test_model_rejects_infeasible_and_fractional_values():
    m=Model(); x=m.var("boxes",-5,upper=3,integer=True)
    m.row("capacity",{x:2},upper=5)
    assert m.audit([2])==[]
    assert "integrality:boxes" in m.audit([1.5])
    assert "constraint:capacity" in m.audit([3])
    with pytest.raises(ValueError):
        m.checked([np.nan])
    with pytest.raises(ValueError):
        m.var("boxes")
    with pytest.raises(ValueError):
        m.row("wrong",{99:1},upper=1)
    result,info=m.solve()
    assert result.tolist()==[2]
    assert info["objective_min"]==-10


def test_solver_infeasible_must_not_return_plan():
    m=Model(); x=m.var("boxes",upper=1,integer=True)
    m.row("need",{x:1},lower=2)
    with pytest.raises(RuntimeError,match="status"):
        m.solve()
    with pytest.raises(RuntimeError,match="LP did not solve"):
        m.continuous_lp()


def test_production_optimum_lp_bound_and_enumeration():
    data=production.run()
    assert data["original"]["units"]==[15,30]
    assert data["original"]["margin_usd"]==285000
    assert data["integer"]["margin_usd"]==272000
    assert data["relaxation"]["margin_usd"]>data["integer"]["margin_usd"]>=data["floor_baseline"]["margin_usd"]
    for plan in data["epsilon_constraint"]:
        assert plan["carbon_kg_demo"]<=plan["carbon_cap"]
    assert production.enumerate_small(production.build((4,6)))[0]==-272000


def test_supplier_hard_constraints_and_infeasible_budget():
    result=sourcing.run()
    for key in ("cost_only","risk_aware"):
        p=result[key]
        assert sum(p["allocation"].values())==sourcing.DEMAND
        assert max(p["allocation"].values())<=.6*sourcing.DEMAND
        assert 2<=sum(x>0 for x in p["allocation"].values())
        assert p["procurement_usd"]<=sourcing.BUDGET
    assert result["risk_aware"]["risk_adjusted_cost_usd"]<=result["cost_only"]["risk_adjusted_cost_usd"]
    with pytest.raises(RuntimeError):
        sourcing.solve(budget=10)


def test_workforce_rest_coverage_and_qualification():
    result=workforce.solve()
    assert result["optimized"]["labor_usd"]<result["baseline"]["labor_usd"]
    broken=deepcopy(result["optimized"]["roster"])
    broken[0]["role"]="invalid_skill"
    with pytest.raises(ValueError):
        workforce.check(broken)
    model,_=workforce.build(max_assignments=1)
    with pytest.raises(RuntimeError):
        model.solve()


def test_transportation_flow_and_unavailable_lane():
    r=transportation.run()
    assert r["optimized"]["total_cost_usd"]==pytest.approx(635)
    a=np.asarray(r["optimized"]["shipment_matrix"])
    assert np.allclose(a.sum(axis=0),transportation.DEMAND)
    bad=a.copy(); bad[0,2]=1
    with pytest.raises(ValueError):
        transportation.metrics(bad)


def test_interventions_expected_value_and_budget():
    r=interventions.run()
    assert interventions.expected_net(interventions.CANDIDATES[0])==9000
    assert r["optimized"]["expected_net_usd"]>=r["probability_first"]["expected_net_usd"]
    assert r["optimized"]["spend_usd"]<=interventions.BUDGET
    assert r["fixed_plan_sensitivity"][0]["expected_net_usd"]<r["optimized"]["expected_net_usd"]


def test_inventory_asof_and_feasible_orders():
    panel=generate(); altered=panel.copy()
    altered.loc[altered.period>=84,"demand_units"]=999
    d=inventory.scenario_draws(panel,84,12,42)
    assert np.array_equal(d,inventory.scenario_draws(altered,84,12,42))
    stock=inventory.initial_stock(panel,84)
    assert np.array_equal(stock,inventory.initial_stock(altered,84))
    for policy in ("expected","robust","cvar"):
        q,info=inventory.plan(d,stock,policy)
        r=inventory.evaluate(q,stock,d)
        assert r["purchase_usd"]<=inventory.BUDGET and r["storage_units"]<=inventory.STORAGE
        assert (q%inventory.LOTS==0).all() and 0<=r["fill_rate"]<=1
        assert r[info["training_risk_metric"]]==pytest.approx(info["objective_min"])
    with pytest.raises(ValueError):
        inventory.evaluate([1,1,1],stock,d)


def test_inventory_risk_tail_known_values():
    # No initial stock/orders; first SKU shortage $38 per unit.
    d=np.array([[0,0,0],[1,0,0],[2,0,0],[3,0,0]])
    r=inventory.evaluate([0,0,0],[0,0,0],d,alpha=.625)
    # 1.5 samples in upper tail: (114 + .5*76)/1.5 = 101.333...
    assert r["empirical_cvar_usd"]==pytest.approx(152/1.5)
    assert r["average_cost_usd"]==57


def test_scheduling_baseline_and_invalid_operation():
    baseline=scheduling.serial_baseline()
    assert scheduling.check(baseline)["makespan_h"]==41
    broken=deepcopy(baseline); broken[0]["end_h"]+=1
    with pytest.raises(ValueError):
        scheduling.check(broken)


def test_cp_sat_schedule():
    pytest.importorskip("ortools")
    schedule,metrics=scheduling.optimize()
    assert scheduling.check(schedule)["weighted_tardiness_h"]==15
    assert metrics["solver_objective"]==metrics["best_bound"]


def test_routes_duplicate_and_capacity_rejected():
    exact=routing.exact_oracle()
    assert exact["travel_minutes"]==112
    with pytest.raises(ValueError):
        routing.evaluate([[1,1,6],[3,4,5]])
    with pytest.raises(ValueError):
        routing.evaluate([[1,6,2],[3,4,5]])  # second van payload 7 > 6


def test_routing_actual_search():
    pytest.importorskip("ortools")
    plan=routing.optimize()
    assert routing.evaluate([v["sites"] for v in plan["vehicles"]])["travel_minutes"]==plan["travel_minutes"]
    # Heuristic may vary by machine/library; must not beat enumerated optimum,
    # and should be no worse than the validated current fixture.
    assert 112<=plan["travel_minutes"]<=128


def test_queueing_formula_and_instability():
    assert queueing.mmc(9.,6.,2)["Wq_minutes"]==pytest.approx(12.8571428571)
    assert queueing.mmc(9.,6.,1)["stable"] is False
    with pytest.raises(ValueError):
        queueing.mmc(0,6,2)


def test_simpy_known_event_times():
    pytest.importorskip("simpy")
    a=np.array([0.,.5,2.]); s=np.array([1.,1.,1.])
    r=queueing.simulate(a,s,1,warmup=0.)
    assert r["parts"]==3
    assert r["mean_wait_min"]==pytest.approx(10) # waits 0, .5, 0 hours
    assert queueing.simulate(a,s,2,warmup=0.)["mean_wait_min"]==0


def test_mpc_terminal_state_and_infeasibility():
    r=mpc.run()
    assert r["mpc"]["end_buffer_kwh"]==pytest.approx(r["baseline"]["end_buffer_kwh"])
    assert r["mpc"]["input_kwh"]==pytest.approx(r["baseline"]["input_kwh"])
    assert r["mpc"]["total_cost_usd"]<r["baseline"]["total_cost_usd"]
    with pytest.raises(RuntimeError):
        mpc.plan(2.,[100.],[.1])


def test_pulp_pyomo_solver_equivalence():
    pytest.importorskip("pulp"); pytest.importorskip("pyomo.environ"); pytest.importorskip("highspy")
    from projects.optimization.solver_comparison import run
    result=run()
    assert all(v["margin_usd"]==272000 for v in result["solvers"].values())
