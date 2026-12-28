"""Continuous LP for warehouse-to-region shipment allocation.

Different from vehicle routing: allocate quantities across lanes, not the
sequence of individual stops. Integer supplies/demands produce an integral
network-flow solution for the simple transportation matrix, but adding
arbitrary side constraints can destroy that property.
"""
from __future__ import annotations
import json
import numpy as np
from projects.optimization.model import Model

SUPPLY=np.array([90,70,60.])
DEMAND=np.array([65,55,75.])
COST=np.array([[4,8,10],[7,3,6],[9,5,2.]]) # USD per shipment unit
LANE_LIMIT=np.array([[80,50,0],[60,70,65],[0,50,60.]]) # 0 = unavailable lane


def build():
    m=Model()
    cols={}
    for i in range(len(SUPPLY)):
        for j in range(len(DEMAND)):
            cols[i,j]=m.var(f"W{i+1}_R{j+1}_units",COST[i,j],upper=LANE_LIMIT[i,j])
    for i,cap in enumerate(SUPPLY):
        m.row(f"warehouse_{i+1}",{cols[i,j]:1 for j in range(len(DEMAND))},upper=cap)
    for j,need in enumerate(DEMAND):
        m.row(f"region_{j+1}",{cols[i,j]:1 for i in range(len(SUPPLY))},lower=need,upper=need)
    return m


def metrics(x):
    a=np.asarray(x,dtype=float).reshape(COST.shape)
    if (a< -1e-6).any() or (a-LANE_LIMIT>1e-6).any() or (a.sum(axis=1)-SUPPLY>1e-6).any() or not np.allclose(a.sum(axis=0),DEMAND):
        raise ValueError("Shipment plan violates capacity, demand or lane constraint")
    return {"shipment_matrix":a.tolist(),"total_cost_usd":float((COST*a).sum()),
            "unused_supply":(SUPPLY-a.sum(axis=1)).tolist()}


def run():
    model=build()
    # A feasible current plan; no claim this is an optimal legacy heuristic.
    baseline=np.array([[60,5,0],[5,45,20],[0,5,55.]])
    model.checked(baseline.ravel())
    solution,info=model.continuous_lp()
    model.checked(solution)
    return {"synthetic":True,"baseline":metrics(baseline),"optimized":dict(metrics(solution),solver=info),
            "supply":SUPPLY.tolist(),"demand":DEMAND.tolist(),"lane_cost_usd":COST.tolist(),
            "lane_capacity":LANE_LIMIT.tolist()}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
