"""Connect probabilistic forecasts to a periodic-review inventory policy.

This is a deliberately simple single-echelon lost-sales simulation:
no backorder, no capacity constraints, deterministic lead time, no supplier
minimum, no safety-critical availability guarantee. Volume 07 adds constrained
optimization. All demand/cost assumptions are synthetic.
"""
from __future__ import annotations
from dataclasses import dataclass
import json
import numpy as np
from projects.forecasting.data import generate, asof_series
from projects.forecasting.probabilistic import forecast_paths


@dataclass(frozen=True)
class Costs:
    holding: float = 2.0      # USD per ending on-hand unit per month
    lost_sale: float = 40.0  # USD contribution/penalty proxy per unmet unit
    order: float = 12.0      # USD fixed per replenishment order


def simulate_demands(demand, targets, lead=2, initial_on_hand=0, costs=Costs()):
    """Review at the beginning of each month, receive due orders, then order.

    Order-up-to S includes on-hand and open pipeline. Orders arrive at t+L,
    so one review interval + L months of forecast protection is conventional.
    Inventory position never uses the actual demand for the current month
    before ordering. Quantity is based on the supplied *as-of* targets.
    """
    demand=np.asarray(demand)
    targets=np.asarray(targets)
    if (demand.ndim!=1 or demand.shape!=targets.shape or not len(demand)
            or not np.isfinite(demand).all() or not np.isfinite(targets).all()
            or (demand<0).any() or (demand!=np.floor(demand)).any()
            or (targets<0).any() or type(lead)!=int or lead<1
            or not isinstance(initial_on_hand,(int,np.integer)) or initial_on_hand<0
            or not np.isfinite([costs.holding,costs.lost_sale,costs.order]).all()
            or min(costs.holding,costs.lost_sale,costs.order)<0):
        raise ValueError("Invalid demand, inventory, costs, lead or target")
    on_hand=int(initial_on_hand)
    pipeline={}
    rows=[]
    total_cost=0.
    stockout_periods=0
    for t,(need,target) in enumerate(zip(demand,targets)):
        arrivals=pipeline.pop(t,0)
        on_hand+=arrivals
        position=on_hand+sum(pipeline.values())
        qty=max(0,int(np.ceil(target))-position)
        if qty:
            pipeline[t+lead]=pipeline.get(t+lead,0)+qty
        sold=min(on_hand,int(need))
        lost=int(need)-sold
        on_hand-=sold
        stockout_periods+=int(lost>0)
        cost=costs.holding*on_hand+costs.lost_sale*lost+costs.order*int(qty>0)
        total_cost+=cost
        rows.append({"period":t,"demand":int(need),"arrivals":arrivals,"order":qty,"sold":sold,
                     "lost":lost,"on_hand":on_hand,"open_pipeline":sum(pipeline.values()),"cost":cost})
    demand_total=sum(r["demand"] for r in rows)
    sold_total=sum(r["sold"] for r in rows)
    # Terminal pipeline disclosed: finite horizon can favor one policy; use
    # longer pilot, terminal value and economic constraints in production.
    return {"demand":demand_total,"sold":sold_total,"lost":demand_total-sold_total,
            "fill_rate":sold_total/demand_total if demand_total else None,
            "stockout_periods":stockout_periods,"periods":len(rows),
            "ending_inventory":on_hand,"ending_pipeline":sum(pipeline.values()),
            "holding_unit_periods":sum(r["on_hand"] for r in rows),
            "orders_placed":sum(r["order"]>0 for r in rows),"ordered_units":sum(r["order"] for r in rows),
            "total_scenario_cost":float(total_cost),"trace":rows}


def targets_for(panel,sku,begin,end,lead,quantiles=(.7,.85,.95),seed=42):
    """Generate all order-up-to policies before simulating actual demand."""
    output={"trailing_mean":[]}
    output.update({str(q):[] for q in quantiles})
    for t in range(begin,end):
        history=asof_series(panel,sku,t)
        output["trailing_mean"].append(float(history[-12:].mean()*(lead+1)))
        paths=forecast_paths(panel,sku,t,lead+1,n_paths=500,seed=seed+t)
        # Quantile of the CORRELATED path total, not independently added P90s.
        totals=paths.sum(axis=1)
        for q in quantiles:
            output[str(q)].append(float(np.quantile(totals,q,method="higher")))
    return output


def aggregate(results):
    demand=sum(r["demand"] for r in results)
    sold=sum(r["sold"] for r in results)
    return {"demand":demand,"sold":sold,"lost":demand-sold,"fill_rate":sold/demand if demand else None,
            **{key:sum(r[key] for r in results) for key in
               ("stockout_periods","periods","ending_inventory","ending_pipeline","holding_unit_periods",
                "orders_placed","ordered_units","total_scenario_cost")}}


def evaluate(panel,begin,end,lead=2):
    policies={}
    for idx,(sku,s) in enumerate(panel.groupby("sku")):
        s=s.sort_values("period")
        demand=s.demand_units.to_numpy()[begin:end]
        # Shared initial position based on historical mean, never test demand.
        initial=int(np.ceil(asof_series(panel,sku,begin)[-12:].mean()*(lead+1)))
        for label,target in targets_for(panel,sku,begin,end,lead,seed=42+idx*100).items():
            result=simulate_demands(demand,target,lead,initial)
            policies.setdefault(label,[]).append(result)
    return {name:aggregate(results) for name,results in policies.items()}


def run():
    panel=generate()
    # Choose a quantile on separate validation months before final evaluation.
    val=evaluate(panel,60,72)
    choices=[p for p in val if p!="trailing_mean"]
    best=min(choices,key=lambda p:(val[p]["total_scenario_cost"],p))
    test=evaluate(panel,72,96)
    baseline=test["trailing_mean"]["total_scenario_cost"]
    selected=test[best]["total_scenario_cost"]
    return {"synthetic":True,"seed":42,"sku_count":panel.sku.nunique(),"lead_months":2,
            "review_interval_months":1,"cost_assumptions_usd":vars(Costs()),
            "validation_periods":[60,71],"test_periods":[72,95],"validation":val,
            "selected_policy":best,"test":test,
            "scenario_cost_difference_vs_baseline":float(baseline-selected)}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
