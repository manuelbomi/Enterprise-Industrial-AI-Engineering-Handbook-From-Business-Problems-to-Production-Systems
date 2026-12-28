# Volume 09 — Robotics, autonomous systems and industrial automation

**Business question:** Can we move components from receiving to a production line more reliably, reduce manual travel and avoid obstructing operators? Before buying a robot or training a model, observe the workflow: trips per shift, distance, load, wait time, inventory accuracy, charging time, interventions and the consequences of a failed delivery. A robot that is fast but repeatedly blocked, incorrectly localized or unsafe is not delivering business value.

This volume is an **offline engineering learning and decision reference**. It does not provide a commissioned robot, field-ready controls, safety certification or authority to operate equipment. Numerical thresholds, sensor noise, dimensions and gains are invented teaching assumptions. Never copy them into production. An appropriate qualified safety/controls engineer, equipment supplier and site owner must assess, design and validate real protective functions and operating conditions. See the [industrial safety and operations playbook](industrial-safety-and-operations.md) before using robotics in a safety-sensitive environment.

![Layered reference architecture](architecture.svg)

## 1. Choose the right solution before choosing a model

| Industrial problem | First approach | Consider when justified | Key decision and evidence |
|---|---|---|---|
| Repetitive transfer along fixed routes | Conveyor, tugger or guided vehicle | AMR + localization and fleet scheduling for changing routes | Completed moves/hour, bottleneck, traffic and safety assessment |
| Parts transport between work cells | Scan/dispatch rules and known path | A*, Nav2, AMCL/SLAM, reservations; vendor fleet platform | On-time material delivery, recoverability |
| Equipment navigation in variable terrain | Qualified operator and approved work envelope | Industrial autonomy, LiDAR/radar/camera, GNSS/INS where appropriate | Operating design domain, intervention rate, verified boundaries |
| Pick and place fixed components | Fixture, taught industrial arm and machine-vision measurement | MoveIt 2, 3D vision, learned pose estimator only if variation warrants | Placement error, cycle time, changeover, collision risk |
| People/vehicle awareness | Engineered separation, certified protective equipment | Classical or AI detection as supplementary awareness | Critical missed detections, latency, environmental validation |
| Docking and precise alignment | Fiducials, calibrated camera/geometry, mechanical guides | Pose estimation, visual tracking or sensor fusion | Alignment error, repeatability, independent verification |
| Obstacle detection and route changes | LiDAR occupancy and deterministic planner | Semantic image/radar fusion for varied obstacles | Route validity, localization confidence, independent protective controls |
| Dynamic maintenance | Condition monitoring FFT/ML | Robot inspection assistance or autonomous inspection in approved environment | Asset coverage, time saved, validated access |
| Operator assistance | Verified manuals and explicit UI | Cited RAG for reviewed explanations | Correct information, not control commands |

When should I **not** use AI? A known fixture pose may need a calibrated transform, not a neural network. A path search can use A* rather than an LLM. Wheel/IMU fusion often benefits from Kalman filtering instead of training a black box. Shop-floor route assignment is constrained optimization; a language model cannot certify a feasible physical path. Deep models may add robust visual recognition but cannot replace independent protective functions. Prefer a mature vendor system when the site-specific integration, support, reliability and validated safety features outweigh custom development. Compare alternatives with matched tasks and conditions.

## 2. Run the educational examples

From the repository root, core examples use NumPy/SciPy and the handbook's standard environment. MuJoCo and ROS bag data are optional isolated packages; no GPU, robot, ROS installation, cloud account or paid service required.

```bash
python -m venv .venv-robotics
source .venv-robotics/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-robotics-sim.txt  # optional physics + CDR bag
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
python -m projects.robotics.geometry
python -m projects.robotics.localization
python -m projects.robotics.perception
python -m projects.robotics.mapping
python -m projects.robotics.particle_localization
python -m projects.robotics.planning
python -m projects.robotics.control
python -m projects.robotics.fleet
python -m projects.robotics.safety_supervisor
python -m projects.robotics.warehouse_mission
python -m projects.robotics.physics_sim    # optional actual headless MuJoCo
python -m projects.robotics.rosbag_audit   # optional actual offline rosbag2/CDR
python -m pytest -q tests/test_robotics_projects.py
```

Use WSL or a supported Python environment; on Windows set equivalent environment variables in PowerShell. Keep ROS 2, Gazebo, NVIDIA Isaac Sim and GPU inference in separate compatible environments (see [ROS 2 and deployment](ros2-and-deployment.md)). The code never publishes velocity/torque, connects to hardware, dispatches real jobs or provisions resources. See [validation report](../../reports/volume-09-validation.md) for actual package versions, measured results and limitations. All data are generated from scratch.

| Project | Skills and output |
|---|---|
| [geometry.py](geometry.py) | SE(2)/SE(3), quaternion, differential and bicycle kinematics; planar arm forward/inverse kinematics |
| [localization.py](localization.py) | Wheel encoders, gyro bias, EKF, pose-source updates, outlier gating and uncertainty |
| [perception.py](perception.py) | Pinhole camera, Cartesian LiDAR, radar range/bearing/radial velocity; EKF tracking, assignment |
| [mapping.py](mapping.py) | Occupancy log odds, unknown/free/occupied, ray casting, local scan matching, pose-graph optimization |
| [particle_localization.py](particle_localization.py) | Known-map likelihood-field localization, weighted pose, effective sample size, resampling |
| [planning.py](planning.py) | Conservative circular footprint, A*/Dijkstra, independent segment audit, dynamic replan and no-route |
| [control.py](control.py) | Synthetic first-order plant, P/PID anti-windup, constrained MPC, empty-plane waypoint/pure pursuit |
| [fleet.py](fleet.py) | Hungarian task assignment, time-space search, vertex/edge conflicts and persistent goal occupancy |
| [safety_supervisor.py](safety_supervisor.py) | Fail-closed **abstract** progression, invalid/stale/uncertain data, latched faults and explicit reset |
| [warehouse_mission.py](warehouse_mission.py) | Integrated map → planned path → independently audited simulated step → failure/recovery trace |
| [physics_sim.py](physics_sim.py) | Actual MuJoCo headless passive pendulum, timestep/integration/energy validation |
| [rosbag_audit.py](rosbag_audit.py) | Actual ROS 2 Jazzy message definitions, CDR serialization and temporary SQLite bag roundtrip; data-contract rejection |
| [tests/test_robotics_projects.py](../../tests/test_robotics_projects.py) | Analytic Jacobian checks, fault injection, isolated/optional simulator and bag tests |

## 3. Think in layers: the robot is a system

1. **Mission and orchestration:** ERP/WMS produces a task with a material identifier, source/destination, priorities and permissions. Fleet system chooses an eligible robot and reserves shared infrastructure.
2. **Perception:** camera, LiDAR, radar, IMU, encoders and proximity sensors provide timestamped, calibrated observations. Check sensor health, geometry, frame and missingness.
3. **State estimation:** establish where the robot or target is and its uncertainty. Odometry gives local continuous motion; a map/localizer supplies global correction. A localization failure is not a reason to blindly trust old coordinates.
4. **Mapping and planning:** a map may be static, dynamic or unknown. Choose collision-free candidates with the actual footprint and appropriate kinematic/dynamic constraints. A global route is not a timed feasible trajectory.
5. **Tracking and control:** a controller follows a reference subject to constraints; state feedback and independent diagnostics identify divergence.
6. **Independent safety-related controls:** appropriate physical design, separation, protective sensing, guarding, interlocks and safety-related control architecture govern hazardous motion, including loss of power/communications. The application layer must not be able to override them. A ROS node, ML confidence threshold or LLM response is not a safety-rated function.
7. **Operations, maintenance and governance:** operators, EHS, controls engineering and maintenance own the operating envelope, change control, recovery and commissioning evidence. Management monitors business service and safety-related indicators separately.

Start with [robotics mathematics](robotics-math.md) for coordinate frames, kinematics, estimation, search, physics and optimization worked examples. Refer to [ROS 2 and deployment](ros2-and-deployment.md) for the transport, frameworks, runtime integration and reference configuration. The [safety and operations playbook](industrial-safety-and-operations.md) explains risk and acceptance evidence, not universal instructions.

## 4. Data contracts and labels

| Input | Example measurement | Contract and common failure |
|---|---|---|
| Encoder | Left/right rad/s, count/time | Direction, radius/track, rollover, slip, clock; wheel speed ≠ ground truth |
| IMU | Angular rate rad/s, acceleration m/s² | Frame, bias, scale, gravity/orientation convention, covariance; integral drifts |
| LiDAR | Range m + angle rad, per-beam timing | Min/max, no-return semantics, occlusion, dust/reflection, scan motion |
| Camera | Pixel u/v or image + intrinsics and extrinsics | Optical frame, distortion, synchronization, exposure, temperature, obstruction |
| Radar | Range m, bearing rad, radial m/s | Multipath, clutter, ambiguous associations, ego-motion |
| Global pose | x/y m, yaw rad, covariance | Map version, calibration, source validity, drift, jumps, uncertainty |
| Map | Grid resolution m/cell, origin transform, revision | Unknown ≠ free; payload/footprint and operating-zone constraints |
| Task | ID, authorized destination, deadline, load, state | No duplicate transitions; WMS confirmation and current revision |
| Protective state | Independently determined status and timestamp | Safety system ownership; fail closed if missing/stale; software demo is not hardware validation |

The labs use synthetic data: differential drive over independently seeded 500-step trajectories; nominal, corrupted-beacon/slip and long blackout; target tracking across 300 steps with sensor occlusion and false radar returns; known map and generated rays; closed circular pose graph with an injected false loop; 22-step local particle localization with known map. No real sensor performance assumptions. Ground truth generates observations and scores predictions, not estimator inputs (except intentionally known poses for occupancy mapping, anchored origin and simulated loop correspondences, which are declared assumptions). No pretrained model weights.

For real data, collect timestamped synchronized and access-controlled logs using approved data-capture methodology; ground truth from separately validated instrumentation/labelers. Separate entire runs, routes, vehicles, payloads, maps, shifts and environmental regimes between development and independent evaluation. Never randomly split adjacent frames of the same run and claim generalization. Record calibration revisions, operating envelope and incidents without collecting unnecessary worker-identifying information. Test open-loop estimator accuracy, closed-loop simulation, worst-case failure recovery and independently approved field validation as different evidence layers.

## 5. Measured results: choose engineering judgment over hype

These are **local simulation measurements**, not field safety, cost or performance predictions. The test conditions intentionally expose failure modes and favorable assumptions.

![Measured robotics diagnostics](diagnostics.svg)

| Experiment | Baseline | Improved / comparison | Key lesson |
|---|---|---|---|
| Wheel/IMU/pose-source fusion, degraded | Wheel-only mean position RMSE 15.819 m | Gated EKF .123 m; ungated .651 m | Intentionally biased wheel scales and slip cause exaggerated drift; outlier gating helps |
| Localization blackout | Wheel-only 15.917 m | Gated EKF .708 m | Absolute pose outage still degrades estimate; monitor uncertainty and availability |
| Tracking during LiDAR occlusion | LiDAR-only RMSE 1.421 m | LiDAR/radar .225 m; all sensors gated .142 m | Independent sources help, corrupted radar needs gating; no guarantee in real clutter |
| Known-map scan matching | Prior error .552 m | Matched .103 m | Ideal endpoints and known map, not full SLAM |
| Pose graph with loop closure | Odometry ATE .556 m | Verified synthetic closure .246 m; false closure 3.939 m; robust false loop .428 m | A solver can converge to a wrong map; verify loop associations |
| Known-map particles | Dead-reckoning 1.251–1.328 m RMSE | 0.090–0.110 m on 3 seeds | Known map and local prior, not global localization guarantee |
| Footprint-aware path planning | Dijkstra 1,071 expanded nodes | A* 1,022 nodes, same objective | Heuristic advantage depends on obstacles; return no route when blocked |
| Speed control under load shift | P .284 m/s RMSE; PID .289 | MPC .159 m/s RMSE | Preview/model/constraint advantages in toy plant; PID tuning not universal |
| Fleet assignment | FIFO 19 pickup steps | Hungarian 3 steps | Optimize static assignment, then separately plan conflicts |
| Fleet routes | Independent routes: one vertex conflict | Prioritized reservation: zero discrete conflicts, 8 vs 6 abstract ticks | Longer but feasible discrete plan; real continuous separation not proven |
| MuJoCo passive pendulum | Euler, .01 s, 2.26% max relative energy error | RK4, .01 s, ~0.00000834% | Integrator and step size matter; not actuator verification |
| Offline ROS bag contract | 29 synthetic messages | 24 accepted / 5 rejected | Frame, time and range integrity before fusion |

The occupation example uses perfect discretized rays and known poses, so observed occupied precision/recall both 1.0 on ~96.7% observed cells. This is not a real mapping accuracy guarantee. P vs PID and heading vs pure pursuit results are retained even when the more sophisticated alternative is worse. MPC had a known preview, simple linear model and no real dynamics/payload; compare fairly on matched field scenarios before choosing.

![Generated map, planned route and pose graph traces](navigation-example.svg)

## 6. Integrated warehouse mission

```python
from projects.robotics.warehouse_mission import run

result = run()
for name in ("recoverable_mission", "closed_aisle_mission"):
    mission = result[name]
    print(name, mission["reached_goal"], mission["replans"])
# recoverable_mission True 1
# closed_aisle_mission False 1
```

On a generated map, a new obstacle invalidates the route; the independent synthetic protective input inhibits progression. A fresh audited route is computed, but the simulated gate stays latched until an explicit trusted reset at a stationary checkpoint and a **subsequent fresh cycle**. Communications loss also inhibits progression. The recoverable route reaches the goal in 81 abstract grid steps; the fully closed aisle escalates without reaching it. Trace is stored in [warehouse_mission.json](../../reports/volume-09/warehouse_mission.json). These are discrete grid steps, not physical distance/time, real safety stopping behavior or a ROS controller. A qualified industrial safety architecture is separate.

### Implementation choices

| Problem | Suitable alternatives | When NOT to select |
|---|---|---|
| Pose fusion | EKF/UKF, error-state KF, factor graph, particle filter | Non-Gaussian multimodal pose with plain EKF; poorly calibrated noise |
| Map/localization | Known map + AMCL, SLAM Toolbox, Cartographer, visual-inertial SLAM, GNSS/INS outdoors | Mapping sparse repetitive features with no independent verification |
| Global route | Dijkstra/A*, hybrid A*, lattice, PRM/RRT, Nav2 planners | A grid point planner for nonholonomic heavy vehicle dynamics |
| Tracking | Kalman/EKF, Hungarian/JPDA, learned detector+tracker | Treating bounding boxes or class confidence as calibrated range |
| Local control | PID, pure pursuit, linear/quadratic MPC, vendor controllers | Unvalidated gains, unconstrained models or real-time deadlines not met |
| Arm planning | Analytical IK, numerical IK, MoveIt 2, industrial vendor stack | IK endpoint solution treated as collision-free joint trajectory |
| Multi-robot | Fleet vendor, assignment + reservation, MAPF/CBS, OR-Tools coordination | Point-cell reservation considered continuous collision safety |
| Simulation | MuJoCo, Gazebo + ROS 2, Isaac Sim | Simulation as safety case substitute; actual environment differs |
| Perception models | OpenCV, YOLO/RT-DETR, U-Net, sensor fusion; edge runtime | LLM/VLM providing unverified geometry or actuation |

## 7. Troubleshooting and practice

| Symptom | First diagnostic | Safer recovery principle |
|---|---|---|
| Pose jumps when a global update arrives | Inspect map/odom/base transforms, innovations, timestamps, covariance | Reject invalid observations; escalate uncertain localization |
| Drift in repeatable straight travel | Encoder scale, wheel slip, gyro bias and calibration provenance | Validate on independent measurement rather than tweak until test matches |
| Camera/LiDAR detections disagree | Extrinsics, latency, exposure, occlusion and association | Degrade/abstain; do not assume missing object is absent |
| Map looks clean but path blocked | Unknown cells, footprint, map origin/resolution/revision, nonholonomic limits | No-route is a legitimate outcome |
| Planner converges but route impossible | Constraint status, map age, independent segment/trajectory audit | Reject and replan; never drop hard constraints |
| MPC deadline / solver failure | Solver status, real-time budget, constraints, model validity | Inhibit application progression and use independent approved fallback |
| Frequent route deadlock | Persistent goals, edge swaps, priority and reservation horizon | Escalate to fleet operator; validate alternate schedule |
| Stale diagnostics or disconnected cloud | Time domains, receipt heartbeat, auth and link | Local independently designed safe behavior; no blind retry |
| Protective system trip | Stop task escalation, maintain latched state, review approved diagnostics | Only qualified people follow site-approved recovery; no bypass/reset-to-motion |

**Worked practice.** (1) Compose a sensor frame 0.2 m forward of a base at (2,1) m facing north, then transform point (1,0): (2,2.2) m. (2) Show that a radar range/bearing update has different information from camera-only bearing; run the occlusion experiment. (3) Disable loop closure and compare endpoint error; add false closure, observe optimizer success is not localization correctness. (4) Mark a corridor unknown, assert planner returns no route. (5) Introduce conflicting fleet paths; audit persistent goal occupancy and edge swaps. (6) Feed a stale route revision, then a healthy sample; gate stays inhibited until authorized stationary reset and a fresh cycle. (7) Compare physics engine timestep and integrator on the same passive model; do not transfer those values to a real arm. (8) Read the bag audit and add an independently generated invalid frame/time fixture; it must be rejected before estimation.

[Mathematics](robotics-math.md) · [ROS 2 and deployment](ros2-and-deployment.md) · [Industrial safety and operations](industrial-safety-and-operations.md) · [Evidence](../../reports/volume-09-validation.md) · [Handbook](../../README.md)
