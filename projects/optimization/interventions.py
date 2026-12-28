"""Budgeted maintenance/expedite decision: a 0-1 knapsack.

Model probabilities, costs and prevention probabilities are assumptions.
This only ranks non-safety-critical optional interventions for review;
mandatory safety maintenance is outside optimizer scope.
"""
from __future__ import annotations
import json
import numpy as np
from projects.optimization.model import Model

# ID, predicted event probability, avoided loss if prevention works ($),
# estimated conditional prevention effectiveness, intervention spend ($), crew hours.
CANDIDATES=(("pump-A",.80,25000,.60,3000,4),("pump-B",.50,60000,.50,4500,6),
            ("pump-C",.30,35000,.75,2000,3),("pump-D",.65,12000,.50,1500,3),
            ("pump-E",.18,90000,.40,4000,5))
BUDGET=8000
HOURS=10


def expected_net(row,efficiency_factor=1.):
    _,prob,loss,effect,cost,_=row
    if not 0<=prob<=1 or not 0<=effect*efficiency_factor<=1 or min(loss,cost)<0:
        raise ValueError("Invalid assumed probability, effectiveness or cost")
    return prob*loss*effect*efficiency_factor-cost


def build(efficiency_factor=1.):
    m=Model()
    for row in CANDIDATES:
        m.var(row[0],-expected_net(row,efficiency_factor),upper=1,integer=True)
    m.row("budget_usd",{i:r[4] for i,r in enumerate(CANDIDATES)},upper=BUDGET)
    m.row("crew_hours",{i:r[5] for i,r in enumerate(CANDIDATES)},upper=HOURS)
    return m


def metrics(decision,eff=1.):
    model=build(eff); x=model.checked(decision)
    return {"selected":[r[0] for i,r in enumerate(CANDIDATES) if x[i]>.5],
            "spend_usd":float(np.dot(x,[r[4] for r in CANDIDATES])),
            "crew_hours":float(np.dot(x,[r[5] for r in CANDIDATES])),
            "expected_net_usd":float(np.dot(x,[expected_net(r,eff) for r in CANDIDATES]))}


def probability_baseline():
    """Allocate to highest probability first if positive benefit and fits."""
    model=build(); plan=np.zeros(len(CANDIDATES))
    for i in sorted(range(len(CANDIDATES)),key=lambda i:-CANDIDATES[i][1]):
        candidate=plan.copy(); candidate[i]=1
        if expected_net(CANDIDATES[i])>0 and not model.audit(candidate):
            plan=candidate
    return plan


def run():
    model=build(); x,info=model.solve()
    # Sensitivity of already selected plans; do not pretend that assumed
    # intervention effect is causal evidence from a predictive model.
    return {"synthetic":True,"inputs":[dict(id=r[0],probability=r[1],loss_usd=r[2],
                   prevention_effect=r[3],cost_usd=r[4],crew_hours=r[5],
                   assumed_net_usd=expected_net(r)) for r in CANDIDATES],
            "probability_first":metrics(probability_baseline()),"optimized":dict(metrics(x),solver=info),
            "fixed_plan_sensitivity":[dict(effect_factor=f,**metrics(x,f)) for f in (.5,.75,1.)]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
