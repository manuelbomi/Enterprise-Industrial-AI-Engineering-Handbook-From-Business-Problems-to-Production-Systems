"""Footprint-aware grid routes: Dijkstra, A*, dynamic map and audit.

Educational 4-connected center routes. The inflation assumes a circular
footprint and conservative full-cell clearance on a static grid; not
a validated trajectory, safety scanner field or stopping-distance design.
"""
from __future__ import annotations

import heapq
import json
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import distance_transform_edt
from projects.robotics.mapping import RESOLUTION, warehouse, map_experiment

NEIGHBORS=((-1,0),(0,-1),(0,1),(1,0))


@dataclass(frozen=True)
class Route:
    cells: tuple[tuple[int,int], ...]
    cost: float
    expanded: int
    distance_m: float


def navigation_grid(status,radius_m=.20,resolution=RESOLUTION):
    """Unknown (-1), occupied (1), and beyond map all prohibited.

    Center-distance EDT over padded blocked cells. Subtract a full cell
    diagonal: half for obstacle cell extent, half for possible robot center
    anywhere in candidate cell. Conservative for ideal circular footprint.
    """
    status=np.asarray(status)
    if status.ndim!=2 or not np.isin(status,[-1,0,1]).all() or not np.isfinite([radius_m,resolution]).all() or radius_m<0 or resolution<=0:
        raise ValueError("Invalid map/footprint")
    blocked=status!=0
    d=distance_transform_edt(np.pad(~blocked,1,constant_values=False))[1:-1,1:-1]*resolution
    clearance=d-np.sqrt(2)*resolution
    valid=(~blocked)&(clearance>radius_m)
    return valid,clearance


def in_grid(cell,shape):
    return isinstance(cell,tuple) and len(cell)==2 and all(isinstance(v,(int,np.integer)) for v in cell) and all(0<=v<s for v,s in zip(cell,shape))


def search(valid,clearance,start,goal,*,method="astar",resolution=RESOLUTION,clearance_penalty=.12):
    """Cost per edge = length + nonnegative narrow-clearance penalty.

    Manhattan distance × resolution is an admissible heuristic for 4-neighbor
    moves. Dijkstra's heuristic is zero; both optimize exactly this grid cost.
    """
    valid=np.asarray(valid,dtype=bool); clearance=np.asarray(clearance,dtype=float)
    if (valid.ndim!=2 or clearance.shape!=valid.shape or not np.isfinite(clearance).all()
            or method not in ("astar","dijkstra") or not np.isfinite([resolution,clearance_penalty]).all()
            or resolution<=0 or clearance_penalty<0):
        raise ValueError("Invalid planner input")
    if not(in_grid(start,valid.shape) and in_grid(goal,valid.shape) and valid[start] and valid[goal]):
        return None
    def heuristic(cell):
        return (abs(cell[0]-goal[0])+abs(cell[1]-goal[1]))*resolution if method=="astar" else 0.
    best={start:0.}; parent={start:None}; heap=[(heuristic(start),0.,start)]; expanded=0
    while heap:
        _,g,node=heapq.heappop(heap)
        if g>best[node]+1e-12: continue  # outdated queue entry
        expanded+=1
        if node==goal:
            cells=[]; cursor=node
            while cursor is not None:
                cells.append(cursor); cursor=parent[cursor]
            cells=tuple(reversed(cells))
            return Route(cells,g,expanded,(len(cells)-1)*resolution)
        for dr,dc in NEIGHBORS:
            neighbor=node[0]+dr,node[1]+dc
            if not in_grid(neighbor,valid.shape) or not valid[neighbor]: continue
            # Clearance cost discourages but does not prohibit permitted narrow
            # regions; hard clearance is already enforced by navigation_grid.
            edge=resolution+clearance_penalty*resolution/max(clearance[neighbor],resolution)
            candidate=g+edge
            if candidate+1e-12<best.get(neighbor,float("inf")):
                best[neighbor]=candidate; parent[neighbor]=node
                heapq.heappush(heap,(candidate+heuristic(neighbor),candidate,neighbor))
    return None


def audit_route(status,cells,radius_m=.20,resolution=RESOLUTION):
    """Independent geometric audit of every axis-aligned center-to-center segment.

    Distance from segment's bounding box (exact for axis-aligned segment) to
    each blocked square; map boundary is blocked. Does not certify dynamics.
    """
    status=np.asarray(status)
    if status.ndim!=2 or not np.isin(status,[-1,0,1]).all() or not cells or radius_m<0 or resolution<=0:
        return False,None
    padded=np.pad(status,1,constant_values=1)
    blocked=np.argwhere(padded!=0)-1
    lower=blocked*resolution; upper=(blocked+1)*resolution
    minimum=float("inf")
    if not all(in_grid(c,status.shape) and status[c]==0 for c in cells):
        return False,None
    segments=list(zip(cells,cells[1:])) if len(cells)>1 else [(cells[0],cells[0])]
    for a,b in segments:
        if abs(a[0]-b[0])+abs(a[1]-b[1])>1:
            return False,None
        x=(np.array(a)+.5)*resolution; y=(np.array(b)+.5)*resolution
        lo=np.minimum(x,y); hi=np.maximum(x,y)
        # Per-axis distances between intervals (zero for overlap).
        gap=np.maximum(np.maximum(lower-hi,lo-upper),0.)
        minimum=min(minimum,float(np.sqrt(np.sum(gap*gap,axis=1)).min()))
    return minimum>radius_m,minimum


def run():
    truth,mapper,_=map_experiment()
    status=mapper.navigation_map()
    valid,clearance=navigation_grid(status)
    start=(3,4); goal=(36,52)
    baseline=search(valid,clearance,start,goal,method="dijkstra")
    astar=search(valid,clearance,start,goal)
    if baseline is None or astar is None:
        raise RuntimeError("Synthetic mapping route unavailable")
    old_ok,min_clear=audit_route(status,astar.cells)
    assert old_ok and np.isclose(astar.cost,baseline.cost)
    # New local occupancy evidence invalidates the old path. Recompute rather
    # than blindly following stale waypoints.
    obstacle=astar.cells[len(astar.cells)//2]
    changed=status.copy(); changed[obstacle]=1
    old_valid_after,_=audit_route(changed,astar.cells)
    newvalid,newclear=navigation_grid(changed)
    repaired=search(newvalid,newclear,start,goal)
    after_ok,after_min=audit_route(changed,repaired.cells) if repaired else (False,None)
    # A full closure is not a request to relax a safety or unknown constraint.
    closed=status.copy(); closed[20,:]=1
    closed_valid,closed_clear=navigation_grid(closed)
    impossible=search(closed_valid,closed_clear,start,goal)
    def metrics(route):
        return {"grid_cells":len(route.cells),"distance_m":route.distance_m,"objective":route.cost,"expanded_nodes":route.expanded}
    return {"synthetic":True,"footprint_radius_m":.20,"resolution_m":RESOLUTION,"grid_shape":list(status.shape),
            "start":list(start),"goal":list(goal),"dijkstra":metrics(baseline),"astar":metrics(astar),
            "initial_audit":old_ok,"initial_minimum_geometric_clearance_m":min_clear,"new_obstacle_cell":list(obstacle),
            "old_route_valid_after_change":old_valid_after,"replan":metrics(repaired) if repaired else None,
            "replan_audit":after_ok,"replan_minimum_geometric_clearance_m":after_min,
            "full_closure_no_route":impossible is None}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
