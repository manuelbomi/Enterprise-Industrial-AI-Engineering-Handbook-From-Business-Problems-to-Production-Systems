"""Delayed-label monitoring for a synthetic fleet; no network or real telemetry."""
from dataclasses import dataclass
import math
import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from projects.mlops.lifecycle import psi, decision_cost


@dataclass(frozen=True)
class Prediction:
    prediction_id: str
    site: str
    version: str
    event_day: int
    probability: float
    threshold: float
    outcome: int | None = None
    outcome_day: int | None = None


def fixed_counts(values, cutpoints):
    """Use the reference bins forever for this monitoring version.

    Underflow and overflow stay in the outer bins; NaN/None have their own bin.
    Infinity is invalid telemetry, not a normal extreme.
    """
    if any(not math.isfinite(x) for x in cutpoints) or list(cutpoints) != sorted(set(cutpoints)):
        raise ValueError("cutpoints must be finite and strictly increasing")
    counts = [0] * (len(cutpoints) + 2)
    for value in values:
        if value is None or math.isnan(value):
            counts[-1] += 1
        elif not math.isfinite(value):
            raise ValueError("infinite sensor reading")
        else:
            counts[int(np.searchsorted(cutpoints, value, side="right"))] += 1
    return counts


def monitor(rows, as_of, horizon=7):
    """Evaluate only outcomes known by as_of and whose horizon has elapsed.

    A missing outcome is never a negative. Duplicate identical events can occur
    during stream replay; conflicting duplicates require upstream quarantine.
    """
    if horizon <= 0:
        raise ValueError("positive horizon required")
    unique = {}
    for row in rows:
        if (not row.prediction_id or not row.site or not row.version
                or not 0 <= row.probability <= 1 or not 0 <= row.threshold <= 1):
            raise ValueError("invalid prediction")
        if (row.outcome is None) != (row.outcome_day is None):
            raise ValueError("outcome and availability timestamp must pair")
        if row.outcome is not None and (row.outcome not in (0, 1)
                                        or row.outcome_day < row.event_day + horizon):
            raise ValueError("invalid matured outcome")
        if row.prediction_id in unique and unique[row.prediction_id] != row:
            raise ValueError("conflicting prediction ID")
        unique[row.prediction_id] = row
    groups = {}
    for row in unique.values():
        if row.event_day <= as_of:
            groups.setdefault((row.site, row.version), []).append(row)
    results = {}
    for (site, version), group in sorted(groups.items()):
        eligible = [r for r in group if r.event_day + horizon <= as_of]
        mature = [r for r in eligible if r.outcome_day is not None and r.outcome_day <= as_of]
        y = [r.outcome for r in mature]
        p = [r.probability for r in mature]
        d = [int(r.probability >= r.threshold) for r in mature]
        tp = sum(a == b == 1 for a, b in zip(y, d))
        fp = sum(a == 0 and b == 1 for a, b in zip(y, d))
        fn = sum(a == 1 and b == 0 for a, b in zip(y, d))
        # Undefined metrics are null, not zero; the gate must notice this.
        metric = {"predictions": len(group), "eligible": len(eligible), "matured": len(y),
                  "label_coverage": len(y)/len(eligible) if eligible else None,
                  "precision": tp/(tp+fp) if tp+fp else None,
                  "recall": tp/(tp+fn) if tp+fn else None,
                  "prevalence": sum(y)/len(y) if y else None,
                  "brier": float(brier_score_loss(y,p)) if y else None,
                  "pr_auc_ap": float(average_precision_score(y,p)) if len(set(y)) == 2 else None,
                  "roc_auc": float(roc_auc_score(y,p)) if len(set(y)) == 2 else None,
                  "cost_usd": decision_cost(y,d) if y else None}
        results[f"{site}/{version}"] = metric
    return results


def drift(reference, current, cutpoints):
    return psi(fixed_counts(reference, cutpoints), fixed_counts(current, cutpoints))


def comparison_reasons(baseline, candidate, *, min_matured=100, min_coverage=.95):
    """Reject insufficient or incomparable site evidence before human review.

    Call only on paired populations with identical event IDs, label horizons and
    cost policy; equal counts alone cannot establish pair identity.
    """
    reasons = []
    if not baseline or set(baseline) != set(candidate):
        return ["missing or mismatched sites"]
    for site, expected in baseline.items():
        observed = candidate[site]
        for row in (expected,observed):
            if (row["matured"] < min_matured or row["label_coverage"] is None
                    or not min_coverage <= row["label_coverage"] <= 1
                    or row["pr_auc_ap"] is None or row["cost_usd"] is None
                    or not math.isfinite(row["cost_usd"]) or row["cost_usd"] < 0):
                reasons.append(f"{site}: insufficient or invalid evidence")
        if expected["eligible"] != observed["eligible"] or expected["matured"] != observed["matured"]:
            reasons.append(f"{site}: inconsistent counts")
        if (expected["cost_usd"] is not None and observed["cost_usd"] is not None
                and observed["cost_usd"] > expected["cost_usd"]):
            reasons.append(f"{site}: cost regression")
    if not reasons and sum(r["cost_usd"] for r in candidate.values()) >= sum(r["cost_usd"] for r in baseline.values()):
        reasons.append("no aggregate cost improvement")
    return reasons
