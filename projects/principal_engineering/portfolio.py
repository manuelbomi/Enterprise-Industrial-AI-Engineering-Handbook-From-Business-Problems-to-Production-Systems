"""Small exact portfolio prioritization; hard constraints precede financial rank.

Enumeration is transparent for workshops (<= 20 projects). Use Volume 07 MILP
for larger portfolios, time-phased resources, uncertainty and scenario coupling.
"""
from dataclasses import dataclass
from itertools import combinations
import math


@dataclass(frozen=True)
class Initiative:
    key: str
    investment_kusd: float
    engineer_months: float
    npv_kusd: float
    prerequisites: tuple[str,...] = ()
    approved_for_planning: bool = True


def select_portfolio(projects, budget_kusd, capacity_months):
    """Maximize additive scenario NPV subject to budget/capacity/dependencies.

    The NPV must already include each investment and operating cash. Shared
    benefits must be allocated once. Approval here means eligible for planning,
    not permission to deploy, procure or change a physical system.
    """
    projects = tuple(projects)
    if not 0 <= len(projects) <= 20 or any(not math.isfinite(v) or v<0 for v in (budget_kusd,capacity_months)):
        raise ValueError("invalid portfolio or bounds")
    keys = {p.key for p in projects}
    if len(keys)!=len(projects) or any(not p.key for p in projects):
        raise ValueError("unique nonempty IDs required")
    for p in projects:
        if (not math.isfinite(p.npv_kusd) or any(not math.isfinite(v) or v<0 for v in
                (p.investment_kusd,p.engineer_months)) or not set(p.prerequisites)<=keys
                or p.key in p.prerequisites or type(p.approved_for_planning) is not bool):
            raise ValueError("invalid initiative")
    # Detect cycles rather than treating mutually dependent projects as deployable.
    pending={p.key:set(p.prerequisites) for p in projects}
    while pending:
        ready={k for k,v in pending.items() if not v}
        if not ready:
            raise ValueError("cyclic dependency")
        pending={k:v-ready for k,v in pending.items() if k not in ready}
    best=(0.0,(),0.0,0.0)
    feasible=0
    for size in range(len(projects)+1):
        for choice in combinations(projects,size):
            ids=tuple(sorted(p.key for p in choice))
            spend=sum(p.investment_kusd for p in choice)
            effort=sum(p.engineer_months for p in choice)
            if spend>budget_kusd or effort>capacity_months or any(not p.approved_for_planning
                      or not set(p.prerequisites)<=set(ids) for p in choice):
                continue
            feasible+=1
            value=sum(p.npv_kusd for p in choice)
            # Deterministic tie-break: lower spend, effort, then stable project IDs.
            if (-value,spend,effort,ids)<(-best[0],best[2],best[3],best[1]):
                best=(value,ids,spend,effort)
    return {"selected":list(best[1]),"npv_kusd":best[0],"investment_kusd":best[2],
            "engineer_months":best[3],"feasible_subsets":feasible}
