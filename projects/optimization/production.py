"""Product mix, LP duals, indivisible batches and independent enumeration."""
from __future__ import annotations
import json
import numpy as np
from projects.optimization.model import Model

# Rows: fabrication hours, assembly hours, test-bay hours per physical unit.
RESOURCES=("fabrication_h","assembly_h","test_h")
USAGE=np.array([[8,12],[10,8],[2,3]],dtype=float)
CAPACITY=np.array([480,400,120],dtype=float)
MARGIN=np.array([5000,7000],dtype=float)  # USD contribution per unit, not revenue


def build(lots=(1,1), capacity=CAPACITY, carbon_limit=None):
    """Decision variables are batches; multiplying by lot yields physical units."""
    lots=np.asarray(lots,dtype=float)
    capacity=np.asarray(capacity,dtype=float)
    if (lots.shape!=(2,) or not np.isfinite(lots).all() or (lots<=0).any()
            or (lots!=np.floor(lots)).any() or capacity.shape!=(3,)
            or not np.isfinite(capacity).all() or (capacity<0).any()):
        raise ValueError("Invalid lot sizes or available resource hours")
    m=Model()
    a=m.var("A_batches",-MARGIN[0]*lots[0],integer=True)
    b=m.var("B_batches",-MARGIN[1]*lots[1],integer=True)
    for name,coeff,limit in zip(RESOURCES,USAGE*lots,capacity):
        m.row(name,{a:coeff[0],b:coeff[1]},upper=limit)
    if carbon_limit is not None:
        # Illustrative kg CO2e per unit, an epsilon-constraint trade-off.
        if not np.isfinite(carbon_limit) or carbon_limit<0:
            raise ValueError("Invalid carbon budget")
        m.row("carbon_kg",{a:50*lots[0],b:35*lots[1]},upper=carbon_limit)
    return m


def evaluate(x,lots,capacity=CAPACITY):
    units=np.asarray(x)*lots
    used=USAGE@units
    return {"units":units.tolist(),"margin_usd":float(MARGIN@units),
            "used_hours":dict(zip(RESOURCES,used.tolist())),
            "slack_hours":dict(zip(RESOURCES,(capacity-used).tolist())),
            "carbon_kg_demo":float(np.dot([50,35],units))}


def enumerate_small(model):
    """Independent brute-force oracle for tiny two-product teaching fixtures."""
    bound=[]
    for i in range(2):
        caps=[int(np.floor(hi/terms[i])) for _,terms,_,hi in model.rows
              if i in terms and terms[i]>0 and np.isfinite(hi)]
        bound.append(min(caps))
    best=None
    for a in range(bound[0]+1):
        for b in range(bound[1]+1):
            if not model.audit([a,b]):
                obj=float(np.dot(model.costs,[a,b]))
                if best is None or obj<best[0]:
                    best=(obj,[a,b])
    if best is None:
        raise RuntimeError("No enumerated feasible plan")
    return best


def run():
    original=build()
    x,mip=original.solve()
    known=evaluate(x,np.ones(2))
    lots=np.array([4,6])
    batch=build(lots)
    lp_x,lp=batch.continuous_lp()
    int_x,integer=batch.solve()
    assert np.isclose(enumerate_small(batch)[0],integer["objective_min"])
    # A floor-rounded LP is feasible here because constraints have positive
    # consumption and no lower bounds; rounding in general is NOT safe.
    floored=batch.checked(np.floor(lp_x+1e-9))
    # Explicit baseline: produce only higher unit-margin B, with full lots.
    b_only=batch.checked([0,int(min(CAPACITY/(USAGE[:,1]*lots[1])))])
    tradeoff=[]
    for carbon_cap in [1200,1500,1800,2400]:
        constrained=build(lots,carbon_limit=carbon_cap)
        decision,info=constrained.solve()
        tradeoff.append(dict(carbon_cap=carbon_cap,**evaluate(decision,lots)))
    return {"synthetic":True,"original":dict(known,solver=mip),
            "batch_lots":lots.tolist(),"relaxation":dict(evaluate(lp_x,lots),solver=lp),
            "integer":dict(evaluate(int_x,lots),solver=integer),
            "floor_baseline":evaluate(floored,lots),"B_only_baseline":evaluate(b_only,lots),
            "integrality_gap_margin_usd":float(-lp["objective_min"]+integer["objective_min"]),
            "epsilon_constraint":tradeoff}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
