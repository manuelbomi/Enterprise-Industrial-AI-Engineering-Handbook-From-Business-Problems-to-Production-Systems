"""Predictive distributions and joint lead-time demand, without external services.

Dense SKU paths use historical multi-period residual blocks. Sparse SKU paths
use a recency-weighted occurrence-size (hurdle) model. These are transparent
probabilistic baselines; neither assumes the Croston point rate is a distribution.
"""
from __future__ import annotations
import json
import numpy as np
from projects.forecasting.data import generate, asof_series, HORIZON, TEST_ORIGINS, SEASON
from projects.forecasting.point import validate_history


def dense_point(y,horizon,segment):
    y=validate_history(y,horizon)
    if segment=="seasonal":
        if len(y)<SEASON:
            raise ValueError("Need seasonal history")
        return np.resize(y[-SEASON:],horizon)
    # Fitted local linear trend over last 24 months rather than a noisy
    # last-value anchor. Fit using only prior observations.
    n=min(len(y),24)
    slope,intercept=np.polyfit(np.arange(n),y[-n:],1)
    return np.maximum(0,intercept+slope*np.arange(n,n+horizon))


def residual_bank(panel,segment,origin,horizon):
    """Same-segment, past nonoverlapping blocks ending <= origin.

    Whole error vectors preserve within-horizon dependence. Pooling assumes
    related scales/regimes; validate by SKU or normalize in actual use.
    """
    blocks=[]
    for sku in panel.loc[panel.segment==segment,"sku"].unique():
        y=asof_series(panel,sku,origin)
        # Up to six completed forecast blocks.
        for end in range(origin,origin-6*horizon,-horizon):
            start=end-horizon
            if start<24:
                continue
            blocks.append(y[start:end]-dense_point(y[:start],horizon,segment))
    if not blocks:
        raise ValueError("No matured residual blocks")
    return np.stack(blocks)


def hurdle_paths(y,horizon,n_paths,rng,beta=.12):
    """Simulate occurrence and positive sizes, not just mean demand.

    Exponential smoothing is an engineering recency heuristic, not a
    posterior distribution. Independent future occurrences/sizes here are
    restrictive assumptions: real outages, seasonality and correlated
    purchases need richer models. All-zero histories abstain as zero paths
    in this demo; real new SKUs require analog/engineering review.
    """
    y=validate_history(y,horizon)
    if not 0<beta<=1 or n_paths<1:
        raise ValueError("Invalid probability smoothing or sample count")
    if not np.any(y>0):
        return np.zeros((n_paths,horizon))
    p=float(np.mean(y[:min(12,len(y))]>0))
    for observed in y[min(12,len(y)):]:
        p=(1-beta)*p+beta*(observed>0)
    positives=y[-36:][y[-36:]>0]
    if not len(positives):
        positives=y[y>0]  # explicit historical fallback for fading SKUs
    occurrence=rng.random((n_paths,horizon))<p
    return occurrence*rng.choice(positives,size=(n_paths,horizon),replace=True)


def forecast_paths(panel,sku,origin,horizon,n_paths=800,seed=42):
    """Paths shaped [samples,horizon]; no actual order outcomes beyond origin."""
    rows=panel.loc[panel.sku==sku]
    if rows.empty or n_paths<1:
        raise ValueError("Unknown SKU or invalid path count")
    seg=rows.segment.iloc[0]
    history=asof_series(panel,sku,origin)
    rng=np.random.default_rng(seed)
    if seg in ("dense","seasonal"):
        errors=residual_bank(panel,seg,origin,horizon)
        sampled=errors[rng.integers(0,len(errors),n_paths)]
        return np.maximum(0,np.rint(dense_point(history,horizon,seg)[None,:]+sampled))
    return hurdle_paths(history,horizon,n_paths,rng)


def pinball(actual,quantile,level):
    """Quantile loss in units; level must be between 0 and 1."""
    if not 0<level<1:
        raise ValueError("Quantile level must lie strictly between zero and one")
    delta=np.asarray(actual)-np.asarray(quantile)
    return np.maximum(level*delta,(level-1)*delta)


def empirical_crps(draws,actual):
    """CRPS= E|X-y| - .5 E|X-X'| from equally weighted empirical samples.

    Sorted-sample identity avoids constructing an n×n distance matrix.
    Accepts 1D distribution; units are the same as demand.
    """
    xs=np.sort(np.asarray(draws,dtype=float))
    if xs.ndim!=1 or not len(xs) or not np.isfinite(xs).all() or not np.isfinite(actual):
        raise ValueError("Invalid predictive draws or actual")
    n=len(xs)
    spread=np.dot(2*np.arange(1,n+1)-n-1,xs)/(n*n)
    return float(np.mean(abs(xs-actual))-spread)


def interval_summary(records):
    y=np.asarray([r[0] for r in records])
    lower,mid,upper=[np.asarray([r[k] for r in records]) for k in (1,2,3)]
    return {"n":len(y),"central_80_coverage":float(np.mean((y>=lower)&(y<=upper))),
            "mean_interval_width":float(np.mean(upper-lower)),
            "pinball_p10":float(pinball(y,lower,.1).mean()),
            "pinball_p50":float(pinball(y,mid,.5).mean()),
            "pinball_p90":float(pinball(y,upper,.9).mean()),
            "CRPS":float(np.mean([r[4] for r in records]))}


def evaluate(panel,origins=TEST_ORIGINS,horizon=HORIZON,n_paths=800):
    by_seg={}
    for idx,(sku,s) in enumerate(panel.groupby("sku")):
        s=s.sort_values("period")
        seg=s.segment.iloc[0]
        group=by_seg.setdefault(seg,{"period":[],"lead_time_total":[]})
        for origin in origins:
            paths=forecast_paths(panel,sku,origin,horizon,n_paths,seed=42+idx*100+origin)
            actual=s.demand_units.to_numpy()[origin:origin+horizon]
            if len(actual)!=horizon:
                raise ValueError("Incomplete future observations")
            q=np.quantile(paths,[.1,.5,.9],axis=0)
            for step in range(horizon):
                group["period"].append((actual[step],*q[:,step],empirical_crps(paths[:,step],actual[step])))
            # The quantile of a SUM is not the sum of marginal quantiles.
            total=paths.sum(axis=1)
            q_total=np.quantile(total,[.1,.5,.9])
            group["lead_time_total"].append((actual.sum(),*q_total,empirical_crps(total,actual.sum())))
    return {s:{level:interval_summary(rows) for level,rows in group.items()} for s,group in by_seg.items()}


def run():
    panel=generate()
    return {"synthetic":True,"seed":42,"horizon":HORIZON,"paths_per_forecast":800,
            "test_origins":list(TEST_ORIGINS),"results":evaluate(panel)}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
