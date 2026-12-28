"""Build/buy/partner scorecard with non-compensatory gates and TCO."""
from dataclasses import dataclass
import math


REQUIRED_GATES = ("data_rights","security","site_acceptance","exit_plan","integration")


@dataclass(frozen=True)
class Option:
    name: str
    upfront_usd: float
    annual_cost_usd: tuple[float,...]
    exit_usd: float
    gates: dict
    scores: dict


def compare(options, weights, discount_rate=.1):
    """Same horizon, cost basis and bounded scores for every candidate.

    Score is not a permission to buy. A low TCO or high score cannot compensate
    for a missing hard gate. Unknown gates are kept ineligible, not silently true.
    """
    options=tuple(options)
    if not options or len({o.name for o in options})!=len(options):
        raise ValueError("unique options required")
    if (not weights or any(not math.isfinite(v) or v<0 for v in weights.values())
            or not math.isclose(sum(weights.values()),1,abs_tol=1e-9)
            or not math.isfinite(discount_rate) or discount_rate<=-1):
        raise ValueError("valid normalized weights and discount rate required")
    horizon=len(options[0].annual_cost_usd)
    if not horizon:
        raise ValueError("nonempty horizon required")
    rows=[]
    for o in options:
        if (not o.name or len(o.annual_cost_usd)!=horizon
                or any(not math.isfinite(v) or v<0 for v in (o.upfront_usd,*o.annual_cost_usd,o.exit_usd))
                or set(o.scores)!=set(weights)
                or any(not math.isfinite(v) or not 0<=v<=5 for v in o.scores.values())):
            raise ValueError("invalid comparable option")
        blockers=[g for g in REQUIRED_GATES if o.gates.get(g) is not True]
        tco=o.upfront_usd+sum(c/(1+discount_rate)**t for t,c in enumerate(o.annual_cost_usd,1))+o.exit_usd/(1+discount_rate)**horizon
        score=sum(weights[k]*o.scores[k]/5 for k in weights)
        rows.append({"option":o.name,"eligible":not blockers,"blockers":blockers,
                     "discounted_tco_usd":tco,"weighted_score_0_to_1":score})
    return sorted(rows,key=lambda r:(not r["eligible"],-r["weighted_score_0_to_1"],
                                     r["discounted_tco_usd"],r["option"]))
