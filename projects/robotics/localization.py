"""Paired offline differential-drive sensor fusion with an extended Kalman filter.

Only synthetic observations at or before the current time enter the filter.
Reference truth is used ONLY to score after prediction, not as a filter input.
Independent trajectories and dropout/slip/outlier fault scenarios.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.stats import chi2
from projects.robotics.geometry import integrate, wrap, finite_vector, differential_twist

DT = .1  # simulated seconds; not a physical controller timing requirement
STEPS = 500
BEACON_STD = np.array([.13, .13, .045])  # m,m,rad synthetic pose source
R = np.diag(BEACON_STD**2)
# Declared process model, not fitted on test data. Q is per-step covariance
# including encoder/IMU errors and unmodeled slip/bias changes.
Q = np.diag([.025**2, .025**2, .018**2, .0015**2])
NIS_GATE = float(chi2.ppf(.99, df=3))


def predict(state, covariance, velocity, gyro, dt=DT):
    """x=[world x, world y, yaw, gyro bias rad/s]. Midpoint integration."""
    state = finite_vector(state, (4,), "state")
    covariance = finite_vector(covariance, (4,4), "covariance")
    if not np.isfinite([velocity,gyro,dt]).all() or dt <= 0:
        raise ValueError("Invalid time or observation")
    x, y, yaw, bias = state
    # Rate measured by IMU: true yaw rate + bias + noise.
    # Midpoint is a small-step approximation; Jacobian uses same motion model.
    turn = (gyro-bias)*dt
    middle = yaw+turn/2
    travel = velocity*dt
    advanced = np.array([x+travel*np.cos(middle),y+travel*np.sin(middle),float(wrap(yaw+turn)),bias])
    F = np.eye(4)
    F[0,2] = -travel*np.sin(middle)
    F[1,2] = travel*np.cos(middle)
    F[0,3] = travel*np.sin(middle)*dt/2
    F[1,3] = -travel*np.cos(middle)*dt/2
    F[2,3] = -dt
    return advanced, F@covariance@F.T + Q*(dt/DT)


def update(state, covariance, measurement, *, gate=True):
    """Pose update with angle-wrapped residual and Joseph covariance form."""
    state = finite_vector(state,(4,),"state")
    covariance = finite_vector(covariance,(4,4),"covariance")
    z = finite_vector(measurement,(3,),"beacon pose")
    H = np.eye(4)[:3]
    residual = z-H@state
    residual[2] = wrap(residual[2])
    S = H@covariance@H.T+R
    nis = float(residual@np.linalg.solve(S,residual))
    if gate and nis > NIS_GATE:
        return state, covariance, nis, False
    K = np.linalg.solve(S,H@covariance).T
    posterior = state+K@residual
    posterior[2] = wrap(posterior[2])
    A = np.eye(4)-K@H
    # Joseph form is more numerically stable than subtracting KHP.
    P = A@covariance@A.T+K@R@K.T
    return posterior, (P+P.T)/2, nis, True


def generate(seed, scenario, steps=STEPS):
    if scenario not in {"nominal","degraded","blackout"} or steps<2:
        raise ValueError("Unknown scenario or short trajectory")
    rng = np.random.default_rng(seed)
    truth = np.zeros((steps+1,3))
    observations = []
    phase = rng.uniform(-np.pi,np.pi)
    bias = rng.normal(.035,.008)
    for k in range(1,steps+1):
        t = k*DT
        speed = .65+.22*np.sin(.21*t+phase)
        rate = .25*np.sin(.19*t+phase)+.05
        truth[k] = integrate(truth[k-1],speed,rate,DT)
        bias += rng.normal(0,.0005)
        # Encoders measure wheel angular rates, not global pose. Wheel slip
        # causes biased forward travel and yaw; IMU supplies rate independently.
        left=(speed-.5*rate/2)/.1
        right=(speed+.5*rate/2)/.1
        slip = scenario!="nominal" and 16<=t<26
        left_meas=left*(1.035 if not slip else 1.28)+rng.normal(0,.11)
        right_meas=right*(.985 if not slip else 1.12)+rng.normal(0,.11)
        v_enc,w_enc=differential_twist(left_meas,right_meas,.1,.5)
        gyro=rate+bias+rng.normal(0,.012)
        beacon=None
        outlier=False
        blackout=scenario=="blackout" and 12<=t<38
        # Approximate independent localization source (e.g. validated scan
        # matcher). Never assume GNSS reliable indoors. Missing data is None.
        if k%5==0 and not blackout and rng.random()>(.03 if scenario=="nominal" else .18):
            beacon=truth[k]+rng.normal(0,BEACON_STD)
            if scenario!="nominal" and rng.random()<.12:
                beacon+=np.array([2.5,-1.8,.65])
                outlier=True
            beacon[2]=wrap(beacon[2])
        observations.append((t,v_enc,w_enc,gyro,beacon,outlier))
    return truth,observations


def evaluate(seed,scenario):
    truth,obs=generate(seed,scenario)
    initial=np.array([0.,0.,0.,0.])
    initial_cov=np.diag([.08**2,.08**2,.05**2,.06**2])
    odom=np.zeros(3)
    states={"ekf_gated":initial.copy(),"ekf_ungated":initial.copy()}
    covs={name:initial_cov.copy() for name in states}
    paths={"wheel_only":[odom.copy()],**{name:[initial[:3].copy()] for name in states}}
    nis=[]; errors=[]; nees=[]; accepted=0; rejected=0; true_outliers=0; rejected_outliers=0
    cov_trace=[]
    for idx,(_,v,w,gyro,beacon,outlier) in enumerate(obs,1):
        odom=integrate(odom,v,w,DT)
        paths["wheel_only"].append(odom.copy())
        for name in states:
            state,cov=predict(states[name],covs[name],v,gyro)
            if beacon is not None:
                state,cov,value,taken=update(state,cov,beacon,gate=name=="ekf_gated")
                if name=="ekf_gated":
                    nis.append(value); accepted+=int(taken); rejected+=int(not taken)
                    true_outliers+=int(outlier); rejected_outliers+=int(outlier and not taken)
            states[name],covs[name]=state,cov
            paths[name].append(state[:3].copy())
            if name=="ekf_gated":
                delta=state[:3]-truth[idx]; delta[2]=wrap(delta[2])
                nees.append(float(delta@np.linalg.solve(cov[:3,:3],delta)))
                cov_trace.append(float(np.trace(cov[:2,:2])))
                if np.linalg.eigvalsh(cov).min() < -1e-10:
                    raise RuntimeError("Covariance not positive semidefinite")
    metrics={}
    for name,path in paths.items():
        estimate=np.array(path)
        error=np.linalg.norm(estimate[1:,:2]-truth[1:,:2],axis=1)
        angle=wrap(estimate[1:,2]-truth[1:,2])
        metrics[name]={"position_rmse_m":float(np.sqrt(np.mean(error**2))),
                       "position_p95_m":float(np.quantile(error,.95)),
                       "heading_rmse_deg":float(np.degrees(np.sqrt(np.mean(angle**2)))),
                       "final_position_error_m":float(error[-1])}
    return {"seed":seed,"scenario":scenario,"metrics":metrics,"gate":{"accepted":accepted,"rejected":rejected,
            "injected_outliers":true_outliers,"rejected_outliers":rejected_outliers,
            "mean_nis_all":float(np.mean(nis)) if nis else None,
            "mean_pose_nees":float(np.mean(nees)),"max_position_covariance_trace_m2":max(cov_trace)}},truth,paths


def run():
    # Fixed hyperparameters; independent held-out trajectories. Three seeds
    # per condition do not constitute statistical confidence or field validation.
    rows=[]
    for scenario in ("nominal","degraded","blackout"):
        for seed in (1001,2027,9019):
            row,_,_=evaluate(seed,scenario)
            rows.append(row)
    summary={s:{method:{metric:float(np.mean([r["metrics"][method][metric] for r in rows if r["scenario"]==s]))
                         for metric in rows[0]["metrics"][method]}
                for method in rows[0]["metrics"]} for s in ("nominal","degraded","blackout")}
    return {"synthetic":True,"dt_s":DT,"steps_per_trajectory":STEPS,"nis_gate_df3_99":NIS_GATE,
            "paired_trajectory_count":len(rows),"mean_over_seeds":summary,"runs":rows}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
