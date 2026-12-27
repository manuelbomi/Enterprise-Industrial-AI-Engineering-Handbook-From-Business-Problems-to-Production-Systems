# Robotics, autonomy and physical constraints

Perception is only one part of a robot.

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
