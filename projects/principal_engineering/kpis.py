"""Operational definitions: ratios must use the same population/time boundary."""
import math


def ratio(numerator, denominator):
    if not all(math.isfinite(v) for v in (numerator,denominator)) or not 0<=numerator<=denominator or denominator<=0:
        raise ValueError("invalid bounded KPI")
    return numerator/denominator


def oee(planned_minutes, run_minutes, ideal_cycle_minutes, total_units, good_units):
    """Availability × performance × first-pass quality (dimensionless).

    Reject impossible >100% performance instead of clipping; investigate an
    incorrect ideal cycle or measurement boundary. Specify rework separately.
    """
    if not math.isfinite(ideal_cycle_minutes) or ideal_cycle_minutes<=0:
        raise ValueError("positive ideal cycle")
    a=ratio(run_minutes,planned_minutes)
    p=ratio(ideal_cycle_minutes*total_units,run_minutes)
    q=ratio(good_units,total_units)
    return {"availability":a,"performance":p,"quality":q,"oee":a*p*q}


def inventory_turns(annual_cogs_usd, average_inventory_usd):
    if (not math.isfinite(annual_cogs_usd) or not math.isfinite(average_inventory_usd)
            or annual_cogs_usd<0 or average_inventory_usd<=0):
        raise ValueError("invalid inventory economics")
    return annual_cogs_usd/average_inventory_usd
