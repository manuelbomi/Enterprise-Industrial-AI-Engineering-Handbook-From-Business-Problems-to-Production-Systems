"""End-to-end offline AMR grid mission: mapping -> routing -> fault gate -> log.

No ROS, robot hardware, simulated actuator commands, real dispatch or
enterprise writes. Cell progression represents abstract successful work,
not time-accurate continuous robot motion.
"""
from __future__ import annotations

from dataclasses import replace
import json
from projects.robotics.mapping import map_experiment
from projects.robotics.planning import navigation_grid,search,audit_route
from projects.robotics.safety_supervisor import Supervisor,valid_snapshot


def run_mission(*,closure=False):
    _,mapper,_=map_experiment();status=mapper.navigation_map()
    start=(3,4); goal=(36,52);current=start
    def plan_from(cell):
        valid,clearance=navigation_grid(status)
        proposed=search(valid,clearance,cell,goal)
        if proposed is None or not audit_route(status,proposed.cells)[0]:
            return []
        return list(proposed.cells)
    path=plan_from(current)
    if not path: raise RuntimeError("Synthetic starting route missing")
    supervisor=Supervisor()
    map_revision=route_revision=1
    trace=[]; steps=0; replans=0; denied=0; blocked_faults=0
    for tick in range(1,220):
        now=tick*.1
        reset=tick in (1,15,34)
        hazard=False;link_ok=True
        # Independent synthetic protective input blocks a new obstacle at
        # tick 12 before progression; planner sees updated occupancy.
        if tick==12:
            if closure: status[20,:]=1
            else: status[path[min(5,len(path)-1)]]=1
            map_revision+=1
            hazard=True
        if tick==13:
            path=plan_from(current);replans+=1
            if path: route_revision=map_revision
        if 30<=tick<=32:
            link_ok=False
        route_clear=bool(path) and audit_route(status,path[:2])[0] and path[0]==current
        snapshot=replace(valid_snapshot(now,tick,route_revision),
                         map_revision=map_revision, route_valid=route_clear,
                         protective_clear=not hazard, communication_ok=link_ok)
        decision=supervisor.evaluate(snapshot,now,trusted_reset=reset)
        before=current
        if decision.permit_simulated_step and len(path)>1:
            # Separate abstract edge audit immediately before progression.
            assert audit_route(status,path[:2])[0]
            current=path[1]; path=path[1:]; steps+=1
        else:
            denied+=1
        if hazard or not link_ok:
            blocked_faults+=int(before==current and not decision.permit_simulated_step)
        trace.append({"tick":tick,"cell":list(current),"map_revision":map_revision,"route_revision":route_revision,
                      "permit":decision.permit_simulated_step,"advanced":before!=current,"state":decision.state,
                      "reasons":list(decision.reasons)})
        if current==goal: break
        if not path and tick>=16: break  # unresolved, escalate rather than proceed
    return {"synthetic":True,"closure":closure,"reached_goal":current==goal,"goal":list(goal),"last_cell":list(current),
            "abstract_steps":steps,"denied_or_no_step_ticks":denied,"replans":replans,"blocked_injected_fault_ticks":blocked_faults,
            "trace":trace}


def run():
    repaired=run_mission();unavailable=run_mission(closure=True)
    assert repaired["reached_goal"] and repaired["blocked_injected_fault_ticks"]==4
    assert not unavailable["reached_goal"] and unavailable["blocked_injected_fault_ticks"]==1
    # Trace demonstrates no simulated progression when the gate denies it.
    assert all(not row["advanced"] or row["permit"] for mission in (repaired,unavailable) for row in mission["trace"])
    return {"synthetic":True,"recoverable_mission":repaired,"closed_aisle_mission":unavailable,
            "boundary":"abstract grid progression, not physical actuation, timing or verified safety"}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
