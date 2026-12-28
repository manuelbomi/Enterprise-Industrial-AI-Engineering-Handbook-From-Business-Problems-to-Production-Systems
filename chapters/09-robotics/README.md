# Robotics, autonomy and physical constraints

Perception is only one part of a robot.

## Expanded engineering module

[Volume 09 — Robotics, autonomous systems and industrial automation](../../projects/robotics/README.md) covers frames, kinematics, EKF and LiDAR/radar/camera fusion, occupancy mapping, scan matching, pose graphs, particles, audited planning, PID/MPC, fleet reservations and fault-gated abstract mission, actual passive MuJoCo and offline ROS 2 bag contracts. Read the [industrial safety and operations guide](../../projects/robotics/industrial-safety-and-operations.md) and [observed local validation](../../reports/volume-09-validation.md). All experiments are synthetic/offline and cannot certify machinery or protective functions; real ROS 2 runtime and site commissioning remain untested.

## What you will learn

ROS 2, Nav2, LiDAR, radar, camera, IMU, EKF, SLAM, tracking, PID, MPC, independent safety controls.

## When to use it

Fuse timestamped sensor observations with known frames and covariance. Plan within physical constraints; use certified independent safety mechanisms. Keep LLMs outside safety-critical control loops.

## Industrial example

AMR warehouse logistics, vehicle perception and operator assistance.

## Try it

`See examples/optional-recipes.md`

## Architecture

![Reference architecture](../../images/09-robotics.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
