"""Skill-constrained shift roster using MILP, with hard coverage and rest.

Toy two-day plan. People IDs are fabricated; no personal attributes or
individual performance scores. Pay rates/capacity are fictional.
"""
from __future__ import annotations
import json
from projects.optimization.model import Model

# Each person may work only one of the two shifts per day.
WORKERS=(
    ("weld_A",("weld",),24,2),("weld_B",("weld",),25,2),
    ("dual_C",("weld","assembly"),28,2),("dual_D",("weld","assembly"),30,2),
    ("assemble_E",("assembly",),21,2),("assemble_F",("assembly",),22,2),
    ("flex_G",("weld","assembly"),35,2),
)
SHIFTS=("day","night")
SKILLS=("weld","assembly")
DAYS=(0,1)
HOURS=8


def build(max_assignments=None):
    """Binary decisions x(worker, day, shift, skill) only for qualified roles."""
    m=Model(); variables={}
    for worker,skills,wage,max_shifts in WORKERS:
        for day in DAYS:
            for shift in SHIFTS:
                for skill in skills:
                    # Night premium; no fictional person can be double-counted.
                    variables[worker,day,shift,skill]=m.var(
                        f"{worker}_{day}_{shift}_{skill}",wage*HOURS*(1.2 if shift=="night" else 1),
                        upper=1,integer=True)
    def terms(match):
        return {i:1 for key,i in variables.items() if match(key)}
    for day in DAYS:
        for shift in SHIFTS:
            for skill in SKILLS:
                m.row(f"coverage_{day}_{shift}_{skill}",
                      terms(lambda k:k[1:]==(day,shift,skill)),lower=1,upper=1)
    for worker,_,_,limit in WORKERS:
        effective=min(limit,max_assignments) if max_assignments is not None else limit
        m.row(worker+"_limit",terms(lambda k:k[0]==worker),upper=effective)
        for day in DAYS:
            m.row(f"{worker}_{day}_one_shift",terms(lambda k:k[0]==worker and k[1]==day),upper=1)
        # Night shift on day 0 then early day shift on day 1 is disallowed.
        m.row(worker+"_rest",terms(lambda k:k[0]==worker and (k[1],k[2]) in ((0,"night"),(1,"day"))),upper=1)
    return m,variables


def check(roster):
    """Verify readable roster: coverage, authorization, rest, wage and hours."""
    lookup={w:(skills,wage,limit) for w,skills,wage,limit in WORKERS}
    cost=0.
    for r in roster:
        worker,day,shift,role=r["worker"],r["day"],r["shift"],r["role"]
        if worker not in lookup or day not in DAYS or shift not in SHIFTS or role not in lookup[worker][0]:
            raise ValueError("Unknown worker, shift or unqualified role")
        cost+=lookup[worker][1]*HOURS*(1.2 if shift=="night" else 1)
    for day in DAYS:
        for shift in SHIFTS:
            for skill in SKILLS:
                if sum((r["day"],r["shift"],r["role"])==(day,shift,skill) for r in roster)!=1:
                    raise ValueError("Incorrect skill coverage")
    for worker,(_,_,limit) in lookup.items():
        assigned=[(r["day"],r["shift"]) for r in roster if r["worker"]==worker]
        if len(assigned)>limit or len(assigned)!=len({d for d,s in assigned}):
            raise ValueError("Shift limit or duplicate shift for worker")
        if (0,"night") in assigned and (1,"day") in assigned:
            raise ValueError("Rest violation")
    return {"labor_usd":float(cost),"total_shift_hours":len(roster)*HOURS,"roster":roster}


def solve():
    model,variables=build()
    x,info=model.solve()
    roster=[{"worker":w,"day":d,"shift":s,"role":r} for (w,d,s,r),i in variables.items() if x[i]>.5]
    out=check(roster)
    if abs(out["labor_usd"]-info["objective_min"])>1e-6:
        raise ValueError("Roster cost differs from objective")
    # A fictional previously used roster. Same coverage, no use of optimum.
    current=[{"worker":w,"day":d,"shift":s,"role":r} for d in DAYS
             for w,s,r in [("dual_C","day","weld"),("dual_D","night","weld"),
                           ("assemble_E","day","assembly"),("flex_G","night","assembly")]]
    return {"synthetic":True,"hours_per_shift":HOURS,"baseline":check(current),
            "optimized":dict(out,solver=info)}


if __name__=="__main__":
    print(json.dumps(solve(),indent=2,allow_nan=False))
