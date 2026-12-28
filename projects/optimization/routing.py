"""Capacity and time-window constrained service van routing with OR-Tools.

All customer coordinates are fictional grid points. Travel time is Manhattan
distance + handling assumptions, not real street, traffic or route guidance.
"""
from __future__ import annotations
import json
import time

# depot followed by six fictional service sites: x, y (grid units), payload,
# earliest service start and latest service start in abstract minutes.
SITES=((0,0,0,0,120),(2,4,2,5,45),(3,6,2,10,70),(5,2,3,0,60),
       (8,4,2,15,90),(8,7,2,20,105),(1,8,1,15,80))
CAPACITY=6
SERVICE=5
SHIFT_END=120
VEHICLES=2


def travel(i,j):
    a,b=SITES[i],SITES[j]
    return 2*(abs(a[0]-b[0])+abs(a[1]-b[1]))


def evaluate(routes):
    """Reconstruct earliest feasible arrival, loads and total travel cost.

    For this lab, waiting is allowed without limit at a site. No breaks,
    traffic, prohibited roads, depot loading delays or real addresses.
    """
    if len(routes)!=VEHICLES:
        raise ValueError("Unexpected number of vehicles")
    served=[]; total=0; details=[]
    for route in routes:
        now=0; prev=0; load=0; steps=[]; distance=0
        for node in route:
            if not isinstance(node,int) or not 1<=node<len(SITES):
                raise ValueError("Invalid site")
            _,_,demand,early,late=SITES[node]
            leg=travel(prev,node)
            now=max(now+leg,early)
            if now>late:
                raise ValueError("Time window violated")
            load+=demand
            if load>CAPACITY:
                raise ValueError("Van capacity violated")
            steps.append({"site":node,"service_start_min":now})
            now+=SERVICE
            served.append(node); prev=node; distance+=leg
        distance+=travel(prev,0); now+=travel(prev,0)
        if now>SHIFT_END:
            raise ValueError("Shift end exceeded")
        total+=distance
        details.append({"sites":list(route),"load":load,"return_min":now,"travel_min":distance,"stops":steps})
    if sorted(served)!=list(range(1,len(SITES))):
        raise ValueError("Missing or duplicate customer visit")
    return {"travel_minutes":total,"vehicles":details}


def optimize():
    from ortools.constraint_solver import pywrapcp,routing_enums_pb2
    manager=pywrapcp.RoutingIndexManager(len(SITES),VEHICLES,0)
    model=pywrapcp.RoutingModel(manager)
    def travel_cb(a,b):
        return travel(manager.IndexToNode(a),manager.IndexToNode(b))
    def time_cb(a,b):
        start=manager.IndexToNode(a); end=manager.IndexToNode(b)
        return travel(start,end)+(SERVICE if start else 0)
    def demand_cb(i):
        return SITES[manager.IndexToNode(i)][2]
    travel_index=model.RegisterTransitCallback(travel_cb)
    model.SetArcCostEvaluatorOfAllVehicles(travel_index)
    demand_index=model.RegisterUnaryTransitCallback(demand_cb)
    model.AddDimensionWithVehicleCapacity(demand_index,0,[CAPACITY]*VEHICLES,True,"Capacity")
    time_index=model.RegisterTransitCallback(time_cb)
    model.AddDimension(time_index,SHIFT_END,SHIFT_END,True,"Time")
    dimension=model.GetDimensionOrDie("Time")
    for node,site in enumerate(SITES[1:],1):
        dimension.CumulVar(manager.NodeToIndex(node)).SetRange(site[3],site[4])
    params=pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy=routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic=routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromSeconds(2)
    start=time.perf_counter()
    solution=model.SolveWithParameters(params)
    elapsed=time.perf_counter()-start
    if solution is None:
        raise RuntimeError("No feasible route; do not dispatch")
    routes=[]
    for vehicle in range(VEHICLES):
        index=model.Start(vehicle); order=[]
        while not model.IsEnd(index):
            node=manager.IndexToNode(index)
            if node: order.append(node)
            index=solution.Value(model.NextVar(index))
        routes.append(order)
    result=evaluate(routes)
    if result["travel_minutes"]!=solution.ObjectiveValue():
        raise ValueError("Route objective differs from independently recomputed cost")
    return dict(result,solver_status_code=int(model.status()),solve_seconds=elapsed,
                optimality_proven=False)


def exact_oracle():
    """Only six stops: enumerate permutations and all two-route splits.

    Useful to verify the heuristic objective without making claims of
    optimality for the OR-Tools routing engine on large instances.
    """
    from itertools import permutations
    best=None
    for order in permutations(range(1,len(SITES))):
        for split in range(len(order)+1):
            try:
                plan=evaluate([list(order[:split]),list(order[split:])])
            except ValueError:
                continue
            if best is None or plan["travel_minutes"]<best["travel_minutes"]:
                best=plan
    if best is None:
        raise RuntimeError("No feasible enumerated solution")
    return best


def run():
    # A deliberately fixed current-route fixture, no use of optimal plan.
    # Sites grouped by payload; ordering is service start feasible.
    baseline=evaluate([[1,3,6],[2,4,5]])
    opt=optimize()
    exact=exact_oracle()
    return {"synthetic":True,"baseline":baseline,"optimized":opt,"exact_oracle":exact,
            "heuristic_gap_minutes":opt["travel_minutes"]-exact["travel_minutes"]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
