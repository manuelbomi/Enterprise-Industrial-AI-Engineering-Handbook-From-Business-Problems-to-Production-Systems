"""Purchase order features → RF probability calibration → constrained expedite proposals.

Synthetic independent orders in three chronological cohorts. Simulated common
potential-outcome draw makes a paired policy comparison possible, not a field
causal estimate; real expediting effectiveness must be established separately.
"""
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from projects.optimization.model import Model
from projects.capstones.common import metric, choose_threshold, write_reviews, emit


def fixture(seed,n,shift):
    rng=np.random.default_rng(seed)
    x=np.column_stack((rng.uniform(1,30,n),rng.uniform(0,1,n),rng.uniform(0,1,n)))
    # Lead days, known historical supplier load, order criticality.
    p=1/(1+np.exp(-(-2.8+.065*x[:,0]+2.2*x[:,1]+shift)))
    return x,rng.random(n)<p,rng.random(n),rng.integers(100,350,n),rng.integers(600,2400,n)


def constrained(prob,cost,loss,max_orders,budget):
    if (not len(prob) or not (len(prob)==len(cost)==len(loss)) or not np.isfinite(prob).all()
            or np.any((prob<0)|(prob>1)) or not np.isfinite(cost).all() or not np.isfinite(loss).all()
            or np.any(cost<0) or np.any(loss<0) or max_orders<0 or budget<0):
        raise ValueError("invalid intervention inputs")
    m=Model()
    cols=[m.var(f"expedite-{i}",float(cost[i]-.6*prob[i]*loss[i]),upper=1,integer=True)
          for i in range(len(prob))]
    m.row("staff_capacity",{c:1 for c in cols},upper=max_orders)
    m.row("expedite_budget",{c:float(cost[i]) for i,c in enumerate(cols)},upper=budget)
    result,_=m.solve()
    d=np.rint(result[cols]).astype(int)
    if d.sum()>max_orders or d@cost>budget+1e-6:raise RuntimeError("infeasible proposal")
    return d


def run():
    train,y,_,_,_=fixture(1431,800,0)
    val,vy,_,_,_=fixture(1432,300,.15)
    test,ty,u,cost,loss=fixture(1433,160,.3)
    rf=RandomForestClassifier(n_estimators=70,max_depth=5,min_samples_leaf=8,n_jobs=1,random_state=1431).fit(train,y)
    # First half of validation is calibration, second is policy selection.
    # Independent order IDs; final shifted test remains unseen.
    raw_val=rf.predict_proba(val)[:,1]; raw_test=rf.predict_proba(test)[:,1]
    calibration=LogisticRegression().fit(raw_val[:150,None],vy[:150])
    calibrated=calibration.predict_proba(raw_test[:,None])[:,1]
    val_cal=calibration.predict_proba(raw_val[150:,None])[:,1]
    prior=np.full(len(test),y.mean())
    metrics={}
    for name,pv,pt in [("prior",np.full(150,y.mean()),prior),("rf_raw",raw_val[150:],raw_test),("rf_calibrated",val_cal,calibrated)]:
        t=choose_threshold(vy[150:].astype(int),pv,100,600)
        metrics[name]=metric(ty.astype(int),pt,t,100,600)
    chosen=constrained(calibrated,cost,loss,20,4000)
    # Heuristic ranks probability, accepting only if same budget/capacity.
    simple=np.zeros(len(test),dtype=int)
    for i in np.argsort(-calibrated):
        if simple.sum()<20 and simple@cost+cost[i]<=4000:simple[i]=1
    def realized(d):
        avoided=(d==1)&ty&(u<.6)
        return {"orders":int(d.sum()),"spend_usd":int(d@cost),"simulated_avoided_delays":int(avoided.sum()),
                "simulated_total_cost_usd":int(d@cost+np.sum(loss*ty*(~avoided)))}
    return {"sizes":[800,300,160],"seeds":[1431,1432,1433],"holdout":metrics,
            "policy":{"none":realized(np.zeros(len(test),dtype=int)),"probability_rank":realized(simple),"constrained":realized(chosen)},
            "ledger":write_reviews("supply-demo","supplier-review",[(i,{"probability":float(calibrated[i]),"expedite_cost_usd":int(cost[i])}) for i in np.flatnonzero(chosen)],"rf-calibrated-milp"),
            "note":"Constant .6 intervention effectiveness is a hypothetical causal assumption."}


if __name__=="__main__":emit(run)
