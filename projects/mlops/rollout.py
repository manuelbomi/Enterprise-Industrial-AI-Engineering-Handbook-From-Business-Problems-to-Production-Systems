"""Pure rollout and service health helpers; never sends traffic or actuates equipment."""
import hashlib
import math
import numpy as np


def cohort(scope, asset, fraction):
    """A stable group assignment keeps one machine on one version."""
    if not scope or not asset or not 0 <= fraction <= 1:
        raise ValueError("invalid route")
    key = f"{len(scope)}:{scope}{asset}".encode()
    bucket = int.from_bytes(hashlib.sha256(key).digest()[:8], "big") / 2**64
    return bucket < fraction


def health(latencies_ms, failures):
    if (not latencies_ms or len(latencies_ms) != len(failures)
            or any(not math.isfinite(t) or t < 0 for t in latencies_ms)
            or any(type(f) is not bool for f in failures)):
        raise ValueError("invalid service observations")
    return {"requests":len(failures), "p95_ms":float(np.percentile(latencies_ms,95)),
            "p99_ms":float(np.percentile(latencies_ms,99)), "error_rate":sum(failures)/len(failures)}


def rollout_decision(summary, *, safety_incident, min_requests=100, max_p95=100, max_error=.01):
    """Operational guards are not proof of model benefit; never auto-promote."""
    if safety_incident:
        return "STOP_AND_ESCALATE"
    if (not math.isfinite(summary["p95_ms"]) or summary["p95_ms"] < 0
            or not 0 <= summary["error_rate"] <= 1):
        return "STOP_AND_ESCALATE"
    if summary["p95_ms"] > max_p95 or summary["error_rate"] > max_error:
        return "ROLLBACK_OR_ABSTAIN"
    if summary["requests"] < min_requests:
        return "HOLD"
    return "REVIEW_MATURED_OUTCOMES"
