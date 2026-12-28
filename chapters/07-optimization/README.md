# Prescriptive analytics and operations research

Predict what may happen; optimize what to do.

## Full learning volume

Read [Volume 07: Operations research and mathematical optimization](../../projects/optimization/README.md) for first-principles math, runnable production/schedule/transport/workforce/supplier/maintenance/inventory/queueing/MPC examples, actual SciPy/HiGHS, PuLP, Pyomo, OR-Tools, SimPy and optional local Gurobi, figures and measured comparisons. Continue with [enterprise system design and worked exercises](../../projects/optimization/systems-design.md) and [execution evidence](../../reports/volume-07-validation.md).

## What you will learn

MILP, LP, CP-SAT, Gurobi, OR-Tools, SciPy HiGHS, stochastic optimization, simulation, MPC.

## When to use it

Use integer variables for discrete resources, linear constraints for capacity, CP-SAT for scheduling. Validate feasibility and optimality status. Forecast uncertainty feeds scenarios; safety constraints remain hard constraints.

## Industrial example

Production mix, inventory allocation, job-shop scheduling, supplier expediting and service routing.

## Try it

`python -m labs.optimization`

## Architecture

![Reference architecture](../../images/07-optimization.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
