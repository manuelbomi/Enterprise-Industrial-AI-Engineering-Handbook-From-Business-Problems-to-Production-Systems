"""Offline numerical control exercises: P/PID/MPC and path tracking.

The plant, limits and gains are fictional teaching values. These functions
never publish velocity, torque or hardware commands. They cannot establish
physical stopping safety, actuator authority or stability of a real robot.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.optimize import minimize, LinearConstraint
from projects.robotics.geometry import integrate, wrap

DT=.1
TAU=.55
A=float(np.exp(-DT/TAU))
B=1-A
MAX_INPUT=1.4
MAX_CHANGE=.25
HORIZON=10


def desired(step):
    """Known synthetic task schedule, available to all methods at time k."""
    return 0. if step<5 or step>=85 else .8 if step<42 else 1.05


def limit(value,previous):
    return float(np.clip(value,max(0.,previous-MAX_CHANGE),min(MAX_INPUT,previous+MAX_CHANGE)))


class PID:
    def __init__(self,kp,ki,kd):
        self.kp,self.ki,self.kd=kp,ki,kd
        self.integral=0.;self.last_measurement=0.;self.filtered_derivative=0.

    def calculate(self,target,measurement,previous):
        error=target-measurement
        d=(measurement-self.last_measurement)/DT
        self.filtered_derivative=.7*self.filtered_derivative+.3*d
        self.last_measurement=measurement
        trial=self.integral+error*DT
        unclipped=target+self.kp*error+self.ki*trial-self.kd*self.filtered_derivative
        applied=limit(unclipped,previous)
        # Conditional integration: if saturated and error would push farther
        # into saturation, do not accumulate more integral demand.
        if np.isclose(applied,unclipped) or (unclipped>applied and error<0) or (unclipped<applied and error>0):
            self.integral=trial
        return limit(target+self.kp*error+self.ki*self.integral-self.kd*self.filtered_derivative,previous)


def predictive_plan(speed,previous,target,*,horizon=HORIZON):
    """Optimize an entire simulated input sequence, return None if audit fails.

    Constant-step first-order model: x_{k+1}=A*x_k+B*u_k.
    Rate and input constraints checked independently after optimizer returns.
    No safety certification, no direct external effect.
    """
    target=np.asarray(target,dtype=float)
    if (target.shape!=(horizon,) or horizon<2 or not np.isfinite(target).all()
            or not np.isfinite([speed,previous]).all() or speed<0 or not 0<=previous<=MAX_INPUT):
        raise ValueError("Invalid MPC state/preview")
    powers=A**np.arange(1,horizon+1)
    # x_vector = free_response + G @ input_sequence.
    G=np.zeros((horizon,horizon))
    for i in range(horizon):
        G[i,:i+1]=B*A**np.arange(i,-1,-1)
    D=np.eye(horizon)-np.eye(horizon,k=-1)
    before=np.r_[previous,np.zeros(horizon-1)]
    def objective(u):
        tracking=powers*speed+G@u-target
        changes=D@u-before
        return float(tracking@tracking+.14*(changes@changes))
    def gradient(u):
        return 2*G.T@(powers*speed+G@u-target)+.28*D.T@(D@u-before)
    constraints=[LinearConstraint(D,before-MAX_CHANGE,before+MAX_CHANGE),
                 LinearConstraint(G,-powers*speed,MAX_INPUT-powers*speed)]
    result=minimize(objective,np.full(horizon,previous),jac=gradient,method="SLSQP",
                    bounds=[(0.,MAX_INPUT)]*horizon,constraints=constraints,
                    options={"maxiter":80,"ftol":1e-9})
    u=result.x
    predicted=powers*speed+G@u
    if (not result.success or not np.isfinite(u).all() or np.any(u< -1e-7) or np.any(u>MAX_INPUT+1e-7)
            or np.any(abs(D@u-before)>MAX_CHANGE+1e-7) or np.any(predicted< -1e-7) or np.any(predicted>MAX_INPUT+1e-7)):
        return None
    return u


def speed_trial(seed,scenario,method):
    if scenario not in ("nominal","load_shift") or method not in ("p","pid","mpc"):
        raise ValueError("Unknown experiment")
    rng=np.random.default_rng(seed)
    controller=PID(.8,0.,0.) if method=="p" else PID(.9,1.1,.04)
    speed=0.;previous=0.;speeds=[];targets=[];inputs=[];failed=0
    for k in range(105):
        target=desired(k)
        # Same seed and time-correlated disturbance for all methods.
        sensor_noise=rng.normal(0,.008)
        disturbance=rng.normal(0,.005)
        actual_tau=TAU if scenario=="nominal" else .8
        measured=max(0.,speed+sensor_noise)
        if method=="mpc":
            preview=np.array([desired(k+i) for i in range(HORIZON)])
            plan=predictive_plan(measured,previous,preview)
            if plan is None:
                # Abort this numerical episode. Do not invent a physical
                # fallback input or silently accept an infeasible plan.
                failed+=1;break
            u=float(plan[0])
        else:
            u=controller.calculate(target,measured,previous)
        alpha=np.exp(-DT/actual_tau)
        # Unmodeled load acts as a persistent reduction in equilibrium speed.
        load=.18 if scenario=="load_shift" and 25<=k<75 else 0.
        speed=max(0.,alpha*speed+(1-alpha)*(u-load)+disturbance)
        speeds.append(speed);targets.append(target);inputs.append(u);previous=u
    speed_array=np.array(speeds); target_array=np.array(targets); u=np.array(inputs)
    if not len(u): raise RuntimeError("No simulated control steps")
    max_change=float(np.max(abs(np.diff(np.r_[0.,u]))))
    return {"seed":seed,"scenario":scenario,"method":method,"steps":len(u),"solver_failures":failed,
            "speed_rmse_m_s":float(np.sqrt(np.mean((speed_array-target_array)**2))),
            "max_speed_m_s":float(speed_array.max()),"input_max":float(u.max()),"max_input_change":max_change,
            "input_constraint_violations":int(np.sum((u<-1e-7)|(u>MAX_INPUT+1e-7)))+int(np.sum(abs(np.diff(np.r_[0.,u]))>MAX_CHANGE+1e-7))},speed_array,target_array,u


def track_arc(method):
    """Compare geometric waypoint heading and pure pursuit on empty plane."""
    if method not in ("heading","pure_pursuit"):
        raise ValueError("Unknown tracking method")
    s=np.linspace(0,1.65,331)
    ref=np.column_stack((3*np.sin(s),3*(1-np.cos(s))))
    pose=np.array([-.1,-.35,.06]); progress=0; history=[pose.copy()]
    for step in range(140):
        # Closest point from prior progress prevents jumps backwards.
        progress+=int(np.argmin(np.linalg.norm(ref[progress:]-pose[:2],axis=1)))
        if progress>=len(ref)-3 and np.linalg.norm(ref[-1]-pose[:2])<.18:
            break
        offset=20 if method=="heading" else 38
        waypoint=ref[min(progress+offset,len(ref)-1)]
        delta=waypoint-pose[:2]
        angle=float(wrap(np.arctan2(delta[1],delta[0])-pose[2]))
        speed=.45
        if method=="heading":
            omega=np.clip(1.8*angle,-.8,.8)
        else:
            # Curvature = 2 sin(alpha)/actual lookahead distance.
            omega=np.clip(speed*2*np.sin(angle)/max(np.linalg.norm(delta),.12),-.8,.8)
        pose=integrate(pose,speed,omega,DT);history.append(pose.copy())
    history=np.array(history)
    errors=np.min(np.linalg.norm(history[:,None,:2]-ref[None,:,:],axis=-1),axis=1)
    return {"method":method,"steps":len(history)-1,"cross_track_rmse_m":float(np.sqrt(np.mean(errors**2))),
            "goal_error_m":float(np.linalg.norm(history[-1,:2]-ref[-1]))},ref,history


def run():
    rows=[speed_trial(seed,scenario,method)[0] for scenario in ("nominal","load_shift") for seed in (319,819) for method in ("p","pid","mpc")]
    summary={s:{m:{"mean_speed_rmse_m_s":float(np.mean([r["speed_rmse_m_s"] for r in rows if r["scenario"]==s and r["method"]==m])),
                    "constraint_violations":sum(r["input_constraint_violations"] for r in rows if r["scenario"]==s and r["method"]==m),
                    "solver_failures":sum(r["solver_failures"] for r in rows if r["scenario"]==s and r["method"]==m)}
                for m in ("p","pid","mpc")} for s in ("nominal","load_shift")}
    tracks=[track_arc(m)[0] for m in ("heading","pure_pursuit")]
    return {"synthetic":True,"dt_s":DT,"horizon_steps":HORIZON,"seeds":[319,819],
            "speed_control_summary":summary,"speed_runs":rows,"empty_plane_tracking":tracks}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
