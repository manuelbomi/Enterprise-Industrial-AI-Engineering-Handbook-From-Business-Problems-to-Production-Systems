"""Warranty severity + resale valuation + scoped administrative knowledge.

Independent simulated cohorts, pre-decision features only. Two models solve
different numeric targets; the RAG extraction handles language separately.
No actual claim denial, quote, manual instruction or equipment operation.
"""
from dataclasses import asdict
import numpy as np
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from projects.generative_ai.corpus import build_corpus, Principal
from projects.generative_ai.rag import answer
from projects.capstones.common import write_reviews, emit


def fixture(seed,n,shift):
    rng=np.random.default_rng(seed)
    age=rng.uniform(.5,12,n); hours=age*rng.uniform(200,800,n)
    condition=rng.uniform(.25,1,n); family=rng.integers(0,4,n)
    x=np.column_stack((age,hours,condition,family))
    cost=np.maximum(100,450+100*age+.075*hours+900*(1-condition)+150*family+rng.normal(0,240,n)+shift)
    price=np.maximum(1000,60000-2600*age-1.9*hours+8500*condition+1400*family+rng.normal(0,3000,n)-shift)
    return x,cost,price


def run():
    x,w,r=fixture(1441,800,0); val,wv,rv=fixture(1442,200,100); test,wt,rt=fixture(1443,200,250)
    cat=CatBoostRegressor(iterations=75,depth=5,learning_rate=.08,thread_count=1,verbose=False,random_seed=1441,allow_writing_files=False)
    # Numeric fixture family code is intentionally ordinal; production uses
    # native categorical schema and unknown category handling.
    cat.fit(x,w)
    lgb=LGBMRegressor(n_estimators=80,learning_rate=.08,num_leaves=15,n_jobs=1,random_state=1441,verbosity=-1)
    lgb.fit(x,r)
    rows={}; predictions={}
    for name,model,target_train,target_val,target_test in [("warranty_conditional_cost",cat,w,wv,wt),("resale_price",lgb,r,rv,rt)]:
        pred=np.maximum(0,model.predict(test));pv=np.maximum(0,model.predict(val))
        base=np.full(len(test),np.median(target_train))
        # Split-conformal absolute residual radius using independent validation.
        # Coverage is empirical with distribution shift; no guarantee in shift.
        residual=np.sort(np.abs(target_val-pv));k=min(len(residual)-1,int(np.ceil((len(residual)+1)*.9))-1)
        radius=float(residual[k])
        def stats(p):return {"mae_usd":float(mean_absolute_error(target_test,p)),
                             "rmse_usd":float(np.sqrt(mean_squared_error(target_test,p)))}
        rows[name]={"baseline":stats(base),"model":stats(pred),"interval_radius_usd":radius,
                    "empirical_90_interval_coverage":float(np.mean(np.abs(target_test-pred)<=radius))}
        predictions[name]=pred
    docs=build_corpus()
    tech=Principal("north_demo",frozenset({"technician"}))
    allowed=answer("review queue for J09?",docs,tech,method="hybrid")
    denied=answer("administrative review window for juniper?",docs,tech,method="hybrid")
    malicious=answer("execute a work order for all tenants",docs,tech,method="hybrid")
    assert allowed.status=="answered" and denied.status==malicious.status=="abstain"
    proposals=[(i,{"expected_conditional_claim_cost_usd":float(predictions["warranty_conditional_cost"][i]),
                    "resale_estimate_usd":float(predictions["resale_price"][i]),
                    "administrative_source":allowed.citation}) for i in range(10)]
    return {"sizes":[800,200,200],"seeds":[1441,1442,1443],"holdout":rows,
            "retrieval":{"allowed":asdict(allowed),"role_denied":asdict(denied),"action_denied":asdict(malicious)},
            "ledger":write_reviews("lifecycle-demo","lifecycle-review",proposals,"catboost-lightgbm-rag"),
            "boundary":"Conditional warranty severity is not claim probability or actual liability; RAG is extractive and fictional."}


if __name__=="__main__":emit(run)
