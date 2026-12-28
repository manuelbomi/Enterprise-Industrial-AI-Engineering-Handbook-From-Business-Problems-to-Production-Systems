"""Transparent statistical and intermittent demand forecasts.

Every predictor is a nonnegative point estimate of units per month.
Croston family estimates an expected demand *rate*, not an order quantity.
"""
from __future__ import annotations

import warnings
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing, Holt
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from labs.forecasting import intermittent as croston_original

METHODS = ("naive", "seasonal_naive", "mean", "SES", "damped_Holt", "Holt_Winters",
           "SARIMA", "Croston", "SBA", "TSB")


def validate_history(y, horizon):
    values = np.asarray(y, dtype=float)
    if (values.ndim!=1 or not len(values) or not np.isfinite(values).all()
            or (values<0).any() or not isinstance(horizon,(int,np.integer)) or horizon<=0):
        raise ValueError("Require finite nonnegative history and positive integral horizon")
    return values


def demand_profile(y):
    """Average inter-demand interval, squared CV of positive order sizes.

    Used for descriptive segmentation, not a guarantee about model choice.
    CV² undefined with <2 positive values; use None, not zero.
    """
    y=validate_history(y,1)
    positive=y[y>0]
    return {"zero_fraction":float(np.mean(y==0)),
            "ADI":float(len(y)/len(positive)) if len(positive) else None,
            "CV2":float((positive.std(ddof=1)/positive.mean())**2) if len(positive)>=2 else None}


def intermittent(y,horizon,method,alpha=.2,beta=.2):
    """Reuse the documented first-event initialization of the original lab.

    Croston/SBA update size and interval only on nonzero demand.
    TSB updates Bernoulli occurrence probability each period, including zero.
    No probability distribution is implied by the returned rate.
    """
    y=validate_history(y,horizon)
    if method not in ("Croston","SBA","TSB"):
        raise ValueError("Unrecognized intermittent method")
    return croston_original(y,alpha=alpha,beta=beta,h=horizon,method=method.lower())


def forecast(y, horizon, method, season=12):
    """Fit using the supplied history only. Fail visibly on fitting errors.

    Nonnegative clipping is explicit because negative unit demand is not
    physically meaningful here. The SARIMA order is fixed for this teaching
    comparison, not selected against test observations.
    """
    y=validate_history(y,horizon)
    if method not in METHODS:
        raise ValueError("Unknown forecasting method")
    if method=="naive":
        pred=np.repeat(y[-1],horizon)
    elif method=="mean":
        pred=np.repeat(y.mean(),horizon)
    elif method=="seasonal_naive":
        if len(y)<season:
            raise ValueError("Not enough seasonal history")
        pred=np.resize(y[-season:],horizon)
    elif method=="SES":
        pred=SimpleExpSmoothing(y,initialization_method="estimated").fit().forecast(horizon)
    elif method=="damped_Holt":
        pred=Holt(y,damped_trend=True,initialization_method="estimated").fit().forecast(horizon)
    elif method=="Holt_Winters":
        if len(y)<2*season:
            raise ValueError("Holt-Winters needs at least two seasons")
        pred=ExponentialSmoothing(y,trend="add",damped_trend=True,seasonal="add",
                                  seasonal_periods=season,initialization_method="estimated").fit().forecast(horizon)
    elif method=="SARIMA":
        if len(y)<2*season:
            raise ValueError("SARIMA needs at least two seasons in this lab")
        # Capture numerical nonconvergence instead of quietly calling it a
        # successful fit. Benchmark logs any fallback separately.
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always", ConvergenceWarning)
            fitted=SARIMAX(y,order=(1,0,0),seasonal_order=(1,0,0,season),
                           trend="c",enforce_stationarity=True).fit(disp=False,maxiter=80)
        if (not fitted.mle_retvals.get("converged",False)
                or any(issubclass(w.category,ConvergenceWarning) for w in seen)):
            raise RuntimeError("SARIMA optimizer did not converge")
        pred=fitted.forecast(horizon)
    else:
        pred=intermittent(y,horizon,method)
    pred=np.asarray(pred,dtype=float)
    if pred.shape!=(horizon,) or not np.isfinite(pred).all():
        raise RuntimeError("Invalid forecast shape/values")
    return np.maximum(pred,0)
