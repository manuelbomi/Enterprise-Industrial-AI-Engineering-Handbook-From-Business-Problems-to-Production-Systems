"""Discrete-event queue teaching model; times are assumptions, not benchmarks.

One worker per isolated scope/model. A shared production scheduler must define
fairness and global resource quotas in addition to these per-key limits.
"""
from dataclasses import dataclass
from collections import defaultdict,deque
import json

@dataclass(frozen=True)
class Request:
    id:str
    scope:str
    version:int
    arrival_ms:float
    deadline_ms:float


def simulate(requests,max_batch=8,max_wait_ms=3,max_queue=16):
    if min(max_batch,max_queue)<1 or max_wait_ms<0:raise ValueError("invalid queue policy")
    if len({r.id for r in requests})!=len(requests):raise ValueError("duplicate request ID")
    groups=defaultdict(list)
    for r in requests:
        if not 0<=r.arrival_ms<=r.deadline_ms:raise ValueError("invalid timing")
        groups[(r.scope,r.version)].append(r)
    result=[]
    def record(r,status,finished,batch):
        result.append({"id":r.id,"scope":r.scope,"version":r.version,
                       "status":status,"latency_ms":finished-r.arrival_ms,"batch":batch})
    for incoming in groups.values():
        pending=deque(sorted(incoming,key=lambda r:r.arrival_ms));q=deque();now=0.
        while pending or q:
            if not q:now=max(now,pending[0].arrival_ms)
            while pending and pending[0].arrival_ms<=now:
                r=pending.popleft()
                if len(q)>=max_queue:record(r,"overload",now,0)
                else:q.append(r)
            # Wait at most the oldest request's batch window, or until full.
            if len(q)<max_batch and pending and pending[0].arrival_ms<q[0].arrival_ms+max_wait_ms:
                now=max(now,pending[0].arrival_ms);continue
            if len(q)<max_batch and now<q[0].arrival_ms+max_wait_ms:
                now=q[0].arrival_ms+max_wait_ms
                continue
            batch=[q.popleft() for _ in range(min(max_batch,len(q)))]
            active=[]
            for r in batch:
                if now>=r.deadline_ms:record(r,"expired",now,0)
                else:active.append(r)
            if not active:continue
            # Hypothetical overhead + per-item cost. Real GPU/CPU measurements
            # must replace these numbers before sizing a service.
            finish=now+1.0+.35*len(active)
            for r in active:record(r,"complete" if finish<=r.deadline_ms else "expired",finish,len(active))
            now=finish
    return result


def run():
    import numpy as np
    requests=[Request(str(i),"plant-a" if i%5 else "plant-b",1,i*.45,i*.45+12) for i in range(100)]
    output={}
    for size,wait in ((1,0),(8,3)):
        rows=simulate(requests,size,wait)
        completed=[r["latency_ms"] for r in rows if r["status"]=="complete"]
        output[str(size)]={"count":len(rows),"completed":len(completed),
            "overload":sum(r["status"]=="overload" for r in rows),
            "expired":sum(r["status"]=="expired" for r in rows),
            "completed_p95_ms":float(np.percentile(completed,95)) if completed else None}
    return {"assumed_service_ms":"1 + 0.35 * batch_size","results":output}
if __name__=="__main__":print(json.dumps(run(),indent=2))
