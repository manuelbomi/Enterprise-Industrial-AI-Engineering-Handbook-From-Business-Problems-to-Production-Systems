"""Direct multi-horizon XGBoost forecasting with future-known covariates.

A global model pools learning across SKUs. It is different from recursively
using a one-step prediction as the next input. Every training target must
have matured before the as-of cutoff.
"""
from __future__ import annotations
import json
import time
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from projects.forecasting.data import (generate, SEGMENTS, VALIDATION_ORIGINS, TEST_ORIGINS,
                                       HORIZON, SEASON)
from projects.forecasting.evaluation import naive_scale, summary, metrics_by_segment


def features(history, planned_promotion, target_period, lead, segment):
    """Features available at issuance, plus declared future-known covariates."""
    y=np.asarray(history,dtype=float)
    if len(y)<12 or segment not in SEGMENTS or lead<1 or planned_promotion not in (0,1):
        raise ValueError("Need 12 months, recognized segment and known promotion plan")
    # target_period is calendar-relative; no actual future demand is read.
    return np.r_[y[-12:],y[-3:].mean(),y[-6:].mean(),y[-12:].mean(),
                 y[-12:].std(),np.mean(y[-12:]>0),lead,target_period,
                 np.sin(2*np.pi*target_period/SEASON),np.cos(2*np.pi*target_period/SEASON),
                 planned_promotion,[int(segment==s) for s in SEGMENTS]]


def design(panel, cutoff, horizon=HORIZON):
    """Build supervised rows whose target period is strictly < cutoff.

    For each past issuance, use only y[:issue], then each realized target.
    In real data, plan snapshots must come from that historical issuance.
    Simulated promo is assumed immutable and known at every issuance.
    """
    x,y,targets=[],[],[]
    for _, series in panel.groupby("sku"):
        s=series.sort_values("period")
        demand=s.demand_units.to_numpy()
        planned=s.promotion_planned.to_numpy()
        segment=s.segment.iloc[0]
        if cutoff>len(demand):
            raise ValueError("Cutoff exceeds available history")
        for issue in range(12,cutoff):
            for lead in range(1,min(horizon,cutoff-issue)+1):
                target=issue+lead-1
                x.append(features(demand[:issue],planned[target],target,lead,segment))
                y.append(demand[target])
                targets.append(target)
    if not x:
        raise ValueError("No matured training examples")
    return np.stack(x),np.asarray(y),np.asarray(targets)


def bottom_up(rows):
    """Exact coherent sums within each origin/horizon and product segment."""
    frame=pd.DataFrame(rows)
    if frame.duplicated(["sku","origin","step","method"]).any():
        raise ValueError("Duplicate leaf forecast")
    family=frame.groupby(["method","origin","step","segment"],as_index=False)[["actual","forecast"]].sum()
    total=family.groupby(["method","origin","step"],as_index=False)[["actual","forecast"]].sum()
    return family,total


def score(panel,origins):
    rows=[]
    fit_seconds=0.
    for origin in origins:
        x,y,targets=design(panel,origin)
        assert targets.max()<origin
        model=XGBRegressor(objective="count:poisson",n_estimators=150,max_depth=4,
                           learning_rate=.06,min_child_weight=5,n_jobs=2,random_state=42)
        start=time.perf_counter()
        model.fit(x,y)
        fit_seconds+=time.perf_counter()-start
        for sku,s in panel.groupby("sku"):
            s=s.sort_values("period")
            y=s.demand_units.to_numpy()
            planned=s.promotion_planned.to_numpy()
            segment=s.segment.iloc[0]
            inp=np.stack([features(y[:origin],planned[t],t,t-origin+1,segment)
                          for t in range(origin,origin+HORIZON)])
            model_pred=model.predict(inp)
            seasonal=y[origin-SEASON:origin-SEASON+HORIZON]
            for label,pred in (("global_XGB",model_pred),("seasonal_naive",seasonal)):
                for step,(a,p) in enumerate(zip(y[origin:origin+HORIZON],pred),1):
                    rows.append({"sku":sku,"segment":segment,"origin":origin,"step":step,"method":label,
                                 "actual":int(a),"forecast":float(p),
                                 "mase_scale":naive_scale(y[:origin],SEASON if segment=="seasonal" else 1)})
    return rows,fit_seconds


def run():
    panel=generate()
    val,s1=score(panel,VALIDATION_ORIGINS)
    test,s2=score(panel,TEST_ORIGINS)
    _,total=bottom_up(test)
    total_metrics={}
    for label,group in total.groupby("method"):
        err=group.forecast-group.actual
        total_metrics[label]={"MAE_total_units":float(abs(err).mean()),
                              "WAPE":float(abs(err).sum()/group.actual.sum()),
                              "n_origin_steps":len(group)}
    return {"synthetic":True,"seed":42,"horizon":HORIZON,
            "validation_by_segment":metrics_by_segment(val),"test_by_segment":metrics_by_segment(test),
            "test_overall":{m:summary([r for r in test if r["method"]==m])
                            for m in ("global_XGB","seasonal_naive")},
            "portfolio_bottom_up":total_metrics,"fit_seconds":s1+s2}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
