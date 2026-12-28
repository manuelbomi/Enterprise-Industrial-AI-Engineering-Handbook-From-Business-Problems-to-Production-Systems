"""Synthetic monthly aftermarket demand; no actual customer/ERP data.

The observed target is *unconstrained demand* in this simulation, not sales
shipments or censored demand. A planned promotion is assumed known in advance.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

PERIODS = 96
HORIZON = 6
SEASON = 12
VALIDATION_ORIGINS = (48, 54, 60, 66)
TEST_ORIGINS = (72, 78, 84, 90)
SEGMENTS = ("dense", "seasonal", "intermittent", "lumpy", "declining")


def generate(seed: int = 42, per_segment: int = 3) -> pd.DataFrame:
    """Generate independent SKU histories with different demand mechanisms.

    Each SKU has 96 contiguous monthly observations. Volume, seasonality,
    purchase occurrence and size vary by SKU. Declining parts mimic
    obsolescence (not a rule to retire real parts). All data are modeled
    counts. Future promotions/calendar are known at each origin by assumption.
    """
    if per_segment < 1:
        raise ValueError("Require each segment to have at least one SKU")
    rng = np.random.default_rng(seed)
    t = np.arange(PERIODS)
    dates = pd.date_range("2019-01-01", periods=PERIODS, freq="MS")
    rows = []
    for segment in SEGMENTS:
        for idx in range(per_segment):
            # Date-based planned promotion; not observed future sales.
            promo = ((t + idx) % 9 == 0).astype(int)
            strength = rng.uniform(.8, 1.2)
            if segment == "dense":
                rate = strength*(24+.22*t+5*promo)
                demand = rng.poisson(rate)
            elif segment == "seasonal":
                rate = strength*(30+.12*t+15*np.sin(2*np.pi*(t+idx)/12)+8*promo)
                demand = rng.poisson(rate)
            else:
                if segment == "intermittent":
                    probability = np.full(PERIODS, .27)
                    size = rng.poisson(4*strength, PERIODS)+1
                elif segment == "lumpy":
                    probability = .20 + .12*(np.sin(2*np.pi*t/12)>0)
                    size = rng.negative_binomial(2, .24, PERIODS)+1
                else:
                    # Occurrence fades late in the lifecycle, but demand can recur.
                    probability = .45*np.exp(-t/38)+.015
                    size = rng.poisson(5*strength, PERIODS)+1
                demand = (rng.random(PERIODS)<probability)*size
            for i in t:
                rows.append({"sku":f"{segment}-{idx+1:02d}","segment":segment,
                             "period":int(i),"date":dates[i],"demand_units":int(demand[i]),
                             "promotion_planned":int(promo[i])})
    frame = pd.DataFrame(rows)
    validate(frame)
    return frame


def validate(frame: pd.DataFrame) -> None:
    """Reject broken series rather than silently treating gaps as zero."""
    required = {"sku","segment","period","date","demand_units","promotion_planned"}
    if not required.issubset(frame.columns) or frame.empty or frame[list(required)].isna().any().any():
        raise ValueError("Missing required forecast contract fields")
    if frame.duplicated(["sku","period"]).any():
        raise ValueError("Duplicate SKU/period")
    # NumPy validation makes mixed non-numeric input fail explicitly.
    demand = frame.demand_units.to_numpy(dtype=float)
    if not np.isfinite(demand).all() or np.any(demand<0) or np.any(demand!=np.floor(demand)):
        raise ValueError("Expected nonnegative integral demand units")
    if not frame.promotion_planned.isin([0,1]).all():
        raise ValueError("Plan indicator must be binary")
    for _, series in frame.groupby("sku"):
        series = series.sort_values("period")
        if not np.array_equal(series.period.to_numpy(), np.arange(len(series))):
            raise ValueError("Missing or noncontiguous period; do not fill with zero")
        if series.segment.nunique()!=1:
            raise ValueError("SKU must have a stable segment in this lab")
        dates=pd.DatetimeIndex(series.date)
        if not dates.equals(pd.date_range(dates[0],periods=len(dates),freq="MS")):
            raise ValueError("Dates must be contiguous month starts")


def asof_series(frame, sku, origin):
    """Only values strictly BEFORE origin are allowed in a model's history."""
    rows = frame[(frame.sku==sku)&(frame.period<origin)].sort_values("period")
    if len(rows)!=origin:
        raise ValueError("Incomplete history at forecast origin")
    return rows.demand_units.to_numpy(dtype=float)
