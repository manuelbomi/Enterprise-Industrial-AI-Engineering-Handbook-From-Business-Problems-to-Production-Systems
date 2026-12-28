"""2D occupancy evidence, scan matching and small pose-graph SLAM backend.

Map is a synthetic discretized floor. Known poses for mapping and known
loop correspondences for graph optimization are deliberate teaching assumptions,
not an end-to-end SLAM stack. No safety or real-world control claims.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from projects.robotics.geometry import se2, wrap

RESOLUTION = .25  # metres per cell; synthetic


def warehouse():
    """True occupancy: row y, column x; racks and enclosing boundaries."""
    grid = np.zeros((40,56),dtype=bool)
    grid[[0,-1],:]=True; grid[:,[0,-1]]=True
    for column in (12,25,38):
        grid[6:17,column:column+3]=True
        grid[22:34,column:column+3]=True
    grid[18:22,48:52]=True
    return grid


def cell_center(cell,resolution=RESOLUTION):
    row,col=cell
    return np.array([(col+.5)*resolution,(row+.5)*resolution])


def to_cell(xy,resolution=RESOLUTION):
    x,y = xy
    return int(np.floor(y/resolution)),int(np.floor(x/resolution))


def raycast(grid,xy,angle,max_range_m,resolution=RESOLUTION):
    """Step at quarter-cell intervals in simulation; list each crossed cell once."""
    if (grid.ndim!=2 or not np.isfinite([*xy,angle,max_range_m,resolution]).all()
            or max_range_m<=0 or resolution<=0):
        raise ValueError("Invalid ray")
    seen=[]; hit=False
    direction=np.array([np.cos(angle),np.sin(angle)])
    # Ceiling + clipping reaches the declared maximum exactly.
    distances=np.minimum(np.arange(int(np.ceil(max_range_m/(resolution/4)))+1)*resolution/4,max_range_m)
    for distance in distances:
        cell=to_cell(np.asarray(xy)+distance*direction,resolution)
        if not(0<=cell[0]<grid.shape[0] and 0<=cell[1]<grid.shape[1]):
            break
        if seen and cell==seen[-1]:
            continue
        seen.append(cell)
        if grid[cell]:
            hit=True
            break
    return seen,hit


def scan(grid,pose,angles,max_range_m=5.):
    """Synthetic range returns represented as traversed cells/hit flags."""
    return [raycast(grid,pose[:2],pose[2]+a,max_range_m) for a in angles]


class Occupancy:
    def __init__(self, shape):
        self.log_odds=np.zeros(shape,dtype=float)
        # A separate observed mask distinguishes unknown from ambiguous P=.5.
        self.observed=np.zeros(shape,dtype=bool)

    def update(self,rays):
        for cells,hit in rays:
            if hit and not cells:
                raise ValueError("Empty ray cannot have hit")
            for index,cell in enumerate(cells):
                if not(0<=cell[0]<self.log_odds.shape[0] and 0<=cell[1]<self.log_odds.shape[1]):
                    raise ValueError("Ray outside map")
                # A return endpoint is occupied; traversed cells free.
                # Range-limit/no-hit end is NOT marked occupied.
                delta=.85 if hit and index==len(cells)-1 else -.45
                self.log_odds[cell]=np.clip(self.log_odds[cell]+delta,-5.,5.)
                self.observed[cell]=True

    def probability(self):
        return 1/(1+np.exp(-self.log_odds))

    def navigation_map(self):
        """Three values: free 0, occupied 1, unknown -1. Uncertain is unknown."""
        p=self.probability()
        out=np.full(p.shape,-1,dtype=np.int8)
        out[self.observed & (p<.35)]=0
        out[self.observed & (p>.65)]=1
        return out


def map_experiment():
    truth=warehouse(); mapper=Occupancy(truth.shape)
    # A small sweep along accessible aisles, using independently known poses.
    positions=[(r,c) for r in (3,19,36) for c in range(4,53,8)]
    angles=np.linspace(-np.pi,np.pi,60,endpoint=False)
    for r,c in positions:
        assert not truth[r,c]
        pose=np.r_[cell_center((r,c)),0.]
        mapper.update(scan(truth,pose,angles))
    status=mapper.navigation_map(); observed=mapper.observed
    predicted=status==1
    tp=np.sum(predicted & truth); fp=np.sum(predicted & ~truth)
    # Count observed occupied cells not confidently classified as positive.
    fn=np.sum(truth & observed & ~predicted)
    return truth,mapper,{"scan_poses":len(positions),"rays_per_pose":len(angles),
        "observed_cell_fraction":float(observed.mean()),"confident_cell_fraction":float(np.mean(status!=-1)),
        "occupied_precision":float(tp/max(1,tp+fp)),"occupied_recall_observed":float(tp/max(1,tp+fn)),
        "false_free_occupied_cells":int(np.sum((status==0)&truth)),
        "unobserved_cells":int(np.sum(~observed))}


def scan_match(grid,prior,relative_endpoints,*,resolution=RESOLUTION):
    """Local grid search on occupied-distance field, given calibrated body returns.

    Input points are physical endpoint coordinates in body frame; no-return
    rays omitted. Prior window bounds ambiguity; score penalizes mismatch.
    A map estimate is not automatically correct in repeated aisles.
    """
    points=np.asarray(relative_endpoints,dtype=float)
    prior=np.asarray(prior,dtype=float)
    if points.ndim!=2 or points.shape[1]!=2 or len(points)<4 or not np.isfinite(points).all() or prior.shape!=(3,) or not np.isfinite(prior).all():
        raise ValueError("Need finite prior and at least four endpoint returns")
    if not grid.any():
        raise ValueError("Map has no occupied landmarks")
    distances=distance_transform_edt(~grid)*resolution
    candidates=[]
    for dx in np.arange(-.75,.751,.125):
        for dy in np.arange(-.75,.751,.125):
            for da in np.linspace(-.3,.3,13):
                pose=prior+[dx,dy,da]
                r,c=to_cell(pose[:2],resolution)
                if not(0<=r<grid.shape[0] and 0<=c<grid.shape[1]) or grid[r,c]:
                    continue
                c0,s0=np.cos(pose[2]),np.sin(pose[2])
                world=points@np.array([[c0,s0],[-s0,c0]])+pose[:2]
                index=np.floor(world[:,::-1]/resolution).astype(int)
                valid=np.all((index>=0)&(index<np.array(grid.shape)),axis=1)
                if not valid.all():
                    continue
                # Prior penalty breaks ties; does not establish uniqueness.
                score=float(np.mean(distances[tuple(index.T)]**2)+.01*(dx*dx+dy*dy+da*da))
                candidates.append((score,pose))
    if not candidates:
        return None,None
    score,pose=min(candidates,key=lambda item:item[0])
    return pose,score


def relative(a,b):
    delta=np.linalg.inv(se2(a))@se2(b)
    return np.array([delta[0,2],delta[1,2],np.arctan2(delta[1,0],delta[0,0])])


def compose(a,b):
    x=se2(a)@se2(b)
    return np.array([x[0,2],x[1,2],np.arctan2(x[1,0],x[0,0])])


def solve_graph(initial,edges,*,robust):
    """Optimize SE(2) poses anchored at node 0; whitened edge residuals.

    For an actual graph, use mature sparse libraries, calibrated covariance,
    geometric loop verification and gauge constraints. Robust loss is defense
    in depth, not an assurance that false loops will be rejected.
    """
    initial=np.asarray(initial,dtype=float)
    if initial.ndim!=2 or initial.shape[1]!=3 or not np.isfinite(initial).all():
        raise ValueError("Invalid graph poses")
    n=len(initial)
    pattern=lil_matrix((3*len(edges),3*(n-1)),dtype=int)
    for k,(i,j,measurement,std) in enumerate(edges):
        if not(0<=i<n and 0<=j<n and i!=j) or np.any(np.asarray(std)<=0):
            raise ValueError("Invalid relative pose edge")
        for node in (i,j):
            if node: pattern[3*k:3*k+3,3*(node-1):3*node]=1

    def residual(flat):
        poses=np.vstack([initial[0],flat.reshape(n-1,3)])
        errors=[]
        for i,j,z,std in edges:
            error=relative(poses[i],poses[j])-z
            error[2]=wrap(error[2])
            errors.extend(error/std)
        return np.asarray(errors)

    result=least_squares(residual,initial[1:].ravel(),jac_sparsity=pattern.tocsr(),
                         loss="soft_l1" if robust else "linear",f_scale=2.,max_nfev=250,
                         ftol=1e-6,gtol=1e-6,xtol=1e-6)
    poses=np.vstack([initial[0],result.x.reshape(n-1,3)])
    poses[:,2]=wrap(poses[:,2])
    # Explicitly report solver status; don't call max-eval result converged.
    return poses,{"success":bool(result.success),"status":int(result.status),"evaluations":int(result.nfev),
                   "objective":float(result.cost)}


def graph_experiment(seed=602):
    rng=np.random.default_rng(seed)
    angles=np.linspace(0,2*np.pi,41)
    # Closed circular reference trajectory; yaw follows tangent.
    truth=np.column_stack((3*np.sin(angles),3*(1-np.cos(angles)),wrap(angles)))
    std=np.array([.05,.035,.025])
    odom=[truth[0].copy()]; edges=[]
    for i in range(len(truth)-1):
        z=relative(truth[i],truth[i+1])+rng.normal(0,std)+[.013,0,.012]
        z[2]=wrap(z[2]); edges.append((i,i+1,z,std))
        odom.append(compose(odom[-1],z))
    odom=np.array(odom)
    # Loop measurement uses simulated independent relative observation with
    # known correspondence, never truth in optimizer except fixed origin.
    loop_std=np.array([.07,.07,.04])
    loops=[(0,len(truth)-1,relative(truth[0],truth[-1])+rng.normal(0,loop_std),loop_std)]
    good,good_info=solve_graph(odom,edges+loops,robust=False)
    wrong=(0,20,np.array([0.,0.,0.]),loop_std) # false appearance match
    bad,bad_info=solve_graph(odom,edges+loops+[wrong],robust=False)
    robust,robust_info=solve_graph(odom,edges+loops+[wrong],robust=True)
    paths={"odometry":odom,"loop_corrected":good,"false_loop_linear":bad,"false_loop_robust":robust}
    metrics={name:{"ate_rmse_m":float(np.sqrt(np.mean(np.sum((p[:,:2]-truth[:,:2])**2,axis=1)))),
                   "endpoint_error_m":float(np.linalg.norm(p[-1,:2]-truth[-1,:2]))}
             for name,p in paths.items()}
    return truth,paths,{"seed":seed,"poses":len(truth),"odometry_edges":len(edges),"metrics":metrics,
                         "solver":{"good":good_info,"bad":bad_info,"robust":robust_info}}


def run():
    grid,mapper,metrics=map_experiment()
    truth_pose=np.r_[cell_center((19,18)),.25]
    scans=scan(grid,truth_pose,np.linspace(-np.pi,np.pi,36,endpoint=False))
    # Reconstruct ideal local hit coordinates from simulated beam endpoints.
    rot=se2(truth_pose)[:2,:2]
    world=np.array([cell_center(cells[-1]) for cells,hit in scans if hit])
    endpoints=(world-truth_pose[:2])@rot
    prior=truth_pose+[.45,-.32,.15]
    estimate,score=scan_match(grid,prior,endpoints)
    if estimate is None: raise RuntimeError("No candidate in synthetic scan match")
    _,_,graph=graph_experiment()
    return {"synthetic":True,"resolution_m":RESOLUTION,"occupancy":metrics,"scan_matching":
            {"hit_endpoints":len(endpoints),"prior_position_error_m":float(np.linalg.norm(prior[:2]-truth_pose[:2])),
             "matched_position_error_m":float(np.linalg.norm(estimate[:2]-truth_pose[:2])),
             "matched_heading_error_deg":float(np.degrees(abs(wrap(estimate[2]-truth_pose[2])))),
             "score":score},"pose_graph":graph}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
