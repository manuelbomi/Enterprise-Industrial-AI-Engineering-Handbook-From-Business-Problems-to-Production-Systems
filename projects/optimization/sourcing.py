"""Supplier allocation: convert risk estimates into constrained decisions.

Illustrative calibrated late-delivery probabilities are *inputs*, not model
training results; volume 02 covers training/validation. Expected penalty is
linear per unit in this toy study; actual shipment disruption can be correlated.
"""
from __future__ import annotations
import json
from projects.optimization.model import Model

SUPPLIERS=(
    {"name":"low_cost","unit_usd":17,"capacity":100,"moq":20,"p_late":.34,"defect_rate":.018},
    {"name":"regional","unit_usd":20,"capacity":75,"moq":15,"p_late":.10,"defect_rate":.009},
    {"name":"backup","unit_usd":23,"capacity":65,"moq":10,"p_late":.05,"defect_rate":.005},
)
DEMAND=120
BUDGET=2520
LATE_PENALTY=18  # USD expected disruption penalty per late unit (illustrative)
SETUP=40        # USD ordering/admin cost each selected supplier


def build(weight=1., budget=BUDGET, required=DEMAND):
    if weight<0 or budget<0 or required<=0:
        raise ValueError("Invalid sourcing policy")
    model=Model()
    orders=[]; active=[]
    for s in SUPPLIERS:
        order=model.var(s["name"]+"_units",s["unit_usd"]+weight*LATE_PENALTY*s["p_late"],
                        upper=s["capacity"],integer=True)
        use=model.var(s["name"]+"_selected",SETUP,upper=1,integer=True)
        orders.append(order); active.append(use)
        model.row(s["name"]+"_maximum",{order:1,use:-s["capacity"]},upper=0)
        model.row(s["name"]+"_MOQ",{order:1,use:-s["moq"]},lower=0)
        # Diversification: no supplier provides over 60% of total required.
        model.row(s["name"]+"_concentration",{order:1},upper=.6*required)
    model.row("required_units",{i:1 for i in orders},lower=required,upper=required)
    model.row("two_sources",{i:1 for i in active},lower=2)
    model.row("budget",{**{i:s["unit_usd"] for i,s in zip(orders,SUPPLIERS)},
                        **{i:SETUP for i in active}},upper=budget)
    model.row("expected_defective_units",{i:s["defect_rate"] for i,s in zip(orders,SUPPLIERS)},
              upper=.013*required)
    return model,orders,active


def solve(weight=1.,budget=BUDGET,required=DEMAND):
    model,orders,active=build(weight,budget,required)
    x,info=model.solve()
    allocations={s["name"]:int(x[i]) for i,s in zip(orders,SUPPLIERS)}
    spend=sum(s["unit_usd"]*x[i] for i,s in zip(orders,SUPPLIERS))+SETUP*sum(x[i] for i in active)
    late=sum(s["p_late"]*x[i] for i,s in zip(orders,SUPPLIERS))
    defects=sum(s["defect_rate"]*x[i] for i,s in zip(orders,SUPPLIERS))
    return {"allocation":allocations,"procurement_usd":float(spend),"expected_late_units":float(late),
            "expected_defective_units":float(defects),"risk_adjusted_cost_usd":float(spend+late*LATE_PENALTY),
            "solver":info}


def run():
    baseline=solve(0.)
    risk_aware=solve(1.)
    # Sensitivity makes the procurement trade-off visible, rather than
    # claiming estimated risk is a hard delivery guarantee.
    return {"synthetic":True,"demand":DEMAND,"budget_usd":BUDGET,"assumed_late_penalty_usd":LATE_PENALTY,
            "cost_only":baseline,"risk_aware":risk_aware,
            "sensitivity":[dict(risk_weight=w,**solve(w)) for w in (.5,1.5,3.)]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
