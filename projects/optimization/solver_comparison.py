"""Run the same integer production model through several modeling interfaces.

PuLP and Pyomo are modelers, not the solving engine itself. Both use the
local HiGHS solver here. Gurobi is a different commercial solver and is
explicitly opt-in; no cloud/license setup occurs in this code.
"""
from __future__ import annotations
import argparse
import json
import time
import numpy as np
from projects.optimization.production import build, evaluate, enumerate_small

LOTS=np.array([4,6])


def pulp_highs(model):
    import pulp
    problem=pulp.LpProblem("batch_production",pulp.LpMinimize)
    # PuLP 4.x creates variables through the problem (older 3.x examples
    # constructed LpVariable directly). Pin the tested version.
    x=[problem.add_variable(name,lowBound=lo if np.isfinite(lo) else None,
                       upBound=hi if np.isfinite(hi) else None,
                       cat=pulp.LpInteger if integer else pulp.LpContinuous)
       for name,lo,hi,integer in zip(model.names,model.lower,model.upper,model.integer)]
    problem+=pulp.lpSum(c*v for c,v in zip(model.costs,x))
    for name,terms,lo,hi in model.rows:
        expression=pulp.lpSum(coef*x[i] for i,coef in terms.items())
        if lo==hi:
            problem+=expression==lo,name
        else:
            if np.isfinite(lo): problem+=expression>=lo,name+"_lo"
            if np.isfinite(hi): problem+=expression<=hi,name+"_hi"
    solver=pulp.HiGHS(msg=False,timeLimit=30,gapRel=0.,threads=1)
    start=time.perf_counter(); status=problem.solve(solver); elapsed=time.perf_counter()-start
    if status.status!=pulp.LpSolveStatus.Optimal or not status.has_solution:
        raise RuntimeError(f"PuLP HiGHS status {status.status_str}")
    values=np.array([v.value() for v in x],dtype=float)
    return model.checked(values),elapsed


def pyomo_highs(model):
    import pyomo.environ as pyo
    problem=pyo.ConcreteModel()
    problem.indices=pyo.RangeSet(0,len(model.names)-1)
    problem.x=pyo.Var(problem.indices,domain=pyo.Reals)
    for i in problem.indices:
        v=problem.x[i]
        if model.integer[i]: v.domain=pyo.Integers
        if np.isfinite(model.lower[i]): v.setlb(model.lower[i])
        if np.isfinite(model.upper[i]): v.setub(model.upper[i])
    problem.objective=pyo.Objective(expr=sum(c*problem.x[i] for i,c in enumerate(model.costs)),
                                    sense=pyo.minimize)
    problem.constraints=pyo.ConstraintList()
    for _,terms,lo,hi in model.rows:
        expr=sum(c*problem.x[i] for i,c in terms.items())
        problem.constraints.add((lo if np.isfinite(lo) else None,expr,hi if np.isfinite(hi) else None))
    solver=pyo.SolverFactory("highs")
    if not solver.available(exception_flag=False):
        raise RuntimeError("Install highspy for local Pyomo HiGHS")
    solver.options["time_limit"]=30
    solver.options["mip_rel_gap"]=0.
    solver.options["threads"]=1
    start=time.perf_counter(); result=solver.solve(problem,tee=False); elapsed=time.perf_counter()-start
    pyo.assert_optimal_termination(result)
    values=np.array([pyo.value(problem.x[i]) for i in problem.indices])
    return model.checked(values),elapsed


def gurobi(model):
    """Opt-in tiny local model; use only with an authorized local license.

    Never set WLS/API credentials, token-server parameters or cloud pool.
    Package-only restricted license, if provided by installation, is enough
    for this tiny model; larger usage requires reviewing vendor terms.
    """
    import gurobipy as gp
    from gurobipy import GRB
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag",0)
        env.start()
        with gp.Model("batch_production",env=env) as problem:
            x=[problem.addVar(name=name,lb=lo if np.isfinite(lo) else -GRB.INFINITY,
                              ub=hi if np.isfinite(hi) else GRB.INFINITY,
                              vtype=GRB.INTEGER if integer else GRB.CONTINUOUS)
               for name,lo,hi,integer in zip(model.names,model.lower,model.upper,model.integer)]
            problem.setObjective(gp.quicksum(c*v for c,v in zip(model.costs,x)),GRB.MINIMIZE)
            for name,terms,lo,hi in model.rows:
                expr=gp.quicksum(coef*x[i] for i,coef in terms.items())
                if lo==hi: problem.addConstr(expr==lo,name=name)
                else:
                    if np.isfinite(lo): problem.addConstr(expr>=lo,name=name+"_lo")
                    if np.isfinite(hi): problem.addConstr(expr<=hi,name=name+"_hi")
            problem.Params.TimeLimit=30
            problem.Params.MIPGap=0.
            problem.Params.Threads=1
            start=time.perf_counter(); problem.optimize(); elapsed=time.perf_counter()-start
            if problem.Status!=GRB.OPTIMAL:
                raise RuntimeError(f"Gurobi status {problem.Status}; no optimal solution")
            values=np.array([v.X for v in x])
    return model.checked(values),elapsed


def run(include_gurobi=False):
    model=build(LOTS)
    oracle,_=enumerate_small(model)
    x,info=model.solve()
    result={"SciPy_HiGHS":dict(evaluate(x,LOTS),solve_seconds=info["solve_seconds"])}
    solvers={"PuLP_HiGHS":pulp_highs,"Pyomo_HiGHS":pyomo_highs}
    if include_gurobi:
        solvers["Gurobi"]=gurobi
    for name,fn in solvers.items():
        x,elapsed=fn(model)
        # No claim of identical tie-breaks: verify feasibility and the same objective.
        if not np.isclose(np.dot(model.costs,x),oracle,rtol=1e-9,atol=1e-5):
            raise RuntimeError(f"{name} does not match independent optimum")
        result[name]=dict(evaluate(np.rint(x),LOTS),solve_seconds=elapsed)
    return {"synthetic":True,"status":"optimal_checked","lot_sizes":LOTS.tolist(),
            "oracle_max_margin_usd":-oracle,"solvers":result,
            "gurobi_opted_in":include_gurobi}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-gurobi",action="store_true",help="Only with authorized local non-cloud license.")
    print(json.dumps(run(parser.parse_args().local_gurobi),indent=2,allow_nan=False))
