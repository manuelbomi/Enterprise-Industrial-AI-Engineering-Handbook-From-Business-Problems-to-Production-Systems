"""CP-SAT job-shop scheduling with machine outages, precedence and due dates.

One machine handles one operation at a time. All durations are integer hours
for CP-SAT. A validated serial schedule is a deliberately simple baseline.
"""
from __future__ import annotations
import json
import time

# Job ID -> (ordered (machine, duration hours) operations, due hour, priority)
JOBS={
    "lift_frame":([("weld",5),("paint",3),("assembly",4)],17,2),
    "truck_body":([("weld",4),("paint",4),("assembly",3)],15,3),
    "service_module":([("paint",2),("weld",3),("assembly",2)],13,1),
    "prototype":([("weld",3),("assembly",5)],22,1),
}
BREAKS={"weld":[(7,9)],"paint":[(10,12)],"assembly":[(16,18)]}
HORIZON=sum(p for ops,_,_ in JOBS.values() for _,p in ops)+sum(b-a for spans in BREAKS.values() for a,b in spans)+20


def check(schedule):
    """Independently verify exact coverage, duration, precedence and overlaps."""
    expected={(job,k):(machine,duration) for job,(ops,_,_) in JOBS.items()
              for k,(machine,duration) in enumerate(ops)}
    by_key={}; machine_use={m:list(spans) for m,spans in BREAKS.items()}
    for operation in schedule:
        key=(operation["job"],operation["step"])
        if key in by_key or key not in expected:
            raise ValueError("Duplicate or unknown operation")
        machine,duration=expected[key]
        start,end=operation["start_h"],operation["end_h"]
        if (operation["machine"]!=machine or type(start)!=int or type(end)!=int
                or start<0 or end-start!=duration or end>HORIZON):
            raise ValueError("Invalid operation time/machine")
        by_key[key]=operation
        machine_use.setdefault(machine,[]).append((start,end))
    if set(by_key)!=set(expected):
        raise ValueError("Missing operations")
    for job,(ops,_,_) in JOBS.items():
        for step in range(1,len(ops)):
            if by_key[job,step]["start_h"]<by_key[job,step-1]["end_h"]:
                raise ValueError("Precedence violation")
    for machine,intervals in machine_use.items():
        intervals.sort()
        if any(a[1]>b[0] for a,b in zip(intervals,intervals[1:])):
            raise ValueError(f"Machine overlap/outage: {machine}")
    completion={j:by_key[j,len(ops)-1]["end_h"] for j,(ops,_,_) in JOBS.items()}
    tardiness={j:max(0,completion[j]-due) for j,(_,due,_) in JOBS.items()}
    return {"makespan_h":max(completion.values()),"weighted_tardiness_h":sum(
        tardiness[j]*priority for j,(_,_,priority) in JOBS.items()),
        "completion_h":completion,"tardiness_h":tardiness}


def serial_baseline():
    """Earliest-due-date, one job at a time, respecting maintenance breaks."""
    result=[]; cursor=0
    for job,(ops,_,_) in sorted(JOBS.items(),key=lambda x:x[1][1]):
        for step,(machine,duration) in enumerate(ops):
            for a,b in BREAKS[machine]:
                if cursor<b and cursor+duration>a:
                    cursor=b
            result.append({"job":job,"step":step,"machine":machine,"start_h":cursor,
                           "end_h":cursor+duration})
            cursor+=duration
    check(result)
    return result


def optimize():
    from ortools.sat.python import cp_model
    model=cp_model.CpModel(); variables={}; by_machine={m:[] for m in BREAKS}
    completion=[]; weighted_tardiness=[]
    for job,(ops,due,priority) in JOBS.items():
        previous=None
        for step,(machine,duration) in enumerate(ops):
            start=model.new_int_var(0,HORIZON,f"{job}_{step}_start")
            end=model.new_int_var(0,HORIZON,f"{job}_{step}_end")
            interval=model.new_interval_var(start,duration,end,f"{job}_{step}")
            variables[job,step]=(machine,start,end)
            by_machine[machine].append(interval)
            if previous is not None:
                model.add(start>=previous)
            previous=end
        completion.append(previous)
        late=model.new_int_var(0,HORIZON,job+"_late")
        model.add_max_equality(late,[previous-due,0])
        weighted_tardiness.append(priority*late)
    for machine,intervals in by_machine.items():
        for a,b in BREAKS[machine]:
            intervals.append(model.new_fixed_size_interval_var(a,b-a,f"{machine}_maintenance_{a}"))
        model.add_no_overlap(intervals)
    makespan=model.new_int_var(0,HORIZON,"makespan")
    model.add_max_equality(makespan,completion)
    # Lexicographic priorities encoded with a provably dominant multiplier:
    # tardiness is integer, makespan ranges 0..HORIZON, so one unit of
    # weighted tardiness improvement dominates every possible makespan gain.
    model.minimize((HORIZON+1)*sum(weighted_tardiness)+makespan)
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=30
    solver.parameters.num_search_workers=1
    solver.parameters.random_seed=42
    start=time.perf_counter()
    status=solver.solve(model)
    elapsed=time.perf_counter()-start
    if status!=cp_model.OPTIMAL:
        raise RuntimeError(f"Scheduling stopped: {solver.status_name(status)}")
    schedule=[{"job":job,"step":step,"machine":machine,"start_h":int(solver.value(start)),
               "end_h":int(solver.value(end))}
              for (job,step),(machine,start,end) in variables.items()]
    metrics=check(schedule)
    if solver.objective_value!=(HORIZON+1)*metrics["weighted_tardiness_h"]+metrics["makespan_h"]:
        raise ValueError("Schedule objective differs from independently evaluated cost")
    return schedule,dict(metrics,status="optimal",solver_objective=solver.objective_value,
                         best_bound=solver.best_objective_bound,solve_seconds=elapsed)


def run():
    baseline=serial_baseline()
    schedule,metrics=optimize()
    return {"synthetic":True,"baseline":dict(check(baseline),schedule=baseline),
            "optimized":dict(metrics,schedule=schedule),"machine_breaks":BREAKS,
            "job_due_h":{j:d for j,(_,d,_) in JOBS.items()}}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
