"""Independent *synthetic* fault/permission monitor. Not a safety controller.

This module produces an educational boolean for a simulated grid step, not a
velocity, brake, actuator or safety-rated signal. Real protective functions
must be designed/validated independently by responsible qualified engineers.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import json
import math


@dataclass(frozen=True)
class Snapshot:
    # Timestamp and sequence come from a trusted simulated data source. A
    # real system needs authenticated identity, receipt time and watchdogs.
    sample_s: float
    sequence: int
    scanner_s: float
    pose_s: float
    route_s: float
    route_revision: int
    map_revision: int
    protective_clear: bool
    estop_clear: bool
    communication_ok: bool
    pose_valid: bool
    route_valid: bool
    frame_valid: bool
    stationary: bool
    position_variance_m2: float


@dataclass(frozen=True)
class Decision:
    permit_simulated_step: bool
    state: str
    reasons: tuple[str,...]


class Supervisor:
    """Latch on any fault and require explicit trusted manual reset.

    Fixture thresholds are synthetic test constants, NOT field settings.
    Startup is inhibited. Reset cannot itself permit a step.
    """
    def __init__(self):
        self.latched=True
        self.last_sequence=-1
        self.last_time=-1.

    def evaluate(self,snapshot,now_s,*,trusted_reset=False):
        if not isinstance(snapshot,Snapshot) or type(trusted_reset) is not bool:
            self.latched=True
            return Decision(False,"inhibited",("invalid_snapshot",))
        numbers=(now_s,snapshot.sample_s,snapshot.scanner_s,snapshot.pose_s,snapshot.route_s,snapshot.position_variance_m2)
        flags=(snapshot.protective_clear,snapshot.estop_clear,snapshot.communication_ok,snapshot.pose_valid,
               snapshot.route_valid,snapshot.frame_valid,snapshot.stationary)
        if (any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in numbers)
                or any(type(v) is not bool for v in flags)
                or any(type(v) is not int or v<0 for v in (snapshot.sequence,snapshot.route_revision,snapshot.map_revision))):
            self.latched=True
            return Decision(False,"inhibited",("invalid_snapshot",))
        reasons=[]
        if now_s<self.last_time or snapshot.sequence<=self.last_sequence:
            reasons.append("nonmonotonic_or_replayed")
        # Updating receipt sequence after validation bounds replays. Time
        # remains monotonic even when a malformed/replayed sample is rejected.
        self.last_time=max(self.last_time,now_s)
        self.last_sequence=max(self.last_sequence,snapshot.sequence)
        for label,stamp,limit in (("sample",snapshot.sample_s,.25),("scanner",snapshot.scanner_s,.20),
                                  ("pose",snapshot.pose_s,.35),("route",snapshot.route_s,2.)):
            if stamp>now_s or now_s-stamp>limit+1e-12:
                reasons.append(f"{label}_stale_or_future")
        if not snapshot.communication_ok: reasons.append("communications_lost")
        if not snapshot.estop_clear: reasons.append("estop_active")
        if not snapshot.protective_clear: reasons.append("protective_field_occupied")
        if not snapshot.pose_valid or snapshot.position_variance_m2>.16: reasons.append("localization_unavailable")
        if not snapshot.frame_valid: reasons.append("frame_invalid")
        if not snapshot.route_valid or snapshot.route_revision!=snapshot.map_revision: reasons.append("route_invalid_or_stale")
        if reasons:
            self.latched=True
            return Decision(False,"inhibited",tuple(reasons))
        if self.latched:
            if trusted_reset and snapshot.stationary:
                self.latched=False
                return Decision(False,"reset_acknowledged",("new_cycle_required",))
            return Decision(False,"inhibited",("manual_reset_required",))
        if trusted_reset:
            return Decision(False,"ready_no_step_on_reset",("new_cycle_required",))
        return Decision(True,"simulated_step_permitted",())


def valid_snapshot(now,sequence,revision=1):
    """A fresh synthetic record for fault-injection tests; not sensor hardware."""
    return Snapshot(now,sequence,now,now,now,revision,revision,True,True,True,True,True,True,True,.02)


def run():
    supervisor=Supervisor()
    scenarios=[]; now=1.; seq=1
    def record(label,**changes):
        nonlocal now,seq
        reset=changes.pop("trusted_reset",False)
        override=changes.pop("override_sequence",seq)
        snap=replace(valid_snapshot(now,override),**changes)
        out=supervisor.evaluate(snap,now,trusted_reset=reset)
        scenarios.append({"case":label,"decision":out.state,"permit":out.permit_simulated_step,"reasons":list(out.reasons)})
        now+=.1;seq+=1
    record("startup inhibited")
    record("explicit reset",trusted_reset=True)
    record("healthy next cycle")
    # Every injected failure and every first healthy sample AFTER fault must
    # be blocked. Reset+new cycle is independently exercised for each case.
    faults=[("scanner stale",{"scanner_s":0.}),("estop",{"estop_clear":False}),
            ("protective field",{"protective_clear":False}),("link lost",{"communication_ok":False}),
            ("uncertain pose",{"position_variance_m2":.5}),("wrong frame",{"frame_valid":False}),
            ("map revision mismatch",{"route_revision":0}),("invalid route",{"route_valid":False}),
            ("replay",{"override_sequence":0}),("future stamp",{"pose_s":999.}),
            ("NaN covariance",{"position_variance_m2":float("nan")})]
    for label,changes in faults:
        record(label,**changes)
        assert not scenarios[-1]["permit"]
        record("healthy but latched")
        assert not scenarios[-1]["permit"]
        record("attempt reset while moving",trusted_reset=True,stationary=False)
        assert not scenarios[-1]["permit"]
        record("stationary trusted reset",trusted_reset=True)
        assert not scenarios[-1]["permit"]
        record("fresh after reset")
        assert scenarios[-1]["permit"]
    return {"synthetic":True,"fault_cases":len(faults),"faults_blocked":len(faults),
            "total_evaluations":len(scenarios),"trace":scenarios,
            "scope":"logical permission for simulated steps only; no actuator connection"}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
