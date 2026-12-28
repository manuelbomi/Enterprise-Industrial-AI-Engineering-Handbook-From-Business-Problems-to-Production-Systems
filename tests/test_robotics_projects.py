"""Safety-relevant mathematical and logical invariants on synthetic data only.

Passing tests cannot certify protective functions or a physical robot.
Optional physics and rosbag tests skip only when their dependencies are absent.
"""
from dataclasses import replace
import numpy as np
import pytest

from projects.robotics.geometry import (se2,se3,transform_points,wrap,integrate,differential_twist,
                                        bicycle_twist,arm_fk,arm_ik)
from projects.robotics.localization import predict,update,evaluate as localization_eval
from projects.robotics.perception import project_camera,measurement_model,correct,associate,evaluate as tracking_eval
from projects.robotics.mapping import Occupancy,warehouse,map_experiment,raycast,relative,compose
from projects.robotics.particle_localization import systematic_resample,likelihood,trial
from projects.robotics.planning import navigation_grid,search,audit_route,run as planning_run
from projects.robotics.control import predictive_plan,MAX_CHANGE,MAX_INPUT,HORIZON,PID
from projects.robotics.fleet import audit,prioritized,allocation,run as fleet_run
from projects.robotics.safety_supervisor import Supervisor,valid_snapshot
from projects.robotics.warehouse_mission import run as mission_run


def test_frame_composition_inverse():
    world_from_base=se2([2,1,np.pi/2]);base_from_sensor=se2([.2,0,0])
    transform=world_from_base@base_from_sensor
    point=transform_points(transform,[[1.,0.]])
    np.testing.assert_allclose(point,[[2.,2.2]],atol=1e-12)
    np.testing.assert_allclose(transform_points(np.linalg.inv(transform),point),[[1.,0.]],atol=1e-12)
    q=[0,0,np.sin(np.pi/4),np.cos(np.pi/4)]
    np.testing.assert_allclose(transform_points(se3([1,2,3],q),[[1,0,0]]),[[1,3,3]],atol=1e-12)
    with pytest.raises(ValueError): se3([0,0,0],[0,0,0,2])
    with pytest.raises(ValueError): transform_points(np.diag([2.,1.,1.]),[[1.,1.]])


def test_kinematic_models():
    np.testing.assert_allclose(differential_twist(3,3,.1,.4),[.3,0])
    np.testing.assert_allclose(integrate([0,0,0],2,0.,.5),[1,0,0],atol=1e-12)
    np.testing.assert_allclose(integrate([0,0,0],1,1,np.pi/2),[1,1,np.pi/2],atol=1e-12)
    assert bicycle_twist(1.,0.,1.)[1]==0
    with pytest.raises(ValueError): differential_twist(1,2,0,1)
    with pytest.raises(ValueError): integrate([0,0,0],1,1,0)


def test_planar_arm_jacobian_ik_and_singularity():
    lengths=[.4,.4]; q=np.array([.4,-.7]);position,J=arm_fk(q,lengths)
    h=1e-6
    for j in range(2):
        offset=np.eye(2)[j]*h
        numeric=(arm_fk(q+offset,lengths)[0]-arm_fk(q-offset,lengths)[0])/(2*h)
        np.testing.assert_allclose(J[:,j],numeric,atol=1e-8)
    solutions=arm_ik(position,lengths)
    assert len(solutions)==2
    for solution in solutions: np.testing.assert_allclose(arm_fk(solution,lengths)[0],position,atol=1e-10)
    assert abs(np.linalg.det(arm_fk([0,0],lengths)[1]))<1e-12
    assert not arm_ik([1.,0],lengths)


def test_ekf_wrapped_angle_covariance_outlier():
    x=np.array([0.,0.,np.pi-.01,.03]);P=np.eye(4)*.01
    xp,Pp=predict(x,P,.2,.03)
    out,cov,nis,accepted=update(xp,Pp,[xp[0],xp[1],-np.pi+.01])
    assert accepted and nis<1
    assert abs(wrap(out[2]-xp[2]))<.1
    assert np.linalg.eigvalsh(cov).min()>=0 and np.allclose(cov,cov.T)
    rejected,_,_,accepted=update(xp,Pp,[30.,30.,0.])
    assert not accepted
    np.testing.assert_array_equal(rejected,xp)


def test_paired_ekf_corrupted_beacons():
    row,_,_=localization_eval(2027,"degraded")
    assert row["gate"]["injected_outliers"]>0
    assert row["gate"]["rejected_outliers"]==row["gate"]["injected_outliers"]
    assert row["metrics"]["ekf_gated"]["position_rmse_m"]<row["metrics"]["ekf_ungated"]["position_rmse_m"]


@pytest.mark.parametrize("sensor",["lidar","radar","camera"])
def test_perception_measurement_jacobian(sensor):
    state=np.array([8.,2.,.3,-.1]);expected,H,_,_=measurement_model(state,sensor)
    for j in range(4):
        offset=np.eye(4)[j]*1e-6
        derivative=(measurement_model(state+offset,sensor)[0]-measurement_model(state-offset,sensor)[0])/2e-6
        np.testing.assert_allclose(derivative,H[:,j],atol=1e-6)
    with pytest.raises(ValueError): project_camera([[-1,0,0]])


def test_camera_projection_and_association():
    np.testing.assert_allclose(project_camera([[5,1,.5]]),[[256,208]])
    matches,missing,new=associate([[0,0],[1,0],[8,8]],[[1.1,0],[.2,0],[5,0]],.5)
    assert set(matches)=={(0,1),(1,0)} and missing==[2] and new==[2]


def test_tracking_occlusion_fusion():
    row,_,_=tracking_eval(173,"occlusion")
    assert row["metrics"]["all_gated"]["position_rmse_m"]<row["metrics"]["lidar_only"]["position_rmse_m"]


def test_occupancy_unknown_and_no_return():
    m=Occupancy((4,4))
    assert (m.navigation_map()==-1).all()
    m.update([([(1,1),(1,2),(1,3)],False)]*3)
    assert m.navigation_map()[1,3]==0  # max-range end is not an obstacle
    assert m.navigation_map()[0,0]==-1
    m.update([([(2,1),(2,2)],True)]*3)
    assert m.navigation_map()[2,2]==1


def test_mapping_accuracy_and_geometric_relative_pose():
    truth,mapper,metrics=map_experiment()
    assert metrics["observed_cell_fraction"]<1
    assert metrics["false_free_occupied_cells"]==0
    a=np.array([1.,2.,.7]);b=np.array([5.,3.,-.4])
    np.testing.assert_allclose(compose(a,relative(a,b)),b,atol=1e-12)


def test_particle_resampling_and_invalid_support():
    rng=np.random.default_rng(42)
    np.testing.assert_array_equal(systematic_resample([0.,1.,0.],rng),[1,1,1])
    with pytest.raises(ValueError): systematic_resample([.2,.2],rng)
    grid=warehouse()
    assert likelihood(grid,np.zeros_like(grid,dtype=float),np.array([[-10.,-10.,0.]]),np.ones((4,2)),np.ones(1)) is None


def test_particle_localization_fixture():
    result=trial(71)
    assert result["failed_updates"]==0 and result["scored_steps"]==22
    assert result["particle_rmse_m"]<result["dead_reckoning_rmse_m"]


def test_unknown_wall_and_narrow_footprint():
    grid=np.zeros((9,9),dtype=int);grid[:,4]=-1
    valid,clearance=navigation_grid(grid,radius_m=.1,resolution=1.)
    assert search(valid,clearance,(3,2),(3,6),resolution=1.) is None
    assert not audit_route(grid,[(3,3),(3,4)],radius_m=.1,resolution=1.)[0]
    narrow=np.ones((9,9),int);narrow[:,4]=0
    assert not navigation_grid(narrow,radius_m=.2,resolution=.25)[0].any()


def test_astar_matches_dijkstra_and_replan():
    result=planning_run()
    assert result["initial_audit"] and result["replan_audit"]
    assert result["astar"]["objective"]==pytest.approx(result["dijkstra"]["objective"])
    assert not result["old_route_valid_after_change"] and result["full_closure_no_route"]


def test_route_audit_rejects_diagonal_jump():
    grid=np.zeros((9,9),int)
    assert not audit_route(grid,[(3,3),(4,4)],.1,1.)[0]
    assert not audit_route(grid,[(3,3),(3,5)],.1,1.)[0]
    assert audit_route(grid,[(3,3),(3,4)],.1,1.)[0]


def test_mpc_and_pid_respect_model_input_constraints():
    target=np.full(HORIZON,.9);plan=predictive_plan(.2,.1,target)
    assert plan is not None
    assert np.max(abs(np.diff(np.r_[.1,plan])))<=MAX_CHANGE+1e-6
    assert np.all((plan>=-1e-6)&(plan<=MAX_INPUT+1e-6))
    pid=PID(.9,1.1,.04);previous=0.
    for _ in range(20):
        output=pid.calculate(2.,0.,previous)
        assert abs(output-previous)<=MAX_CHANGE+1e-10 and 0<=output<=MAX_INPUT
        previous=output
    with pytest.raises(ValueError): predictive_plan(.2,-1.,target)


def test_fleet_collision_swap_and_persistent_goals():
    grid=np.ones((3,4),bool)
    assert not audit(grid,[[(1,1),(1,2)],[(1,2),(1,1)]])["valid"]
    assert audit(grid,[[(1,1),(1,2)],[(1,3),(0,3),(0,2)]])["valid"]
    assert not audit(grid,[[(1,1)],[(1,3),(1,2),(1,1)]])["valid"]
    assert prioritized(np.ones((1,5),bool),[(0,0),(0,4)],[(0,4),(0,0)],12) is None
    result=fleet_run();assert result["prioritized_reservations"]["valid"] and not result["independent_shortest_paths"]["valid"]


@pytest.mark.parametrize("fault",[
    {"scanner_s":0.},{"pose_s":50.},{"route_s":0.},{"sample_s":0.},
    {"estop_clear":False},{"protective_clear":False},{"communication_ok":False},
    {"position_variance_m2":float("nan")},{"position_variance_m2":.50},
    {"map_revision":2},{"route_valid":False},{"frame_valid":False},{"pose_valid":False},
    {"protective_clear":1},
])
def test_faults_latch_and_manual_reset(fault):
    supervisor=Supervisor()
    assert not supervisor.evaluate(valid_snapshot(1.,1),1.).permit_simulated_step
    assert supervisor.evaluate(valid_snapshot(1.1,2),1.1,trusted_reset=True).state=="reset_acknowledged"
    assert supervisor.evaluate(valid_snapshot(1.2,3),1.2).permit_simulated_step
    assert not supervisor.evaluate(replace(valid_snapshot(4.,4),**fault),4.).permit_simulated_step
    assert not supervisor.evaluate(valid_snapshot(4.1,5),4.1).permit_simulated_step
    assert not supervisor.evaluate(replace(valid_snapshot(4.2,6),stationary=False),4.2,trusted_reset=True).permit_simulated_step
    assert not supervisor.evaluate(valid_snapshot(4.3,7),4.3,trusted_reset=True).permit_simulated_step
    assert supervisor.evaluate(valid_snapshot(4.4,8),4.4).permit_simulated_step


def test_nonmonotonic_clock_and_replay():
    s=Supervisor();s.evaluate(valid_snapshot(1.,1),1.,trusted_reset=True)
    assert not s.evaluate(valid_snapshot(1.1,1),1.1).permit_simulated_step
    assert not s.evaluate(valid_snapshot(.9,2),.9,trusted_reset=True).permit_simulated_step


def test_warehouse_mission_failure_and_recovery():
    result=mission_run()
    assert result["recoverable_mission"]["reached_goal"]
    assert not result["closed_aisle_mission"]["reached_goal"]
    for mission in (result["recoverable_mission"],result["closed_aisle_mission"]):
        assert all(not row["advanced"] or row["permit"] for row in mission["trace"])


def test_mujoco_passive_physics():
    pytest.importorskip("mujoco")
    from projects.robotics.physics_sim import trial
    result,_,_,_=trial(.002,"RK4")
    assert result["actuators"]==0 and result["relative_period_error"]<.01
    assert result["max_relative_energy_error"]<1e-5


def test_rosbag_cdr_contracts():
    pytest.importorskip("rosbags")
    from projects.robotics.rosbag_audit import run
    result=run()
    assert result["total_records"]==29 and sum(result["accepted"].values())==24
    assert result["rejected_records"]==5
