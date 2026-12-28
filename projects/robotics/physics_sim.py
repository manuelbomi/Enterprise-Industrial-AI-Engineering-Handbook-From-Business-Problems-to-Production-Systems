"""Actual headless MuJoCo passive mechanism, optional isolated dependency.

A single fictional passive pendulum compares integrated gravity dynamics
against the small-angle analytical period. No motors, controllers, drivers,
network or rendered simulator required.
"""
from __future__ import annotations

import json
import numpy as np
import mujoco


def trial(dt,integrator):
    if dt not in (.01,.002) or integrator not in ("Euler","RK4"):
        raise ValueError("Use the declared offline experiment combinations")
    # Point-like mass with small nonzero rotational inertia. Physical units SI.
    xml=f"""<mujoco model="passive_training_pendulum">
      <option timestep="{dt}" integrator="{integrator}" gravity="0 0 -9.81"><flag energy="enable"/></option>
      <worldbody><body name="pendulum">
        <joint name="hinge" type="hinge" axis="0 1 0" damping="0" frictionloss="0"/>
        <inertial pos="0 0 -0.5" mass="1" diaginertia="0.0001 0.0001 0.0001"/>
        <geom type="capsule" fromto="0 0 0 0 0 -0.5" size="0.025" contype="0" conaffinity="0"/>
      </body></worldbody>
    </mujoco>"""
    model=mujoco.MjModel.from_xml_string(xml)
    data=mujoco.MjData(model)
    assert model.nu==0
    data.qpos[0]=.12; data.qvel[0]=0.
    mujoco.mj_forward(model,data)
    inertia=.0001+1.*.5**2
    def energy():
        # Potential relative to hanging equilibrium + rotational kinetic.
        return 9.81*.5*(1-np.cos(data.qpos[0]))+.5*inertia*data.qvel[0]**2
    initial=energy()
    times=[0.];angles=[float(data.qpos[0])];energies=[initial]
    for _ in range(round(8/dt)):
        mujoco.mj_step(model,data)
        times.append(float(data.time));angles.append(float(data.qpos[0]));energies.append(float(energy()))
    times=np.array(times);angles=np.array(angles);energies=np.array(energies)
    # Interpolate downward zero crossings; consecutive crossings = period.
    crossings=[]
    for i in np.flatnonzero((angles[:-1]>0)&(angles[1:]<=0)):
        crossings.append(times[i]+dt*angles[i]/(angles[i]-angles[i+1]))
    period=float(np.mean(np.diff(crossings)))
    expected=2*np.pi*np.sqrt(inertia/(9.81*.5))
    return {"engine":mujoco.__version__,"integrator":integrator,"dt_s":dt,"steps":len(times)-1,
            "measured_period_s":period,"small_angle_period_s":float(expected),
            "relative_period_error":float(abs(period-expected)/expected),
            "max_relative_energy_error":float(np.max(abs(energies-initial))/initial),
            "actuators":int(model.nu)},times,angles,energies


def run():
    return {"synthetic":True,"engine":mujoco.__version__,"trials":[trial(dt,integrator)[0] for dt in (.01,.002) for integrator in ("Euler","RK4")]}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
