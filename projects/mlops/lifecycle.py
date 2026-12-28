"""Offline teaching lab: drift, delayed outcomes and fail-closed promotion."""
import math
from dataclasses import dataclass

def psi(reference, current, epsilon=1e-6):
    """Population stability index on fixed, exhaustive bins of counts."""
    if len(reference) != len(current) or not reference or not 0 < epsilon < 1:
        raise ValueError("invalid bins")
    if any(not math.isfinite(x) or x < 0 for x in [*reference, *current]):
        raise ValueError("invalid counts")
    if sum(reference) <= 0 or sum(current) <= 0:
        raise ValueError("empty population")
    def normalize(counts):
        total = sum(counts) + epsilon * len(counts)
        return [(x + epsilon) / total for x in counts]
    return sum((q-p)*math.log(q/p) for p,q in zip(normalize(reference), normalize(current)))

def decision_cost(labels, decisions, fp_cost=50, fn_cost=500):
    """Only matured binary labels belong here; unknown labels are not negatives."""
    if len(labels) != len(decisions) or not labels:
        raise ValueError("missing outcomes")
    if any(x not in (0,1) for x in [*labels,*decisions]):
        raise ValueError("binary matured outcomes required")
    if any(not math.isfinite(x) or x < 0 for x in (fp_cost,fn_cost)):
        raise ValueError("invalid costs")
    return sum(fp_cost if y == 0 and d == 1 else fn_cost if y == 1 and d == 0 else 0
               for y,d in zip(labels,decisions))

@dataclass(frozen=True)
class Evidence:
    version: str
    baseline_cost: float
    candidate_cost: float
    p95_ms: float
    error_rate: float
    matured_count: int
    integrity_verified: bool
    approved: bool

def promotion_reasons(e):
    """Illustrative policy, not a production authorization or signature verifier."""
    reasons = []
    if not e.version.strip(): reasons.append("missing version")
    if any(not math.isfinite(x) or x < 0 for x in
           (e.baseline_cost,e.candidate_cost,e.p95_ms,e.error_rate)):
        reasons.append("invalid metrics")
    if e.matured_count < 100: reasons.append("insufficient outcomes")
    if e.candidate_cost >= e.baseline_cost: reasons.append("no cost improvement")
    if e.p95_ms > 100: reasons.append("latency budget exceeded")
    if e.error_rate > .01: reasons.append("error budget exceeded")
    if e.integrity_verified is not True: reasons.append("integrity not verified")
    if e.approved is not True: reasons.append("approval missing")
    return reasons

def demo():
    print("PSI:", psi([50,30,20],[30,30,40]))
    print("Cost:", decision_cost([0,1,1,0],[1,1,0,0]))
    print("Promotion blockers:", promotion_reasons(Evidence("v2",1000,800,70,.005,120,True,False)))

if __name__ == "__main__":
    demo()
