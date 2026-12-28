"""Rolling-origin metrics and independently selected model policies.

Each row records origin, horizon step, realized demand and prediction. No
random splitting. Model choices use validation forecasts, not test metrics.
"""
from __future__ import annotations
import json
import time
import numpy as np
import pandas as pd
from projects.forecasting.data import (generate, asof_series, VALIDATION_ORIGINS,
                                       TEST_ORIGINS, HORIZON, SEASON)
from projects.forecasting.point import forecast, demand_profile

DENSE_METHODS=("naive","seasonal_naive","mean","SES","damped_Holt","Holt_Winters","SARIMA")
SPARSE_METHODS=("naive","seasonal_naive","mean","Croston","SBA","TSB")


def naive_scale(history, season=1):
    """MASE scale from prior history only. Undefined for constant history."""
    y=np.asarray(history,dtype=float)
    if len(y)<=season:
        return None
    scale=float(np.mean(abs(y[season:]-y[:-season])))
    return scale if scale>0 else None


def summary(rows):
    """Compute aggregate errors across forecast rows, not mean of SKU MAPEs.

    Positive bias means overprediction. WAPE is undefined for all-zero
    realized demand; MASE excludes undefined scales and reports the count.
    """
    if not len(rows):
        raise ValueError("No forecast rows")
    y=np.asarray([r["actual"] for r in rows])
    p=np.asarray([r["forecast"] for r in rows])
    err=p-y
    scaled=[abs(r["forecast"]-r["actual"])/r["mase_scale"]
            for r in rows if r["mase_scale"] is not None]
    return {"n":len(rows),"MAE":float(abs(err).mean()),"RMSE":float(np.sqrt(np.mean(err**2))),
            "WAPE":float(abs(err).sum()/y.sum()) if y.sum()>0 else None,
            "bias_units":float(err.mean()),"MASE":float(np.mean(scaled)) if scaled else None,
            "MASE_defined_n":len(scaled),"actual_units":float(y.sum()),
            "fallback_rows":sum(bool(r.get("fallback")) for r in rows)}


def score_series(frame,origins,method_list=None,horizon=HORIZON):
    output=[]
    for sku, series in frame.groupby("sku"):
        series=series.sort_values("period")
        segment=series.segment.iloc[0]
        methods=method_list or (DENSE_METHODS if segment in ("dense","seasonal") else SPARSE_METHODS)
        # Seasonal scale for strongly seasonal demand; one-step for others.
        season=SEASON if segment=="seasonal" else 1
        for origin in origins:
            history=asof_series(frame,sku,origin)
            actual=series.demand_units.to_numpy()[origin:origin+horizon]
            if len(actual)!=horizon:
                raise ValueError("Incomplete holdout")
            scale=naive_scale(history,season)
            for method in methods:
                fallback=None
                start=time.perf_counter()
                try:
                    pred=forecast(history,horizon,method)
                except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
                    # Same explicit, inexpensive fallback; count it so a
                    # failed advanced method is never reported as pure success.
                    fallback=f"{type(exc).__name__}: {exc}"
                    pred=forecast(history,horizon,"naive")
                seconds=time.perf_counter()-start
                for step,(a,p) in enumerate(zip(actual,pred),1):
                    output.append({"sku":sku,"segment":segment,"origin":origin,"step":step,
                                   "method":method,"actual":int(a),"forecast":float(p),
                                   "mase_scale":scale,"fallback":fallback,
                                   "fit_seconds":seconds if step==1 else 0.})
    return output


def choose_on_validation(rows):
    """Choose one method per segment by validation MAE, tie-break by name."""
    segments=sorted({r["segment"] for r in rows})
    choices={}
    for segment in segments:
        subset=[r for r in rows if r["segment"]==segment]
        candidates=sorted({r["method"] for r in subset})
        choices[segment]=min(candidates,key=lambda m:(summary([r for r in subset if r["method"]==m])["MAE"],m))
    return choices


def metrics_by_segment(rows):
    out={}
    for segment in sorted({r["segment"] for r in rows}):
        part=[r for r in rows if r["segment"]==segment]
        out[segment]={method:summary([r for r in part if r["method"]==method])
                     for method in sorted({r["method"] for r in part})}
    return out


def run():
    panel=generate()
    validation=score_series(panel,VALIDATION_ORIGINS)
    choices=choose_on_validation(validation)
    # The final method is locked *before* viewing the test errors.
    test=score_series(panel,TEST_ORIGINS)
    selected=[r for r in test if r["method"]==choices[r["segment"]]]
    baseline=[r for r in test if r["method"]=="seasonal_naive"]
    profiles={sku:demand_profile(asof_series(panel,sku,72))
              for sku in sorted(panel.sku.unique())}
    failures=[{k:r[k] for k in ("sku","origin","method","fallback")}
              for r in validation+test if r["fallback"] and r["step"]==1]
    return {"synthetic":True,"seed":42,"panel_rows":len(panel),"sku_count":panel.sku.nunique(),
            "horizon":HORIZON,"validation_origins":list(VALIDATION_ORIGINS),
            "test_origins":list(TEST_ORIGINS),"pretest_profiles":profiles,
            "validation_by_segment":metrics_by_segment(validation),"selected_methods":choices,
            "test_by_segment":metrics_by_segment(test),"selected_test":summary(selected),
            "seasonal_naive_test":summary(baseline),"fit_seconds":sum(r["fit_seconds"] for r in validation+test),
            "fit_fallbacks":failures}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
