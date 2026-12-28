"""Two-stage inventory MILP with budget, storage and order lots.

Volume 06 supplies per-SKU sample paths as of the decision origin. Here we
aggregate a three-month protection window into a *single* planning bucket.
Assume initial and ordered stock are available before bucket demand; this
does not represent receipt timing, backlogs or multi-period stock dynamics.
"""
from __future__ import annotations
import json
import numpy as np
from projects.optimization.model import Model
from projects.forecasting.data import generate, asof_series
from projects.forecasting.probabilistic import forecast_paths

SKUS=("dense-01","seasonal-01","lumpy-01")
LOTS=np.array([5,5,2])
UNIT_COST=np.array([9.,11.,14.])    # USD purchase per unit
HOLD=np.array([2.,3.,4.])           # USD leftover per unit in planning bucket
SHORT=np.array([38.,50.,70.])       # USD shortage penalty per unmet unit
BUDGET=1900.
STORAGE=240                       # unit slots, deliberately equal SKU sizes
WINDOW=3
TRAIN_SCENARIOS=40
EVAL_SCENARIOS=500
ORIGINS=(84,90)


def scenario_draws(panel,origin,n,seed):
    """Keep joint temporal paths within each SKU before sum.

    Separate RNG streams model independent SKU paths, NOT a fitted
    cross-SKU joint distribution. No realized future demand is passed in.
    """
    return np.column_stack([
        forecast_paths(panel,sku,origin,WINDOW,n_paths=n,seed=seed+i*1009).sum(axis=1)
        for i,sku in enumerate(SKUS)])


def initial_stock(panel,origin):
    """Same synthetic beginning stock across candidate decisions, historical only."""
    return np.ceil([asof_series(panel,sku,origin)[-12:].mean()*.6 for sku in SKUS]).astype(int)


def validate_inputs(scenarios,stock,budget,storage):
    d=np.asarray(scenarios,dtype=float); stock=np.asarray(stock,dtype=float)
    if (d.ndim!=2 or d.shape[1]!=len(SKUS) or not len(d) or not np.isfinite(d).all()
            or (d<0).any() or stock.shape!=(len(SKUS),) or not np.isfinite(stock).all()
            or (stock<0).any() or (stock!=np.floor(stock)).any() or not np.isfinite(budget)
            or budget<0 or not np.isfinite(storage) or storage<stock.sum()):
        raise ValueError("Invalid demand, stock, budget or storage")
    return d,stock


def plan(scenarios,stock,policy="expected",budget=BUDGET,storage=STORAGE,alpha=.9):
    """Optimize common first-stage order; per-scenario shortage/leftover recourse.

    Expected = sample average of costs; robust = worst cost on supplied
    finite scenarios; CVaR = average tail cost via an epigraph formulation.
    All strategies share the same hard budget and storage constraints.
    """
    d,stock=validate_inputs(scenarios,stock,budget,storage)
    if policy not in ("expected","robust","cvar") or not 0<alpha<1:
        raise ValueError("Invalid risk objective")
    model=Model(); n=len(d)
    purchase=[model.var(f"{sku}_lots",UNIT_COST[i]*LOTS[i] if policy=="expected" else 0,
                        integer=True,upper=int(storage//LOTS[i])) for i,sku in enumerate(SKUS)]
    model.row("procurement_budget",{p:UNIT_COST[i]*LOTS[i] for i,p in enumerate(purchase)},upper=budget)
    model.row("storage",{p:int(LOTS[i]) for i,p in enumerate(purchase)},upper=storage-stock.sum())
    # Robust worst-cost bound eta; CVaR eta is the VaR-like threshold.
    eta=model.var("cost_threshold",1.) if policy!="expected" else None
    for s,demand in enumerate(d):
        scenario_terms={p:UNIT_COST[i]*LOTS[i] for i,p in enumerate(purchase)}
        for i,sku in enumerate(SKUS):
            unmet=model.var(f"{s}_{sku}_shortage",SHORT[i]/n if policy=="expected" else 0)
            leftover=model.var(f"{s}_{sku}_leftover",HOLD[i]/n if policy=="expected" else 0)
            # available + shortage - leftover = demand. Positive cost makes
            # canonical recourse shortage=max(d-available, 0), etc.
            rhs=demand[i]-stock[i]
            model.row(f"balance_{s}_{sku}",{purchase[i]:int(LOTS[i]),unmet:1,leftover:-1},
                      lower=rhs,upper=rhs)
            scenario_terms.update({unmet:SHORT[i],leftover:HOLD[i]})
        if eta is not None:
            scenario_terms[eta]=-1.
            if policy=="cvar":
                excess=model.var(f"tail_excess_{s}",1/(n*(1-alpha)))
                scenario_terms[excess]=-1.
            model.row(f"risk_bound_{s}",scenario_terms,upper=0)
    x,info=model.solve()
    quantities=np.rint(x[purchase]*LOTS).astype(int)
    # Independent business-level audit and canonical as-if recourse.
    outcomes=evaluate(quantities,stock,d,budget,storage,alpha)
    target={"expected":"average_cost_usd","robust":"worst_cost_usd","cvar":"empirical_cvar_usd"}[policy]
    if not np.isclose(info["objective_min"],outcomes[target],rtol=1e-7,atol=1e-5):
        raise RuntimeError(f"Canonical cost disagrees with solver: {target}")
    return quantities,dict(info,training_risk_metric=target,training=outcomes)


def evaluate(order,stock,demand,budget=BUDGET,storage=STORAGE,alpha=.9):
    """Never reoptimize orders on evaluation outcomes."""
    d,stock=validate_inputs(demand,stock,budget,storage)
    q=np.asarray(order,dtype=float)
    if (q.shape!=stock.shape or not np.isfinite(q).all() or (q<0).any()
            or not np.allclose(q/LOTS,np.round(q/LOTS),atol=1e-7,rtol=0)
            or q@UNIT_COST>budget+1e-6 or (q+stock).sum()>storage+1e-6
            or not 0<alpha<1):
        raise ValueError("Order violates lot, budget, storage or risk definition")
    available=q+stock
    unmet=np.maximum(d-available,0)
    leftover=np.maximum(available-d,0)
    cost=q@UNIT_COST+unmet@SHORT+leftover@HOLD
    # Exact empirical CVaR by sorted tail mass including a fractional boundary.
    # Equivalent to minimum_eta eta + E[(cost-eta)+]/(1-alpha).
    descending=np.sort(cost)[::-1]; tail_mass=(1-alpha)*len(cost)
    whole=int(np.floor(tail_mass+1e-10)); fraction=max(0.,tail_mass-whole)
    tail=float(descending[:whole].sum()+fraction*descending[min(whole,len(cost)-1)])
    total_demand=float(d.sum())
    return {"n_scenarios":len(d),"order_units":q.astype(int).tolist(),"purchase_usd":float(q@UNIT_COST),
            "storage_units":float(available.sum()),"average_cost_usd":float(cost.mean()),
            "worst_cost_usd":float(cost.max()),"empirical_cvar_usd":tail/tail_mass,
            "fill_rate":float(1-unmet.sum()/total_demand) if total_demand else None,
            "average_unmet_units":float(unmet.sum(axis=1).mean()),
            "average_leftover_units":float(leftover.sum(axis=1).mean()),
            "mean_total_demand_units":float(d.mean(axis=0).sum())}


def run():
    panel=generate(); results=[]
    for origin in ORIGINS:
        start_stock=initial_stock(panel,origin)
        train=scenario_draws(panel,origin,TRAIN_SCENARIOS,42+origin)
        # Fresh random draws from same fitted conditional model are Monte
        # Carlo evaluation, not independent field data. Actual historical
        # held-out simulated outcomes are evaluated separately.
        fresh=scenario_draws(panel,origin,EVAL_SCENARIOS,842+origin)
        actual=np.array([[panel.loc[(panel.sku==sku)&(panel.period>=origin)&
                           (panel.period<origin+WINDOW),"demand_units"].sum() for sku in SKUS]])
        policies={}
        for label in ("mean_demand","expected","robust","cvar"):
            fit=train.mean(axis=0,keepdims=True) if label=="mean_demand" else train
            objective="expected" if label=="mean_demand" else label
            order,info=plan(fit,start_stock,objective)
            policies[label]={"order_units":order.tolist(),"solver":info,
                             "fresh_paths":evaluate(order,start_stock,fresh),
                             "heldout_actual":evaluate(order,start_stock,actual)}
        results.append({"origin":origin,"stock":start_stock.tolist(),"actual_units":actual[0].tolist(),
                        "policies":policies})
    return {"synthetic":True,"seed":42,"skus":list(SKUS),"window_months":WINDOW,
            "train_scenarios":TRAIN_SCENARIOS,"fresh_scenarios":EVAL_SCENARIOS,
            "budget_usd":BUDGET,"storage_units":STORAGE,"lots":LOTS.tolist(),
            "unit_cost_usd":UNIT_COST.tolist(),"short_cost_usd":SHORT.tolist(),
            "holding_cost_usd":HOLD.tolist(),"cvar_alpha":.9,"origins":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
