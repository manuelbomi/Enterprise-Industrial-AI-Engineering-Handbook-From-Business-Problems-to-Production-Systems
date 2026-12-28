"""Synthetic camera/LiDAR/radar fusion for a single moving object, no actuation.

A fixed ego frame makes the measurement math clear. Real systems must transform
each detection at acquisition timestamp, account for ego motion, calibrate
sensor extrinsics and handle many tracks, occlusion and association uncertainty.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import chi2
from projects.robotics.geometry import finite_vector, wrap

DT = .1
STEPS = 300
LIDAR_STD = .25  # metres per Cartesian axis
RADAR_STD = np.array([.35,.025,.22])  # m, rad, m/s
FX = 320.  # fictional focal length in pixels
CX = 320.
PIXEL_STD = 3.


def project_camera(points_body, fx=FX, fy=FX, cx=CX, cy=240.):
    """Ideal pinhole: body x forward y left z up; optical x right y down z forward."""
    p = np.asarray(points_body,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all() or not np.isfinite([fx,fy,cx,cy]).all() or min(fx,fy)<=0:
        raise ValueError("Invalid camera input")
    if np.any(p[:,0]<=0):
        raise ValueError("Point is behind or on optical plane")
    return np.column_stack((cx-fx*p[:,1]/p[:,0],cy-fy*p[:,2]/p[:,0]))


def motion(state,cov,dt=DT):
    F = np.array([[1,0,dt,0],[0,1,0,dt],[0,0,1,0],[0,0,0,1.]])
    G = np.array([[dt*dt/2,0],[0,dt*dt/2],[dt,0],[0,dt]])
    # White acceleration per step, unit m/s^2; simplified constant-velocity model.
    Q = G@np.diag([.6**2,.6**2])@G.T
    return F@state,F@cov@F.T+Q


def measurement_model(state,kind):
    x,y,vx,vy = state
    if kind=="lidar":
        return state[:2],np.eye(4)[:2],np.eye(2)*LIDAR_STD**2,None
    r=np.hypot(x,y)
    if r<.1:
        raise ValueError("Polar model singular near sensor origin")
    angle=np.arctan2(y,x)
    angle_jac=np.array([-y/r**2,x/r**2,0,0])
    if kind=="camera":
        # The camera observes a horizontal pixel, not depth. The derivative
        # du/dx=fx*y/x^2, du/dy=-fx/x for positive camera depth.
        if x<=.1:
            raise ValueError("Optical plane invalid")
        u=CX-FX*y/x
        return np.array([u]),np.array([[FX*y/x**2,-FX/x,0,0]]),np.array([[PIXEL_STD**2]]),None
    if kind!="radar":
        raise ValueError("Unknown observation type")
    radial=(x*vx+y*vy)/r
    H=np.array([[x/r,y/r,0,0],angle_jac,
                [vx/r-radial*x/r**2,vy/r-radial*y/r**2,x/r,y/r]])
    return np.array([r,angle,radial]),H,np.diag(RADAR_STD**2),1


def correct(state,cov,measurement,kind,*,gated=True):
    expected,H,R,angle_index=measurement_model(state,kind)
    z=finite_vector(measurement,expected.shape,"observation")
    innovation=z-expected
    if angle_index is not None:
        innovation[angle_index]=wrap(innovation[angle_index])
    S=H@cov@H.T+R
    nis=float(innovation@np.linalg.solve(S,innovation))
    if gated and nis>chi2.ppf(.99,len(z)):
        return state,cov,False
    K=np.linalg.solve(S,H@cov).T
    A=np.eye(4)-K@H
    P=A@cov@A.T+K@R@K.T
    return state+K@innovation,(P+P.T)/2,True


def associate(predicted_xy,observed_xy,max_distance_m):
    """Unique gated assignments; dummy columns let each track remain unmatched.

    A real association should use predicted uncertainty and appearance/track
    lifecycle, and evaluate identity switches. Euclidean demo is not a tracker.
    """
    tracks=np.asarray(predicted_xy,dtype=float).reshape(-1,2)
    detections=np.asarray(observed_xy,dtype=float).reshape(-1,2)
    if not np.isfinite(tracks).all() or not np.isfinite(detections).all() or not np.isfinite(max_distance_m) or max_distance_m<=0:
        raise ValueError("Invalid association data")
    if not len(tracks) or not len(detections):
        return [],list(range(len(tracks))),list(range(len(detections)))
    distance=np.linalg.norm(tracks[:,None,:]-detections[None,:,:],axis=-1)
    # Dummy cost exceeds all in-gate distances; impossible pairs cost more.
    # Large penalty prioritizes cardinality before minimizing distance.
    dummy=(len(tracks)+1)*max_distance_m
    cost=np.c_[np.where(distance<=max_distance_m,distance,10*dummy),
                np.full((len(tracks),len(tracks)),dummy)]
    i,j=linear_sum_assignment(cost)
    matches=[(int(a),int(b)) for a,b in zip(i,j) if b<len(detections) and distance[a,b]<=max_distance_m]
    return matches,sorted(set(range(len(tracks)))-{a for a,_ in matches}),sorted(set(range(len(detections)))-{b for _,b in matches})


def generate(seed,scenario):
    if scenario not in ("nominal","occlusion"):
        raise ValueError("Unknown scenario")
    rng=np.random.default_rng(seed)
    initial=np.array([7.,-2.,.4,.2])+rng.normal(0,[.4,.2,.04,.04])
    truth=[initial]
    observations=[]
    # First LiDAR detection initializes all estimators with same information.
    for k in range(STEPS):
        if k:
            x,y,vx,vy=truth[-1]
            ax=.06*np.sin(.3*k*DT); ay=.12*np.cos(.33*k*DT)
            truth.append(np.array([x+vx*DT+ax*DT**2/2,y+vy*DT+ay*DT**2/2,vx+ax*DT,vy+ay*DT]))
        state=truth[-1]; row=[]
        t=k*DT
        if k%2==0 and not (scenario=="occlusion" and 9<=t<18):
            z=state[:2]+rng.normal(0,LIDAR_STD,2)
            row.append(("lidar",z,False))
        if k%3==0:
            z,_,_,_=measurement_model(state,"radar")
            z=z+rng.normal(0,RADAR_STD)
            outlier=scenario=="occlusion" and rng.random()<.15
            if outlier:
                z+=np.array([3.,.2,1.4])
            z[1]=wrap(z[1])
            row.append(("radar",z,outlier))
        if k%2==1:
            u=project_camera([[state[0],state[1],0.]])[0,0]
            row.append(("camera",np.array([u+rng.normal(0,PIXEL_STD)]),False))
        observations.append(row)
    return np.array(truth),observations


def evaluate(seed,scenario):
    truth,obs=generate(seed,scenario)
    first=next(z for kind,z,_ in obs[0] if kind=="lidar")
    initial=np.r_[first,[0.,0.]]
    methods={"lidar_only":set(["lidar"]),"lidar_radar":set(["lidar","radar"]),
             "all_gated":set(["lidar","radar","camera"]),"all_ungated":set(["lidar","radar","camera"])}
    metrics={}; paths={}
    for name,sensors in methods.items():
        state=initial.copy()
        cov=np.diag([.25**2,.25**2,1.,1.])
        path=[state.copy()]; rejects=0; outliers=0; outlier_rejects=0
        for row in obs[1:]:
            state,cov=motion(state,cov)
            for kind,z,corrupted in row:
                if kind not in sensors:
                    continue
                state,cov,taken=correct(state,cov,z,kind,gated=name!="all_ungated")
                rejects+=int(not taken); outliers+=int(corrupted); outlier_rejects+=int(corrupted and not taken)
            path.append(state.copy())
        estimate=np.array(path); paths[name]=estimate
        position=np.linalg.norm(estimate[1:,:2]-truth[1:,:2],axis=1)
        velocity=np.linalg.norm(estimate[1:,2:]-truth[1:,2:],axis=1)
        metrics[name]={"position_rmse_m":float(np.sqrt(np.mean(position**2))),
                       "position_p95_m":float(np.quantile(position,.95)),
                       "velocity_rmse_m_s":float(np.sqrt(np.mean(velocity**2))),
                       "rejected_updates":rejects,"injected_outliers":outliers,"rejected_outliers":outlier_rejects}
    return {"seed":seed,"scenario":scenario,"metrics":metrics},truth,paths


def run():
    rows=[evaluate(seed,scenario)[0] for scenario in ("nominal","occlusion") for seed in (71,173,881)]
    summary={s:{method:{metric:float(np.mean([r["metrics"][method][metric] for r in rows if r["scenario"]==s]))
                        for metric in ("position_rmse_m","position_p95_m","velocity_rmse_m_s")}
                for method in rows[0]["metrics"]} for s in ("nominal","occlusion")}
    matches,missing,new=associate([[0,0],[1,0],[8,8]],[[1.1,0],[.2,0],[5,0]],.5)
    return {"synthetic":True,"dt_s":DT,"steps_per_trajectory":STEPS,"paired_trajectories":len(rows),
            "mean_over_seeds":summary,"runs":rows,"assignment":{"matches":matches,"unmatched_tracks":missing,"new_detections":new},
            "camera_demo_px":project_camera([[5,1,.5]]).tolist()}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
