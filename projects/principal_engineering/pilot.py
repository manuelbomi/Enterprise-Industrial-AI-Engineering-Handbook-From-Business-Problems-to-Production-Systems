"""Matched-pair, cluster-randomized synthetic pilot.

A site/line is the experimental unit (not every individual component). One line
per matched pair is assigned the new advisory policy; normal quality/safety
procedures remain in both arms. Estimate intention-to-treat (ITT).
"""
from dataclasses import dataclass
from itertools import product
import math
import random
import statistics


@dataclass(frozen=True)
class Pair:
    pair_id: str
    treated_before: float
    treated_after: float
    control_before: float
    control_after: float


def simulate(seed=1301, pairs=12):
    """Rates are scrap per 1000 units, bounded here by construction.

    Baseline rates and shocks vary by pair. Assign halves independently using
    a seeded coin, generate the post-period under the assigned policy. These
    numbers are synthetic and do not establish causal results at any real plant.
    """
    if type(pairs) is not int or not 2<=pairs<=16:
        raise ValueError("2–16 pairs for exact permutation")
    rng=random.Random(seed)
    out=[]
    for i in range(pairs):
        base=rng.uniform(35,70)
        before=[base+rng.uniform(-4,4),base+rng.uniform(-4,4)]
        common=rng.uniform(-4,5)
        changes=[common+rng.uniform(-5,5),common+rng.uniform(-5,5)]
        treated=rng.randrange(2)
        control=1-treated
        after=[before[j]+changes[j]-(7 if j==treated else 0) for j in (0,1)]
        out.append(Pair(f"pair-{i:02d}",before[treated],after[treated],before[control],after[control]))
    return out


def analyze(pairs, seed=1302, bootstrap_draws=2000):
    """Equal-cluster-weight difference-in-differences and exact sign-flip test.

    Under the sharp null and independent random assignment within pairs, signs
    are exchangeable. This is not valid for arbitrary observational assignments.
    Bootstrap pairs (not units) for a descriptive sampling interval. Small
    samples and heterogeneous effects warrant caution.
    """
    pairs=tuple(pairs)
    if (not 2<=len(pairs)<=16 or len({p.pair_id for p in pairs})!=len(pairs)
            or type(bootstrap_draws) is not int or bootstrap_draws<2):
        raise ValueError("invalid paired pilot")
    diffs=[]
    for p in pairs:
        if not p.pair_id or any(not math.isfinite(v) or not 0<=v<=1000 for v in
                               (p.treated_before,p.treated_after,p.control_before,p.control_after)):
            raise ValueError("rates must be scrap per 1000 units")
        diffs.append((p.treated_after-p.treated_before)-(p.control_after-p.control_before))
    effect=statistics.mean(diffs)
    # Enumerate every possible assignment under the sharp null, two-sided.
    extreme=sum(abs(sum(s*d for s,d in zip(signs,diffs))/len(diffs))>=abs(effect)-1e-12
                for signs in product((-1,1),repeat=len(diffs)))
    rng=random.Random(seed)
    boot=sorted(statistics.mean(rng.choices(diffs,k=len(diffs))) for _ in range(bootstrap_draws))
    return {"pairs":len(pairs),"lines":2*len(pairs),"effect_scrap_per_1000":effect,
            "exact_randomization_p":extreme/2**len(diffs),
            "bootstrap_pair_interval_95":[boot[int(.025*(len(boot)-1))],boot[int(.975*(len(boot)-1))]],
            "bootstrap_draws":bootstrap_draws,"pair_effects":diffs}


def planning_pairs(effect_per_1000, paired_sd_per_1000, alpha=.05, power=.8):
    """Normal approximation for a two-sided paired mean test.

    Inputs are a predeclared minimum detectable effect and SD of independent
    pair differences, both in scrap/1000; alpha and power dimensionless.
    Small samples, cluster-size imbalance, attrition and exact tests require
    refined power simulation or a statistician, not this as final authorization.
    """
    if (not math.isfinite(effect_per_1000) or effect_per_1000<=0
            or not math.isfinite(paired_sd_per_1000) or paired_sd_per_1000<=0
            or not 0<alpha<1 or not .5<power<1):
        raise ValueError("invalid planning assumptions")
    normal=statistics.NormalDist()
    z_alpha=normal.inv_cdf(1-alpha/2)
    z_power=normal.inv_cdf(power)
    return math.ceil(((z_alpha+z_power)*paired_sd_per_1000/effect_per_1000)**2)


def review_pilot(result, minimum_reduction, mandatory_gates, *, minimum_pairs):
    """Return a conservative review status, never automate production approval.

    Upper interval bound must be at most -minimum_reduction for a lower-is-
    better endpoint. Require independent, documented guardrail evidence.
    """
    required=("site_safety","security","quality_escape","workflow_acceptance","data_rights")
    if (not math.isfinite(minimum_reduction) or minimum_reduction<=0
            or type(minimum_pairs) is not int or minimum_pairs<2):
        raise ValueError("invalid predeclared acceptance")
    reasons=[f"{g}: missing or failed" for g in required if mandatory_gates.get(g) is not True]
    interval=result["bootstrap_pair_interval_95"]
    estimate=result["effect_scrap_per_1000"]
    if (len(interval)!=2 or not all(math.isfinite(v) for v in (*interval,estimate))
            or not interval[0]<=estimate<=interval[1]):
        raise ValueError("invalid effect evidence")
    if type(result["pairs"]) is not int or result["pairs"]<2:
        raise ValueError("invalid pair count")
    if result["pairs"]<minimum_pairs:
        reasons.append("insufficient matched pairs")
    if interval[1]>-minimum_reduction:
        reasons.append("practical effect not established by interval")
    return {"status":"HOLD" if reasons else "ELIGIBLE_FOR_INDEPENDENT_REVIEW","blockers":reasons}
