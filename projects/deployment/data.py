"""Synthetic independent asset-decision fixtures; no real sensor data.

Every observation represents a distinct fictitious asset at a single
decision time. No repeated time series, no real failure horizon or equipment
calibration. Use temporal/asset purging from Volumes 02–04 for real telemetry.
"""
from __future__ import annotations

import numpy as np

FEATURES=("pressure_bar","temperature_c","vibration_mm_s","utilization_fraction")
LOW=np.array([0,-40,0,0],dtype=np.float32)
HIGH=np.array([350,150,100,1],dtype=np.float32)
SCHEMA_ID="synthetic-hydraulic-v1"
SPLITS={"train":(1101,1600),"validation":(1102,400),"calibration":(1103,256),"test":(1104,800)}


def make_split(name):
    seed,n=SPLITS[name]
    r=np.random.default_rng(seed)
    z=r.normal(size=(n,4))
    # Explicit units and realistic-looking but purely fictional feature ranges.
    x=np.column_stack([np.clip(135+25*z[:,0],0,350),
                       np.clip(60+12*z[:,1],-40,150),
                       np.clip(5+2*z[:,2],0,100),
                       np.clip(.55+.18*z[:,3],0,1)]).astype(np.float32)
    # Simulated label depends on noisy thermal/load/pressure interactions;
    # it is not physics or a validated definition of equipment failure.
    logit=-2.15+.65*z[:,0]+1.0*z[:,1]+1.05*z[:,2]+.45*z[:,3]+.8*np.maximum(z[:,1]*z[:,2],0)
    p=1/(1+np.exp(-np.clip(logit,-25,25)))
    y=(r.random(n)<p).astype(np.int64)
    ids=[f"{name}-asset-{i:05d}" for i in range(n)]
    return x,y,ids


def validate_matrix(x, max_batch=64):
    """Strict raw input: no implicit coercion of strings, NaN, bool, shape/unit errors."""
    if not isinstance(x,np.ndarray) or x.dtype!=np.float32:
        raise ValueError("expected FP32 array in contract field order")
    if x.ndim!=2 or x.shape[1]!=len(FEATURES) or not 1<=x.shape[0]<=max_batch:
        raise ValueError("expected [1..max_batch,4]")
    if not np.isfinite(x).all() or np.any(x<LOW) or np.any(x>HIGH):
        raise ValueError("nonfinite or out-of-fixture-range value")
    return np.ascontiguousarray(x)


def metric_report(y,prob,threshold,fn_cost=100,fp_cost=10):
    """Binary classification metrics and illustrative, conditional decision costs."""
    from sklearn.metrics import (average_precision_score,roc_auc_score,precision_score,
                                 recall_score,brier_score_loss,log_loss)
    y=np.asarray(y)
    prob=np.asarray(prob,dtype=float).reshape(-1)
    if (y.ndim!=1 or len(y)!=len(prob) or not len(y) or not np.isin(y,[0,1]).all()
        or not np.isfinite(prob).all() or np.any((prob<0)|(prob>1)) or not 0<=threshold<=1
        or min(fn_cost,fp_cost)<0):
        raise ValueError("invalid probabilities, labels or costs")
    decision=prob>=threshold
    fn=int(((y==1)&~decision).sum());fp=int(((y==0)&decision).sum())
    # Expected calibration error (equal-width bins). Diagnostic, not calibration.
    ece=0.
    for i in range(10):
        mask=(prob>=i/10)&((prob<(i+1)/10) if i<9 else (prob<=1))
        if mask.any(): ece+=mask.mean()*abs(prob[mask].mean()-y[mask].mean())
    return {"n":len(y),"prevalence":float(y.mean()),"threshold":float(threshold),
            "precision":float(precision_score(y,decision,zero_division=0)),
            "recall":float(recall_score(y,decision,zero_division=0)),
            "pr_auc_average_precision":float(average_precision_score(y,prob)) if y.sum() else None,
            "roc_auc":float(roc_auc_score(y,prob)) if np.unique(y).size==2 else None,
            "brier":float(brier_score_loss(y,prob)),
            "log_loss":float(log_loss(y,prob,labels=[0,1])),"ece_10_bins":float(ece),
            "false_negative":fn,"false_positive":fp,"illustrative_cost":fn*fn_cost+fp*fp_cost}


def choose_threshold(y,prob,fn_cost=100,fp_cost=10):
    # Predeclared grid, validation only. Do not reselect on the holdout.
    grid=np.linspace(.02,.98,49)
    losses=[metric_report(y,prob,t,fn_cost,fp_cost)["illustrative_cost"] for t in grid]
    return float(grid[int(np.argmin(losses))])
