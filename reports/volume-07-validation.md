# Volume 07 — local execution evidence

**Run date: 2026-12-28 (US Eastern / UTC).** All cases synthetic, small, independent teaching fixtures. No real factory, inventory, supplier, route, worker, energy or customer data. CPU Intel Xeon Platinum 8573C, 2 visible CPUs, numerical threads capped at 2; CP-SAT and optional cross-solver examples use one worker/thread. Python 3.12.16. Local environment: NumPy 2.2.6, pandas 2.3.3, SciPy 1.18.1, scikit-learn 1.10.0, statsmodels 0.15.0, Matplotlib 3.11.2, XGBoost 3.5.0, pytest 9.2.0, OR-Tools 9.15.6755, PuLP 4.4.0, Pyomo 6.11.0, highspy 1.16.1, SimPy 4.1.2, optional Gurobi Python library 14.0.0. Full suite also uses PyTorch 2.16.0+cpu, TorchVision 0.29.2+cpu, OpenCV 5.1.0.95. No GPU, GitHub Actions, paid cloud or externally configured license credentials. Tiny opt-in Gurobi comparison completed using locally available package setup; no cloud/license activation or commercial-scale entitlement claim.

**64 tests passed**, including 17 new optimization tests, one unrelated anyio pytest-plugin deprecation warning. All 12 experiment commands exit zero, plus SVG generation. Initially PuLP 4.4 rejected the older direct LpVariable constructor; corrected to problem.add_variable and solve-statistics API and re-ran both solver comparisons and full tests. Routing baseline payload initially exceeded van capacity during construction; corrected the fixture, retained explicit negative test for capacity/duplicate sites, and independently checked both plans. No relaxation of safety/business constraints or test bypass.

## Reproduction

Follow [commands and optional requirements](../projects/optimization/README.md#11-run-from-repository-root-no-github-actions). The evidence JSON is the stdout from each actual local command; raw run wall times include interpreter/imports, model construction, solver and metrics, not a production throughput SLA. Model-level solve time is stored where applicable. Reproduce sequentially with OPENBLAS_NUM_THREADS=2, OMP_NUM_THREADS=2, MKL_NUM_THREADS=2; tiny MIP optima may have alternate tie solutions. OR-Tools Routing is time-bounded heuristic; objective not guaranteed reproducible on different hardware/releases. Initial condition and all input assumptions explicitly defined in code.

## 1. LP/MILP product mix, multi-objective and solver verification

Two product variables and three resource constraints. Original integer optimum A15/B30, $285,000 margin. For A lots of four and B lots of six:

| Policy | A / B units | Synthetic margin ($) |
|---|---:|---:|
| Continuous LP relaxation | 17.1429 / 28.5714 | 285,714.29 |
| Floor-rounded LP | 16 / 24 | 248,000 |
| Produce only higher unit-margin B | 0 / 36 | 252,000 |
| Exact MILP | 4 / 36 | 272,000 |

LP margin bound minus integer optimum $13,714.29. MILP uses 464 fabrication, 328 assembly, 116 test hours of 480/400/120. Objective checked against enumerating all feasible batch pairs. On illustrative carbon cap of 1,200 kg, best $210,000 with 1,050 kg; 1,500 kg allows $272,000 at 1,460 kg. Caps 1,800 and 2,400 do not change optimum. Not a full Pareto frontier.

Actual SciPy/HiGHS, PuLP/HiGHS, Pyomo/HiGHS and optional Gurobi all gave $272,000 and feasible batch quantities. First three share solver family HiGHS, not independent search algorithms; enumeration is the independent oracle. No performance ranking based on tiny model times. [Raw production](volume-07/production.json), [cross-modeler](volume-07/solver_comparison.json), [opt-in Gurobi](volume-07/solver_gurobi.json).

## 2. Scheduling, transportation, routing, workforce, sourcing and maintenance

| Synthetic fixture | Baseline | Decision result | Validation |
|---|---:|---:|---|
| 4 jobs / 11 operations, 3 machines + maintenance | 41 h makespan, 69 weighted late h | 27 h, 15 weighted late h | CP-SAT optimal; independent coverage, duration, precedence and overlap checks, objective/bound 1002 |
| 3 warehouses, 3 demand regions | $705 freight | $635 | LP fixed 195 demand units, capacity and lane validation |
| 6 stops, 2 vans capacity 6, service windows | 128 travel-min | 112 travel-min | feasible earliest-time/load/visit audit, tiny exhaustive optimum 112; heuristic itself did not prove optimal |
| 7 fictional workers; 2 days × 2 shifts × 2 skills | $2,032 wages | $1,616 | exactly 8 shifts / 64 hours in each, skills, rest, coverage, cost |
| 3 suppliers; quantity 120, budget $2,520 | $2,321 procurement, 24.72 expected late units | $2,336, 23.52 expected late units | risk-adjusted cost $2,765.96 vs $2,759.36; expected defects ≤1.56, MOQ/diversification |
| 5 optional maintenance candidates; crew 10 h, budget $8k | $17,275 assumed expected net | $19,500 | probability-first A/C/D vs optimizer A/B; 10 h, $7,500 spend |

Risk-weight sensitivity: λ=1.5 uses 24/72/24 units from three suppliers, $2,520 budget, expected late16.56; expected risk-adjusted cost at original penalty $2,818.08, higher than λ=1 result. Economics depend on unverified assumed probabilities/effect. Half assumed maintenance effectiveness reduces optimized fixed plan net to $6,000. No causal claim, no mandatory maintenance tradeoff.

[Scheduling](volume-07/scheduling.json), [transportation](volume-07/transportation.json), [routing](volume-07/routing.json), [workforce](volume-07/workforce.json), [sourcing](volume-07/sourcing.json), [interventions](volume-07/interventions.json).

## 3. Stochastic, robust and CVaR inventory

Using Volume 06 synthetic panel seed42 (1,440 rows, 15 SKUs), choose three SKUs dense-01, seasonal-01, lumpy-01. Origins 84 and 90, 3-month **aggregate** protection bucket, 40 training paths and 500 fresh conditional paths per origin. Training seed 42+origin; fresh seed 842+origin; per-SKU streams offset by 1009. Future-observed demand perturbation leaves sample paths and starting stock unchanged. Same procurement budget $1,900, storage 240 unit slots, lots [5,5,2], holding/shortage/purchase assumptions across policies. No time-of-arrival, capacity of suppliers, lead-time or correlation across SKU paths. The fresh paths use the same fitted distribution; two held-out actual blocks are **synthetic**, not field verification.

| Origin | Policy | First-stage order units | Mean fresh cost ($) | Fresh CVaR90 cost ($) | Fresh fill | Held-out actual cost ($) |
|---:|---|---|---:|---:|---:|---:|
| 84 | Mean demand | 75 / 105 / 4 | 4,373.49 | 6,080.60 | 79.53% | 4,276 |
| 84 | Expected cost | 85 / 100 / 2 | 4,220.13 | 6,039.58 | 81.52% | 4,145 |
| 84 | Robust finite set | 60 / 100 / 18 | 4,990.11 | 6,344.24 | 73.97% | 5,158 |
| 84 | CVaR .90 | 85 / 95 / 6 | 4,326.20 | 6,056.80 | 80.65% | 4,412 |
| 90 | Mean demand | 105 / 70 / 12 | 2,764.02 | 4,166.52 | 92.96% | 3,419 |
| 90 | Expected cost | 105 / 75 / 8 | 2,727.57 | 4,231.58 | 93.47% | 3,152 |
| 90 | Robust finite set | 60 / 80 / 34 | 3,862.69 | 4,836.44 | 79.96% | 4,730 |
| 90 | CVaR .90 | 100 / 75 / 12 | 2,764.60 | 4,142.78 | 92.76% | 3,369 |

Starting stocks [29,21,2] and [27,23,1]; actual demand [136,149,0] and [150,109,0]. Actual filled fractions expected 82.46% and 88.80%; mean demand 80.70% and 86.87%. Robust sample objective is worst scenario cost, CVaR is upper-tail cost; no direct comparison of differing *training objective* values. Independent scenario recourse/recomputed cost matches mathematical solution at each origin. Robust performed worse on fresh and actual here; CVaR lowered fresh tail vs expected at origin90 but not at origin84. Do not choose a production policy by these two holdouts. Use validation-based risk/constraint choice, larger and calibrated correlated scenario sets, and sequential inventory balance before field deployment. [Raw inventory evidence](volume-07/inventory.json).

## 4. Queueing and discrete-event simulation

16 independent seeds 42–57; common arrivals and services for 2/3 stations within each replication, 160h arrivals, 40h warmup by arrival time, drain to completion. Exponential 9 arrivals/hour, exponential service rate6/hour/station. Bursty mixture has same expected interarrival rate but increased dispersion, not M/M/c. Per-condition report contains replication mean estimates/t confidence intervals, average replicate p95, number of observed jobs; these are not statistically independent job-level intervals.

| Regime | Stations | Analytical M/M/c mean wait (min) | Simulated mean wait (95% t CI) min | Mean replicate P95 min |
|---|---:|---:|---:|---:|
| Exponential | 2 | 12.86 | 12.30 [10.77,13.83] | 49.82 |
| Exponential | 3 | 1.58 | 1.50 [1.29,1.71] | 10.12 |
| Bursty | 2 | Not applicable | 39.37 [32.41,46.34] | 123.87 |
| Bursty | 3 | Not applicable | 8.18 [7.30,9.07] | 35.46 |

Paired mean wait reduction: 10.80 [9.43,12.18] min exponential, 31.19 [24.84,37.55] min bursty. Per-config observations 17,141 exponential and 17,151 bursty. One station analytically unstable. Synthetic economic proxy $30/part-hour wait and extra station $40/h yields net $8.62/h and $100.36/h under respective assumptions; no guaranteed cost or throughput saving. Actual distributions, breaks, downtime, rework, finite shift and bottleneck effects require measurement. [Queueing JSON](volume-07/queueing.json).

## 5. Model predictive control (offline energy demo)

12 hypothetical one-hour intervals with known load and tariffs, 4-step receding horizon, buffer2–12kWh, input0–8kWh and efficiency .9, identical starting/ending buffer 6kWh. Exact LP/MILP backend. Flat replacement $13.26 vs receding horizon $6.03, same total input energy, shifted timing. Perfect-information toy, not field MPC, energy saving or regulation compliance. Failure test rejects impossible requested load. No physical action. [Raw trajectories](volume-07/mpc.json).

## 6. Runtime and limitations

| Command module | Full local wall seconds |
|---|---:|
| production | 0.88 |
| transportation | 0.77 |
| sourcing | 0.65 |
| workforce | 1.42 |
| interventions | 0.67 |
| inventory | 2.37 |
| scheduling | 0.72 |
| routing | 2.19 |
| queueing | 2.54 |
| mpc | 0.58 |
| solver_comparison | 3.52 |
| solver_comparison --local-gurobi | 2.03 |

[Raw measured wall times](volume-07/wall_times.json). These times include imports and Python overhead, can vary by machine and are not representative-scale production performance. Generated [diagnostics](../projects/optimization/diagnostics.svg) show actual JSON in figures; SVG architecture and plots rendered and inspected locally. Code and results are not plant, workforce, sourcing or financial advice; they are independent engineering lessons. Exact optimization proves results for the stated models, not real outcomes or physical safety. No ERP/MES connector, registry, cloud deployment, route map, vendor license for production, real worker schedule, approved CO₂ measurements or multi-period constrained stock simulation has been implemented in this volume.
