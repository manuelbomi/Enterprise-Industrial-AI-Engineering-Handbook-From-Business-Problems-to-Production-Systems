"""Warehouse work queue → route reservations → abstract fault-gated mission.

Reuse Volume 09's actual mapping/planning/supervisor, localization and fleet
audit. The EKF exercise is paired on its own trajectory, not coupled to the
grid mission; no simulated velocity or real actuator interface exists.
"""
from projects.robotics.fleet import run as fleet_run
from projects.robotics.localization import evaluate
from projects.robotics.warehouse_mission import run_mission
from projects.capstones.common import write_reviews, emit


def run():
    fleet=fleet_run()
    localization,_,_=evaluate(1451,"degraded")
    recovered=run_mission()
    closed=run_mission(closure=True)
    for mission in (recovered,closed):
        if any(row["advanced"] and not row["permit"] for row in mission["trace"]):
            raise RuntimeError("abstract progression violated independent gate")
    if not recovered["reached_goal"] or closed["reached_goal"]:
        raise RuntimeError("fault fixture unexpected")
    def summary(m):
        return {k:v for k,v in m.items() if k!="trace"}|{"denied_progressions":sum(r["advanced"] and not r["permit"] for r in m["trace"])}
    # WMS mock receives an exception for human review; never dispatch or move.
    ledger=write_reviews("warehouse-demo","warehouse-review",
                         [("closed-aisle",{"status":"blocked","reason":"route unavailable"})],"grid-supervisor-v1")
    return {"fleet":fleet,"localization":localization,
            "recoverable_mission":summary(recovered),"closed_aisle_mission":summary(closed),
            "ledger":ledger,"boundary":"Abstract grid and independent synthetic fault gate; not ROS or safety-rated control."}


if __name__=="__main__":emit(run)
