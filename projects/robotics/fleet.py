"""Offline multi-robot allocation and discrete time-space reservations.

Reservation model is point/cell/time based; not continuous swept volumes,
human safety, communications, deadlock completeness or real fleet control.
The entire plan is rejected if any robot is unplanned or the audit fails.
"""
from __future__ import annotations

from collections import deque
import heapq
import json
import numpy as np
from scipy.optimize import linear_sum_assignment

MOVES=((-1,0),(0,-1),(0,1),(1,0),(0,0))


def neighbors(grid,node,*,wait=False):
    for dr,dc in MOVES if wait else MOVES[:-1]:
        r,c=node[0]+dr,node[1]+dc
        if 0<=r<grid.shape[0] and 0<=c<grid.shape[1] and grid[r,c]:
            yield r,c


def shortest_path(grid,start,goal):
    if not grid[start] or not grid[goal]: return None
    q=deque([start]); parent={start:None}
    while q:
        node=q.popleft()
        if node==goal:
            path=[]
            while node is not None:
                path.append(node); node=parent[node]
            return list(reversed(path))
        for neighbor in neighbors(grid,node):
            if neighbor not in parent: parent[neighbor]=node;q.append(neighbor)
    return None


def allocation(grid,robots,jobs):
    """One-to-one static travel-to-pickup assignment, shortest feasible route cost."""
    if len(robots)!=len(jobs) or not robots:
        raise ValueError("Toy allocation requires same nonzero robots and jobs")
    paths=[[shortest_path(grid,r,j) for j in jobs] for r in robots]
    cost=np.array([[len(p)-1 if p else np.inf for p in row] for row in paths],dtype=float)
    try:
        rows,cols=linear_sum_assignment(cost)
    except ValueError:
        return None
    if not np.isfinite(cost[rows,cols]).all(): return None
    return {"assignment":[[int(i),int(j)] for i,j in zip(rows,cols)],"optimal_pickup_steps":int(cost[rows,cols].sum()),
            "fifo_pickup_steps":int(np.trace(cost)) if np.isfinite(np.trace(cost)) else None}


def reserve_path(grid,start,goal,vertices,edges,horizon):
    """A* on (cell,tick). A goal must remain unoccupied through horizon."""
    if (start,0) in vertices or not grid[start] or not grid[goal]: return None
    def h(node): return abs(node[0]-goal[0])+abs(node[1]-goal[1])
    origin=(start,0)
    heap=[(h(start),0,start)]; parent={origin:None}
    while heap:
        _,tick,cell=heapq.heappop(heap)
        state=(cell,tick)
        if cell==goal and all((goal,t) not in vertices for t in range(tick,horizon+1)):
            path=[]
            while state is not None:
                path.append(state[0]);state=parent[state]
            return list(reversed(path))
        if tick>=horizon: continue
        for neighbor in neighbors(grid,cell,wait=True):
            nxt=(neighbor,tick+1)
            # Vertex collision and opposite-edge swap prevented. Waiting is
            # explicit; never assume a vehicle disappears upon goal arrival.
            if nxt in vertices or (neighbor,cell,tick) in edges or nxt in parent: continue
            parent[nxt]=state
            heapq.heappush(heap,(tick+1+h(neighbor),tick+1,neighbor))
    return None


def prioritized(grid,starts,goals,horizon=30):
    if len(starts)!=len(goals) or len(set(starts))!=len(starts) or len(set(goals))!=len(goals) or horizon<1:
        raise ValueError("Invalid fleet task")
    vertices=set();edges=set();plans=[]
    for start,goal in zip(starts,goals):
        path=reserve_path(grid,start,goal,vertices,edges,horizon)
        if path is None: return None
        padded=path+[path[-1]]*(horizon+1-len(path))
        vertices.update((cell,t) for t,cell in enumerate(padded))
        edges.update((a,b,t) for t,(a,b) in enumerate(zip(padded,padded[1:])))
        plans.append(path)
    return plans if audit(grid,plans)["valid"] else None


def audit(grid,plans):
    """Independent pairwise check of cells/edges, including occupied goals."""
    if not plans or any(not path for path in plans):
        return {"valid":False,"vertex_conflicts":0,"swap_conflicts":0,"invalid_moves":1}
    duration=max(len(path) for path in plans)
    padded=[list(path)+[path[-1]]*(duration-len(path)) for path in plans]
    invalid=vertices=swaps=0
    for path in padded:
        for r,c in path:
            invalid+=int(not (0<=r<grid.shape[0] and 0<=c<grid.shape[1] and grid[r,c]))
        invalid+=sum(abs(a[0]-b[0])+abs(a[1]-b[1])>1 for a,b in zip(path,path[1:]))
    for i,path in enumerate(padded):
        for other in padded[i+1:]:
            vertices+=sum(a==b for a,b in zip(path,other))
            swaps+=sum(a==d and b==c and a!=b for a,b,c,d in zip(path,path[1:],other,other[1:]))
    return {"valid":invalid==vertices==swaps==0,"vertex_conflicts":vertices,"swap_conflicts":swaps,"invalid_moves":invalid}


def run():
    grid=np.ones((7,9),dtype=bool)
    grid[[0,-1],:]=False;grid[:,[0,-1]]=False
    # Crossing directions are deliberately conflicting absent coordination.
    starts=[(3,1),(3,7),(1,4)]
    goals=[(3,7),(3,1),(5,4)]
    naive=[shortest_path(grid,start,goal) for start,goal in zip(starts,goals)]
    planned=prioritized(grid,starts,goals,22)
    if planned is None: raise RuntimeError("Synthetic coordination failed")
    def stats(paths):
        return audit(grid,paths)|{"makespan_ticks":max(len(p)-1 for p in paths),"total_arrival_ticks":sum(len(p)-1 for p in paths),
                                  "wait_ticks":sum(a==b for p in paths for a,b in zip(p,p[1:]))}
    # Corridor without passing bay is impossible for two robots exchanging
    # endpoints in finite horizon. Return no plan, not conflicting routes.
    narrow=np.ones((1,5),dtype=bool)
    blocked=prioritized(narrow,[(0,0),(0,4)],[(0,4),(0,0)],12)
    allocated=allocation(grid,[(1,1),(5,7),(1,7)],[(5,6),(1,6),(1,2)])
    return {"synthetic":True,"allocation":allocated,"independent_shortest_paths":stats(naive),
            "prioritized_reservations":stats(planned),"corridor_exchange_no_plan":blocked is None,
            "paths":[[list(c) for c in p] for p in planned]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
