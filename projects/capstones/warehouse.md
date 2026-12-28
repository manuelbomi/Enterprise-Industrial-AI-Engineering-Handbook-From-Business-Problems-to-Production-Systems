# Capstone 6 — Autonomous warehouse and robotics laboratory

**Decision:** Can an abstract warehouse work request be assigned and routed without discrete reservation conflicts, and can the mission stop when independently supplied fault inputs make progression invalid? This is a software simulation, not robot control or a certified safety function.

![Warehouse data and decision architecture](diagrams/warehouse.svg)

## Executed system

Run python -m projects.capstones.warehouse. [Source](warehouse.py) composes actual prior Volume 09 modules: fleet task assignment and point/cell/time reservations, paired wheel-only vs gated/ungated EKF evaluation on independent seed 1451 degraded synthetic trajectory, and a separate mapped grid mission using LiDAR-style ray casting, known-pose occupancy, footprint-aware planning and independent synthetic fault supervisor. The EKF is a separate benchmark, not coupled to the grid mission. Fleet three-robot toy compares independent shortest paths vs prioritized reservations, including vertex and opposite-edge conflicts and occupied goals. Closed corridor with no plan must not return conflicting routes.

Mission grid observes obstacle/map-revision changes and simulated communication loss. A path is audited before progression and the supervisor denies stale/faulted conditions, latches until trusted reset; a reset itself does not allow movement. Recoverable mission replans; an unavailable aisle returns exception to human WMS mock. Assert every advanced abstract tick had permission. No actual emergency-stop wiring, velocities, robot dispatch or real equipment.

## Mathematics and business worksheet

Localization estimates state from motion and measurements; EKF uncertainty uses covariance and gated innovation (defined in Volume 09). Position RMSE=sqrt(mean(||estimated_xy−truth_xy||²)) meters; two errors 0.1/0.3 m yield .224 m. Truth only scores, never a filter input. Discrete path cost in ticks, makespan=max arrival ticks. A path with 6 ticks and a conflict isn't better than one with 8 ticks and none; independent collision audit is mandatory, but a zero discrete conflict is NOT continuous swept-volume or human safety evidence.

Business metrics include queue time, throughput, completed order tasks, recovery, staffing, energy and equipment costs; estimate cost/time only from measured representative system. Never translate simulated grid ticks into actual seconds, savings, or permissible motion. A worker and safety engineer decide acceptance.

## Deployment scenario (reference only)

WMS approved task → mission planner → ROS 2/Nav2 using calibrated camera/LiDAR/IMU, transforms, EKF/SLAM → route reservation/navigation → independently designed and validated protective controls/authorized site logic → physical system (outside handbook). Simulators Gazebo/Isaac/MuJoCo and offline ROS bags useful before actual integration; Volume 09 executes passive MuJoCo and CDR/rosbag separately. No ROS/Gazebo/Nav2 runtime in this capstone. Fully assess dynamics, braking, human interaction, communications, map boundaries, access, e-stop and protective architecture with qualified experts under applicable standards. Never use the Python gate as a field safety controller.

Illustrative advisory acceptance: all simulated routes audited, no advancement while gate denied, no route returned for impossible corridor. Actual design latency/clearance/safety thresholds require target and hazard analyses. Stale pose, map mismatch, occupied protective field, communications lost → deny abstract progression and escalate, independent real protective systems unaffected. Monitor localization residual/uncertainty, route reservation and failure rates, queue and human review; replay approved traces offline.

## Practice

Close aisle, inject stale scope/pose, and observe no simulated advancement. Compare fleet reservation horizon and baseline route conflict; audit changes separately. Try new maps and more robots with simulation only. Actual system design and site tests must be approved by responsible robotics and safety professionals.

[Evidence](../../reports/volume-14-validation.md) | [Robotics](../robotics/README.md) | [Return](README.md).
