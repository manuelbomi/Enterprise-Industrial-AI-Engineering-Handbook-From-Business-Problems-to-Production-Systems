"""Known-map Monte Carlo localization concept, not full Nav2 AMCL.

Particle positions propagate with noisy odometry; a likelihood field scores
simulated laser hit endpoints. True pose generates measurements and scores
errors only. Repeated aisles, bad initialization and dynamic obstacles may
cause false localization. No control outputs.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.ndimage import distance_transform_edt
from projects.robotics.geometry import wrap, integrate, se2
from projects.robotics.mapping import warehouse, scan, cell_center, RESOLUTION


def systematic_resample(weights,rng):
    """Sample from normalized weights with one random offset."""
    weights=np.asarray(weights,dtype=float)
    if weights.ndim!=1 or len(weights)==0 or not np.isfinite(weights).all() or (weights<0).any() or not np.isclose(weights.sum(),1):
        raise ValueError("Expected normalized finite weights")
    positions=(rng.random()+np.arange(len(weights)))/len(weights)
    cumulative=np.cumsum(weights);cumulative[-1]=1.
    return np.searchsorted(cumulative,positions,side="right")


def estimate(particles,weights):
    return np.r_[weights@particles[:,:2],np.arctan2(weights@np.sin(particles[:,2]),weights@np.cos(particles[:,2]))]


def propagate(particles,velocity,rate,dt,rng):
    output=particles.copy()
    v=velocity+rng.normal(0,.065,len(particles))
    w=rate+rng.normal(0,.025,len(particles))
    delta=w*dt
    distance=v*dt*np.sinc(delta/(2*np.pi))
    mid=particles[:,2]+delta/2
    output[:,0]+=distance*np.cos(mid)
    output[:,1]+=distance*np.sin(mid)
    output[:,2]=wrap(output[:,2]+delta)
    return output


def likelihood(grid,field,particles,points,prior_weights):
    """Likelihood-field approximated independent endpoint returns (correlated in reality)."""
    if len(points)<4:
        return None
    c=np.cos(particles[:,2,None]);s=np.sin(particles[:,2,None])
    x=particles[:,0,None]+c*points[None,:,0]-s*points[None,:,1]
    y=particles[:,1,None]+s*points[None,:,0]+c*points[None,:,1]
    col=np.floor(x/RESOLUTION).astype(int);row=np.floor(y/RESOLUTION).astype(int)
    inside=(row>=0)&(row<grid.shape[0])&(col>=0)&(col<grid.shape[1])
    distances=np.full(row.shape,2.)
    distances[inside]=field[row[inside],col[inside]]
    # Mixture floor avoids extreme single-beam effect. Tempering acknowledges
    # correlation of adjacent beams; values are fixed toy assumptions.
    loglik=np.log(.90*np.exp(-.5*(distances/.20)**2)+.10).sum(1)*.45
    pc=np.floor(particles[:,0]/RESOLUTION).astype(int);pr=np.floor(particles[:,1]/RESOLUTION).astype(int)
    valid=(pr>=0)&(pr<grid.shape[0])&(pc>=0)&(pc<grid.shape[1])
    valid[valid]=~grid[pr[valid],pc[valid]]
    valid &= prior_weights>0
    if not valid.any(): return None
    loglik[valid]+=np.log(prior_weights[valid])
    loglik[~valid]=-np.inf
    weights=np.exp(loglik-loglik.max())
    return weights/weights.sum()


def trial(seed,particles_count=300):
    rng=np.random.default_rng(seed)
    grid=warehouse()
    field=distance_transform_edt(~grid)*RESOLUTION
    truth=np.r_[cell_center((3,8)),0.]
    prior=truth+[.48,.17,.16]
    dead=prior.copy()
    particles=prior+rng.normal(0,[.35,.25,.14],size=(particles_count,3))
    weights=np.full(particles_count,1/particles_count)
    angles=np.linspace(-np.pi,np.pi,30,endpoint=False)
    dt=.5
    true_path=[];dead_path=[];pf_path=[];ess=[];resamples=0;failed=0
    for k in range(22):
        # Forward motion along a straight aisle; no global relocalization.
        truth=integrate(truth,.55,0.,dt)
        v=.58+rng.normal(0,.03);w=.025+rng.normal(0,.012)
        dead=integrate(dead,v,w,dt)
        particles=propagate(particles,v,w,dt,rng)
        rays=scan(grid,truth,angles)
        world=np.array([cell_center(cells[-1]) for cells,hit in rays if hit])
        points=(world-truth[:2])@se2(truth)[:2,:2]+rng.normal(0,.025,(len(world),2))
        posterior=likelihood(grid,field,particles,points,weights)
        if posterior is None:
            failed+=1
            break  # no claimed estimate when there is no valid support
        weights=posterior
        effective=float(1/np.sum(weights**2));ess.append(effective)
        true_path.append(truth.copy());dead_path.append(dead.copy());pf_path.append(estimate(particles,weights))
        if effective<particles_count/2:
            particles=particles[systematic_resample(weights,rng)].copy()
            weights.fill(1/particles_count);resamples+=1
    if not true_path: raise RuntimeError("No valid localization observations")
    true_path=np.array(true_path); dead_path=np.array(dead_path); pf_path=np.array(pf_path)
    def metric(path):
        return float(np.sqrt(np.mean(np.sum((path[:,:2]-true_path[:,:2])**2,axis=1))))
    return {"seed":seed,"particles":particles_count,"scored_steps":len(true_path),"failed_updates":failed,
            "dead_reckoning_rmse_m":metric(dead_path),"particle_rmse_m":metric(pf_path),
            "mean_effective_particles":float(np.mean(ess)),"resampling_events":resamples}


def run():
    return {"synthetic":True,"known_map":True,"dt_s":.5,"beams_per_scan":30,
            "runs":[trial(seed) for seed in (71,572,981)]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
