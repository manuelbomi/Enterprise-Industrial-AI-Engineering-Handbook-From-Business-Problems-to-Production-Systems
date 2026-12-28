# ROS 2, robotics frameworks and deployment scenarios

This guide is for moving from the offline [Volume 09 labs](README.md) to a formal integration plan. **No ROS 2 runtime, Nav2, Gazebo, MoveIt 2 or Isaac Sim instance was run here.** The actual tested ROS-related example is [rosbag_audit.py](rosbag_audit.py): it uses the Python rosbags library with ROS 2 Jazzy schemas and CDR/SQLite serialization, not DDS or a real robot. The runtime references below are not production deployment instructions or safety designs. Keep simulations in an isolated VM/container or approved lab without any route to live robot networks or drivers.

## 1. Understand a ROS 2 system

ROS 2 is a middleware and package ecosystem, not one AI model. A node owns a function (driver, localizer, planner, controller, recorder, monitor). Topics are asynchronous streams; services are request/response operations; actions are longer operations with goal, feedback, result and cancellation semantics. Use an action for an authorized simulated navigation goal instead of direct velocities. A goal cancellation is not a certified physical stop. DDS/RMW transports typed messages with QoS; compatible requested/offered policies matter. Executor/callback design, clocks, threading, resource constraints and network behavior affect latency. Lifecycle nodes manage configure/activate/deactivate/cleanup states; application lifecycle status is not safety state.

| Message or interface | Typical content | Engineering concern |
|---|---|---|
| sensor_msgs/LaserScan or PointCloud2 | Range scan / point attributes | Per-beam timing, range limits, frame, no-return, scan motion |
| sensor_msgs/Image + CameraInfo | Image and intrinsics | Encoding/stride, distortion, matching calibration, synchronization |
| sensor_msgs/Imu | Quaternion, rates, accelerations and covariance | Unavailable fields, units/frame, covariance semantics; no fabricated zero uncertainty |
| nav_msgs/Odometry | Pose and twist with covariances | Parent/frame and child meaning, time, duplicate transform authority |
| geometry_msgs/TransformStamped, tf2 | Rigid transforms, time | Frame naming, extrinsic calibration, transform at acquisition, no latest-time guess |
| nav_msgs/OccupancyGrid | Origin/resolution, grid cells | Occupied/free/unknown, map version, row ordering |
| nav_msgs/Path | Geometric path | Not a validated dynamically feasible trajectory |
| geometry_msgs/Twist/TwistStamped | Velocity reference | Version/API differences; never expose uncontrolled write access |
| diagnostic_msgs/DiagnosticArray | Health/status | Timestamp, owner, severity semantics, explicit unavailable |
| Nav2 NavigateToPose action | Goal, feedback/result | Authorized goal/state, cancellation, no automatic success treated as safety |

ROS frame chain: **map → odom → base_link → sensor**. The odom frame is continuous/local but drifts; map is global reference and may jump with relocalization; base_link is physical reference fixed to robot. Transform at measurement timestamp. Maintain a single authority for each edge, static extrinsics published by calibrated robot description/TF process. Avoid simultaneously publishing wheel and EKF odom→base_link; global localization may own map→odom. Coordinate system (REP-103/105), units and optical-frame convention must be checked with known targets. For 3D vehicles use appropriate orientation/frames and geodesy; do not use 2D assumptions on slopes.

### QoS, timing and availability

Common policies: best-effort vs reliable delivery, volatile vs transient local durability, history depth, deadline, lifespan and liveliness. Choose per stream and validate publisher/subscriber compatibility. High-rate sensors often use sensor-data QoS prioritizing fresh data; reliable delivery may backlog stale readings under congestion; a map may require compatible transient-local behavior. QoS is not proof of safety, message freshness or real-time deadline. A queue delay budget and acquisition time differ from arrival time. Record header time, receipt time, sequence/message identity and source clock; verify sync and out-of-order. In simulations use one /clock authority and use_sim_time; a paused/reset simulation clock must not be mixed with wall/monotonic time. Real systems need approved synchronized clocks, receipt watchdogs and clock-domain failure detection. Don't substitute current time for missing acquisition time.

The [actual offline bag lab](rosbag_audit.py) writes LaserScan and Imu messages to a temporary local SQLite rosbag2 version-9 bag with Jazzy definitions, using serialize_cdr; reads raw CDR and validates frames, acquisition/record timestamp, duplicate/order, range and covariance contract. 29 records: 24 accepted, 5 rejected (duplicate, delayed, wrong frame, NaN, future). +Inf is allowed in the fictional no-return scan convention, not a valid finite range. Real driver semantics differ; validate with official schema/device specification. The bag is deleted after test. No actual ROS bag playback performed. In a real approved offline replay, never replay control/action topics into an operational graph; inspect target isolation, bag provenance and network first.

### Reference code/configuration (not executed in ROS runtime)

- [scan_observer.py](ros2_reference/scan_observer.py) is a read-only rclpy node that subscribes to synthetic /lab/scan, reports aggregate counters, and never publishes commands or exposes a service/action. Syntax checked without ROS; runtime not verified.
- [ekf_sim_reference.yaml](ros2_reference/ekf_sim_reference.yaml) shows a robot_localization mask for planar simulation: state order 15 values x,y,z,roll,pitch,yaw,vx,vy,vz,vroll,vpitch,vyaw,ax,ay,az; wheel forward velocity and IMU yaw rate, single TF authority. YAML syntax/mask lengths checked; actual semantics/timing/model calibration not tested. All settings are fictional. Without absolute pose correction, local estimate drifts. Do not treat integrated wheel pose and derived wheel velocity as independent sources; unknown covariance is not zero.

In an approved **isolated simulation** with ROS 2 Jazzy installed and simulated publishers only, availability can be inspected with documented tools:

```bash
# Reference only; no hardware network, actuator driver or control topics.
# Do not regard discovery settings alone as a security boundary.
ros2 node list
ros2 topic list -t
ros2 topic info /lab/scan --verbose
ros2 topic hz /lab/scan
ros2 bag info /path/to/approved/offline/synthetic/bag
# Read-only observer, lab ROS environment:
python projects/robotics/ros2_reference/scan_observer.py --ros-args -p use_sim_time:=true
```

No live ROS calls required for the handbook. In operational graphs introspection/capture can disclose proprietary content or disrupt timing; use approved site/OT tools. Namespace or ROS_DOMAIN_ID alone is not authentication. Evaluate DDS authentication/access control/encryption and certificate provisioning in assessed architecture; protect keys and disallow untrusted nodes.

## 2. Navigation stack and alternatives

Nav2 coordinates map server, localization (AMCL for suitable 2D known maps), global planner, local controller, behavior tree/task execution, costmaps, recovery, lifecycle manager and optional Collision Monitor. SLAM Toolbox may build a suitable 2D map; 3D LiDAR or visual-inertial SLAM requires different approach/evaluation. robot_localization provides EKF/UKF for state estimates; tf2 handles timestamped frames. ros2_control supports hardware abstraction/controllers; not safety-related verification. MoveIt 2 supports arm motion planning, robot description, collision scene and constraints; a planned trajectory is not automatically safe.

| Pipeline | Framework candidates | Evaluation |
|---|---|---|
| Pose and odometry | robot_localization, tf2, vendor localization, GNSS/INS (outdoor) | Error vs independent reference, discontinuities, drift, uncertainty/availability |
| Known-map indoor | AMCL, Nav2, fiducials, vendor localization | Similar aisles, map changes, relocalization and sensor failure |
| Mapping | SLAM Toolbox, Cartographer, ORB-SLAM/visual-inertial or LiDAR SLAM where suitable | ATE/RPE, loop validity, map accuracy, compute/deadline and update process |
| Global/local navigation | Nav2 planner/controller plugins, hybrid A*, lattice, MPC, vendor autonomy | Footprint, feasible dynamics, route/trajectory validity, completion and recovery |
| Industrial arm | MoveIt 2, analytical IK, vendor motion planners/controllers | Calibration, joint limits, reach/pose accuracy, collision scene and validated cell |
| Visual perception | OpenCV, TorchVision, YOLO/RT-DETR, U-Net, depth camera and tracking | Independent labels across conditions; range/pose accuracy and latency |
| Sensor transport | OEM driver, ROS2/DDS, CAN/J1939, OPC UA gateway where suitable | Device contract, clock, loss, calibration, authorization, version |
| Fleet orchestration | Vendor fleet API, ROS 2 integrations, WMS/MES, optimization (Volume 07) | Idempotent tasks, reservations, charging, traffic, payload, fallback |

Costmaps represent occupancy/inflation and obstacles. Footprint may vary with load; use actual footprint/dynamics as determined by qualified engineering. Unknown map policy must be explicit and validated. The lab uses conservative 4-connected grid, not Nav2. Collision Monitor is an optional CPU-level supplementary feature; upstream states it does not provide hard real-time safety certification ([Nav2 Jazzy docs](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/core_servers/collision_monitor/configuring_collision_monitor_node/)). No software-only configuration here constitutes independent protection.

## 3. Device and simulator selection

| Target | Suitable work | Trade-offs / requirements |
|---|---|---|
| NumPy/SciPy CPU | Algorithm education, replay, math, optimization and fault tests | Not a physics simulator or middleware |
| MuJoCo | Numerical rigid-body/joint/contact dynamics, control research, headless CPU | Parameters and integrator affect results; actual passive example only |
| Gazebo Harmonic + ROS 2 Jazzy where supported | Virtual sensor/robot/world, simulated TF/DDS/Nav2 integration | Bridge/schema/time, description, plugins, noise, compatibility |
| NVIDIA Isaac Sim / Isaac ROS | Photorealistic synthetic sensors, GPU/perception and bridge research | Check release, OS, GPU/VRAM, drivers, renderer and licenses; not tested |
| CPU industrial IPC | Structured tasks, protocol gateway, compact algorithms | Profile CPU/thermal/deadline, approved security and realtime strategy |
| NVIDIA GPU / Jetson / edge accelerator | Multi-camera/deep perception, TensorRT/ONNX compatible models (Volume 11) | Power/thermal, operators, calibration, end-to-end latency, memory, drift |
| Private cloud / on-prem enterprise | Batch training, logs, fleet analytics/optimization, data products | No safety dependency on cloud/network; isolate OT, privacy and access |

For Gazebo use distribution-compatible [official pairing guidance](https://gazebosim.org/docs/harmonic/ros_installation/) and [ros_gz integration](https://gazebosim.org/docs/harmonic/ros2_overview/). In isolated simulation, begin with passive world and synthetic-only topics, robot description, calibrated virtual sensors, explicit bridge allowlist and simulation clock; verify frames, types and QoS. Evaluate localizer and routes against known virtual truth. Add simulation controller under controlled lab plan, never bind live hardware. Validate failure cases, seeds and simulator versions. For Isaac Sim, check [official documentation](https://docs.isaacsim.omniverse.nvidia.com/) for supported driver/OS/ROS bridge and license; WSL/laptop compatibility depends on version, rendering and GPU memory. RTX-class laptop can run small CPU/headless labs without Isaac; don't install heavyweight stacks blindly. MuJoCo passive example ran CPU/headless with no physical connections.

Domain randomization (lighting, texture, dynamics, noise) and synthetic training data can help perception, but may miss rare real hazards. Record simulator parameter distributions and compare separately approved field data. Simulated truth may not be accessible to a deployed model. No vehicle-specific safety design or real-world autonomous navigation provided.

## 4. Production architecture references

**Warehouse AMR:** WMS task API → authorized fleet scheduling (Volume 07) → robot application within OT zone → timestamped sensors and TF → map/localization → route and locally feasible trajectory → approved controller boundary. Separate independently validated protective system addresses hazards regardless of task or network. Confirm pickup/delivery using verified identifiers; update WMS through idempotent acknowledgments. Telemetry goes through approved read-only gateway to enterprise analytics. Stale job, no route, suspect localization, blocked dock or network outage become explicit states/escalation, not success or blind retry.

**Outdoor industrial vehicle:** approved operating envelope and OEM interfaces; camera/LiDAR/radar/GNSS/IMU/odometry, geofence and perception evaluated for actual terrain/weather/payload. GNSS may be poor under trees/buildings; indoor extrapolation unreliable; dynamics and safety functions product/site-specific. Use reviewed system, independent controls, qualified application validation. Bicycle and tracking labs illustrate math only.

**Industrial robot cell / machine tending:** fixture and part detection (OpenCV/3D vision), calibrated transform to robot frame, verified grasp plan, planned joint trajectory (MoveIt or vendor controller) and independent qualified cell guarding/interlocks. MES records verified outcome/quality status. If pose unknown or tool fails, approved fallback; do not use chat-generated trajectory or detection confidence for personnel protection. A model update changes assumptions; revalidate via MOC.

**Hybrid plant platform:** edge perception/telemetry (Volume 05/11), controlled OT gateway, streaming/curated storage (Volume 10), local fleet optimization and predictive maintenance, batch cross-site analytics, registry and promotion (Volume 12). Separate application and safety decisions. No cloud connectivity requirement for local safety response. Avoid raw camera export unless authorized. Sign/pin model artifacts with input contract, calibration, test evidence and rollback. No Azure/AWS resources created.

## 5. Contracts, troubleshooting and operations

Reusable message envelope for analytics, illustration only:

```json
{
  "schema_version": "lab.telemetry.v1",
  "robot_id": "fictional_amr_01",
  "mission_id": "sim_task_17",
  "clock_domain": "simulation",
  "acquisition_ns": 1200000000,
  "received_ns": 1210000000,
  "frame": "base_link",
  "map_revision": "demo-map-v2",
  "calibration_revision": "demo-cal-v1",
  "signal": "wheel_forward_velocity",
  "value": 0.42,
  "unit": "m/s",
  "quality": "synthetic_valid",
  "source_sequence": 42
}
```

Data engineering owns durable idempotent event ingestion, schema compatibility, secure transport and retention. Robot application owns source/conversion; safety system owns separate qualified interface/response. For real multi-robot traces use correlation IDs, acquisition/receipt clocks, event order and source identity; sequence may not survive reboot without boot/session ID. Record loss/late, TF failures, innovations, route revision, planner/no-route/status, tracking errors, p95/p99 latency/jitter, thermal/deadline and interventions. Logs do not authorize actions. No raw OT/private data in public repo.

- Node visible but no messages: inspect publisher/subscriber QoS compatibility, namespace, type and clock. Don't lower requirements indiscriminately to turn a test green.
- TF extrapolation: check acquisition/receipt time, frame and clock; don't simply use newest transform. Duplicate TF authority causes inconsistent transforms.
- Laser outlier: inspect range convention, calibration, environmental limits and timestamps. +Inf/no-return is not a detected obstacle or guaranteed free physical space.
- EKF jumps: verify covariance, frames, correlated sources, initialization and model; mark unavailable and escalate.
- Nav2 route exists but unsuitable: validate footprint, load, curvature, audit and deadline; route is not safety certificate.
- Bridge races/GPU overload: profile exact version, types, data copy, hardware/runtime in controlled simulator/bench; avoid live debug disrupting controls.

Further official references: [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/), [QoS](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Quality-of-Service-Settings.html), [tf2 tutorials](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/Tf2/Tf2-Main.html), [robot_localization](https://docs.ros.org/en/jazzy/p/robot_localization/), [Nav2 Jazzy](https://docs.nav2.org/jazzy/), [SLAM Toolbox](https://docs.ros.org/en/jazzy/p/slam_toolbox/), [MoveIt 2](https://moveit.picknik.ai/main/index.html), [Gazebo Harmonic](https://gazebosim.org/docs/harmonic/), [MuJoCo](https://mujoco.readthedocs.io/), [rosbags](https://ternaris.gitlab.io/rosbags/). Validate compatibility and actual device integration; only package versions in [local evidence](../../reports/volume-09-validation.md) were run.

[Return to Volume 09](README.md) · [Industrial safety and operations](industrial-safety-and-operations.md)
