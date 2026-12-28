# Volume 09 — observed local validation (2026-12-28 UTC)

**Scope:** offline synthetic numerical and physics simulations and a temporary local message bag. No robot, physical sensors, production network, real customer data, external write, control output, safety-rated implementation, paid API, GPU deployment or certified test. ROS 2 Jazzy schemas/rosbag2 CDR actually exercised via rosbags; actual ROS runtime, DDS, Gazebo, Nav2, MoveIt 2 and Isaac Sim **not** executed. Safety-related claims in this handbook concern architecture/design-review responsibilities and limitations rather than achieved PL/SIL/certification.

## Environment and reproducibility

Linux x86_64, Python 3.12.16, Intel Xeon Platinum 8573C, 9 logical CPUs visible, CPU only. NumPy 2.2.6, SciPy 1.18.1, Matplotlib 3.11.2, pytest 9.2.0; optional MuJoCo 4.2.0 and rosbags 0.11.11 (ROS2_JAZZY type store). PyYAML 6.0.5 used for parsing the unexecuted reference YAML. All optional experiments were run with the specified isolated dependency paths available; requirements selection is not a full frozen portable lock. Setup/commands in [Volume 09](../projects/robotics/README.md#2-run-the-educational-examples). Threads OMP/OpenBLAS/MKL=2, no external inference or GitHub Actions. Run each module separately from repository root using python -m projects.robotics.NAME; optional packages installed locally. Wall times include imports/startup, one observed sequential shared CPU run, not on-device latency or throughput.

| Module | Observed wall seconds | Result / evidence |
|---|---:|---|
| geometry | .558 | Rigid frame roundtrip, arm IK residual and singularity, differential/bicycle math |
| localization | 1.996 | 9 independent simulated trajectories, paired wheel/EKF/ungated models |
| perception | 1.947 | 6 paired single-target runs, LiDAR/radar/camera and gating; assignment |
| mapping | 1.644 | 21 known scan poses ×60 rays, local scan match, 41-node pose graph |
| particle_localization | .962 | 3 known-map local particle trials; 300 particles, 22 steps |
| planning | 1.020 | A*/Dijkstra equal cost, independent segment audit, replan/no-route |
| control | 1.446 | 12 speed simulation runs, plus 2 empty-plane path trackers |
| fleet | .592 | Static assignment, conflict demo, prioritized reservations and no-plan |
| safety_supervisor | .050 | 11 synthetic injected fault scenarios blocked; manual reset latch |
| warehouse_mission | 1.505 | Recoverable/no-route mission traces; actual abstract step assertions |
| physics_sim | .468 | Actual MuJoCo headless passive dynamics, four solver/timestep combinations |
| rosbag_audit | .439 | Actual temporary rosbag2 CDR read/write; 24 accepted, five rejected |
| All handbook tests | 21.34 | **123 passed**, 37 new (no skips); one third-party anyio pytest CallSpec2 deprecation warning |

Optional ROS2 reference subscriber was Python-syntax compiled; YAML parsed and both state masks length 15. That does not verify runtime behavior. No optional runtime tests misrepresented as executed.

## Observed numerical results and limitations

- [geometry](volume-09/geometry.json): point (2,2.2) m from composed frames; inverse error 2.22e-16 m; two planar IK solutions residual <2e-16 m, singular straight-arm determinant zero. Ideal rigid geometry only.
- [localization](volume-09/localization.json): seeds 1001, 2027, 9019, 500 × .1 s steps each, three scenarios. Position RMSE mean over seeds nominal wheel 12.594, gated .090 m; degraded wheel 15.819, gated .123, ungated .651 m; blackout wheel 15.917, gated .708, ungated .839 m. Wheel bias exaggerated, true pose generates noisy beacon, gating fixed chi-square threshold. Reports rejected outliers, NIS, NEES and covariance per run; these are not calibrated site reliability metrics. Long pose blackout deliberately harms estimates.
- [perception](volume-09/perception.json): seeds 71,173,881, 300 × .1 s steps, two scenarios. Occlusion RMSE mean over seeds LiDAR only 1.421 m, LiDAR/radar .225 m, all gated .142 m, all ungated .481 m. Single object fixed ego frame, ideal measurement models, generated false radar returns. No real detector, ego-motion or multi-object association performance test; association one hand-crafted gated assignment.
- [mapping](volume-09/mapping.json): 40×56 ideal ground truth grid at .25 m/cell, 21 poses ×60 rays; observed .9674 and confident .9670 of cells, occupied precision and observed recall 1.0, zero observed false-free occupied cells (ideal ray fixture). Prior .552 m scan-match error reduced to .103 m. Seed602, 41 poses, 40 odometry edges, one known synthetic loop: ATE .556 m before, .246 m corrected, 3.939 m corrupted linear loop and .428 m robust false-loop result; all solvers converged but false closure harms. Known correspondence, sparse toy pose backend, not full SLAM.
- [particle localization](volume-09/particle_localization.json): seeds71/572/981, 300 particles, 22 steps × .5 s, 30 beams, truth-generated observations, known map and local prior. Dead reckoning RMSE 1.251–1.328 m; particles .090–.110 m, zero failed updates in three trajectories. Not true global AMCL or relocalization guarantee.
- [planning](volume-09/planning.json): Dijkstra/A* 1,071/1,022 expanded nodes; equal objective 23.7175, 20.25 m geometric path, independent blocked-square segment clearance audit. Added obstacle invalidated route; repaired route audited, full map closure no route. Circular conservative footprint, 4-neighbor grid, not continuous nonholonomic dynamics or real safety.
- [control](volume-09/control.json): seeds319/819, 105 steps × .1 s, two scenarios, P/PID/MPC. Nominal mean speed RMSE .2372/.2376/.1200 m/s; shifted load .2840/.2892/.1592. MPC had known reference preview, simple linear plant, input/rate audit: zero violations and solver failures in these toy runs. Heading .0938 vs pure pursuit .1070 m cross-track RMSE in empty-plane arc (nearest discretized reference points); PID and pure pursuit not automatically better. No validated control gains or field timing.
- [fleet](volume-09/fleet.json): 3 synthetic robots/jobs, FIFO 19 vs optimal static assignment 3 pickup steps; independent paths conflict once, prioritized audit zero vertex/edge conflicts, makespan 8 vs 6 discrete ticks; one-lane exchange no plan. Abstract point-cell coordination only, not guaranteed completeness or continuous/human safety.
- [safety supervisor](volume-09/safety_supervisor.json): 11 injected faults, 11 blocked; 58 total evaluations, startup inhibited, healthy-after-fault remains latched, moving reset fails, stationary trusted reset requires fresh cycle. Actual logic test, no safety certification, protective device or real-time hardware.
- [warehouse mission](volume-09/warehouse_mission.json): recoverable case 81 abstract steps, 10 denied/no-step ticks, 1 replan, 4 injected fault ticks blocked; closure case 10 abstract steps, 6 denied/no-step ticks, 1 unsuccessful replan, does not reach goal. All progression permitted by toy gate and geometric edge audit. Stationarity between abstract steps is an assumption, not measured physical state.
- [physics](volume-09/physics_sim.json): MuJoCo 4.2.0, zero actuators, eight simulated seconds each, passive mass/hinge, Euler/RK4 at .01/.002 s. Small-angle analytical period 1.418787 s, measured ~1.420 s; Euler .01 maximum relative energy error .02262, RK4 .01 8.34e-8. No real contact/payload/controller validation.
- [ROS bag audit](volume-09/rosbag_audit.json): actual CDR serialization/deserialization with ROS 2 Jazzy type definitions in temporary sqlite rosbag2 version 9; 29 records, 12 valid /lab/scan, 12 valid /lab/imu, 5 rejected (duplicate, delayed, wrong frame, NaN, future). No actual ROS2 live network, transport, driver or replay tested.

[Observed timings](volume-09/timings.json). Regenerate the diagnostic SVGs with python -m projects.robotics.plot_diagnostics. Source and raw evidence are synthetic and reproducible; no opaque model weights, hardware interfaces or proprietary plant diagrams.

## Outstanding scope and responsible industrial adoption

Requires approved representative sensor/ground truth measurements, localization/calibration/pose uncertainty under real environmental regimes, actual ROS 2/Gazebo/Nav2/MoveIt/Isaac integration and latency/availability tests, multi-object/ego-motion and validated robot footprint/dynamics, production identity and network/IT-OT interface, durable fleet task/charging/deadlock management, OOD handling, contact/actuator models, target IPC/edge/GPU profiling. **Requires separate qualified risk assessment, safety-related architecture/requirements and validation, commissioning, training, OT security, change management and site-specific acceptance before any operational use.** No achieved functional-safety performance, applicable legal determination, production availability, or real ROI claimed. Standards scope references in [industrial safety and operations](../projects/robotics/industrial-safety-and-operations.md).

[Return to Volume 09](../projects/robotics/README.md)
