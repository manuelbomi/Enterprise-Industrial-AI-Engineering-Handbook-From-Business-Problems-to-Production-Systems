"""Small, auditable diagnostic building blocks; thresholds are fixture policy.

No network calls, production credentials, machine commands or automatic fixes.
A passed check is necessary evidence, not permission to operate equipment.
"""
from dataclasses import dataclass
from math import ceil, isfinite


def nonnegative(value):
    return type(value) in (int, float) and isfinite(value) and value >= 0


@dataclass(frozen=True)
class FeatureRecord:
    asset: str
    event_id: str
    acquired_s: float
    available_s: float
    decision_s: float
    value: float
    unit: str


def feature_issues(records, *, unit, lower, upper, max_age_s):
    """Return specific row issues, including late arrival and contradictory replay.

    Receipt time is separate from event time: a past measurement arriving after
    the decision is STILL unavailable then. Never silently impute invalid rows.
    """
    if not unit or not all(isfinite(v) for v in (lower, upper, max_age_s)) or lower > upper or max_age_s < 0:
        raise ValueError("invalid contract")
    issues, seen = [], {}
    for row in records:
        if not isinstance(row, FeatureRecord) or not row.asset or not row.event_id:
            issues.append("invalid identity")
            continue
        key = (row.asset, row.event_id)
        if key in seen and seen[key] != row:
            issues.append("conflicting replay")
        seen[key] = row
        times = (row.acquired_s, row.available_s, row.decision_s)
        if not all(nonnegative(v) for v in times):
            issues.append("invalid timestamp")
        elif not row.acquired_s <= row.available_s <= row.decision_s:
            issues.append("not available at decision")
        elif row.decision_s - row.acquired_s > max_age_s:
            issues.append("stale measurement")
        if row.unit != unit:
            issues.append("wrong unit")
        if type(row.value) not in (int, float) or not isfinite(row.value) or not lower <= row.value <= upper:
            issues.append("invalid measurement")
    return sorted(set(issues)) if seen or issues else ["empty evidence"]


def partition_issues(train, holdout, *, horizon_s):
    """Fixture requires both unseen assets and strictly subsequent time.

    Each pair contains asset and decision timestamp; actual pipelines also purge
    overlapping feature/label windows and audit operating regimes.
    """
    if not nonnegative(horizon_s) or not train or not holdout:
        raise ValueError("nonempty splits and valid horizon required")
    if any(not asset or not nonnegative(t) for asset, t in [*train, *holdout]):
        raise ValueError("invalid split record")
    issues = []
    if {a for a, _ in train} & {a for a, _ in holdout}:
        issues.append("asset overlap")
    if max(t for _, t in train) + horizon_s >= min(t for _, t in holdout):
        issues.append("label horizon overlap")
    return issues


def service_slo(latency_ms, successful, *, deadline_ms, target):
    """Nearest-rank percentile; error budget counts failed OR late requests.

    Caller must include timeouts, rejected requests and intended population.
    A successful but late response is not good; a fast failure is not good.
    """
    if (not latency_ms or len(latency_ms) != len(successful)
        or not all(nonnegative(v) for v in latency_ms)
        or any(type(v) is not bool for v in successful)
        or not nonnegative(deadline_ms) or deadline_ms == 0 or not 0 < target < 1):
        raise ValueError("invalid SLO inputs")
    n = len(latency_ms)
    good = sum(ok and t <= deadline_ms for t, ok in zip(latency_ms, successful))
    bad_fraction = (n - good) / n
    return {"requests": n, "good": good, "bad": n - good,
            "p95_ms": sorted(latency_ms)[ceil(.95*n)-1],
            "good_fraction": good/n, "budget_burn": bad_fraction/(1-target),
            "meets_target": good/n >= target}


def queue_pressure(arrival_per_s, service_per_s, workers, observed_in_system):
    """Mean rate sanity check, not a latency model or an autoscaling command."""
    if (not all(nonnegative(x) for x in (arrival_per_s, service_per_s, observed_in_system))
        or service_per_s == 0 or type(workers) is not int or workers <= 0):
        raise ValueError("invalid capacity inputs")
    utilization = arrival_per_s/(workers*service_per_s)
    # Little's law only under a stable regime and matched long-run population.
    return {"utilization": utilization, "overloaded": utilization >= 1,
            "little_law_seconds": observed_in_system/arrival_per_s
            if 0 < utilization < 1 else None}


def decision_parity(reference, candidate, *, threshold, tolerance):
    """Aligned probabilities for identical IDs; numerical AND policy parity."""
    if (not reference or set(reference) != set(candidate)
        or not 0 <= threshold <= 1 or not nonnegative(tolerance)
        or any(not nonnegative(p) or p > 1 for p in [*reference.values(), *candidate.values()])):
        raise ValueError("invalid or unmatched prediction cohort")
    errors = [abs(reference[k]-candidate[k]) for k in reference]
    flips = sum((reference[k] >= threshold) != (candidate[k] >= threshold) for k in reference)
    return {"n": len(reference), "max_abs_error": max(errors), "decision_flips": flips,
            "pass": max(errors) <= tolerance and flips == 0}
