# Volume 07 — Operations research and mathematical optimization
## From forecasts and risks to feasible, cost-aware decisions

Imagine somebody on the shop floor asks, “We have two products, limited welding hours and a customer due date. How many units should we make?” Yesterday you built a demand forecast, and last week the ML team estimated supplier failure risk. Those models predict what might happen. They don't tell you which production mix, purchase order or shift assignment is feasible.

That's the job of **operations research (OR)**: turn limited resources, preferences, physical limits and uncertain outcomes into understandable decisions. The optimizer is a decision-support component, not a substitute for engineering approval, finance, safety controls or an actual enterprise scheduler.

All examples here are deliberately small, synthetic, independent of any employer and runnable on a CPU. All money and performance results are simulated. See [measured execution evidence](../../reports/volume-07-validation.md).

![From forecast to independently audited plan](architecture.svg)

## 1. How to pick the right method

| Business problem | Decision output | Start with | Consider if needed | Business measure |
|---|---|---|---|---|
| Product mix under limited weld/test hours | integer production lots | LP relaxation + MILP | stochastic capacity, setup/changeover binaries | contribution margin, fill rate |
| Job-shop schedule | operation sequence/start times | dispatch rule + CP-SAT | MILP, flexible job-shop, rolling reschedule | lateness, makespan, utilization |
| Warehouse-to-dealer allocation | shipment quantities | transportation/network-flow LP | MILP with fixed truck/lot costs | freight spend, fulfillment |
| Vehicle/service-technician routes | ordered stops per vehicle | feasible manual route | routing with capacity, time windows | miles, travel/time, SLA |
| Supplier selection | allocated quantities, selected vendors | cost-only LP/MILP | risk-aware sourcing, correlated scenarios | cost, disruption, quality |
| Parts inventory with lead-time uncertainty | constrained purchase proposals | mean demand plan | stochastic MILP, CVaR, robust scenarios | shortage cost, fill, cash |
| Workforce scheduling | qualified shift assignments | existing roster | MILP or CP-SAT | coverage, cost, rest, fairness |
| Predictive-maintenance prioritization | discretionary work-order proposals | risk threshold | knapsack with benefit, crew and money | avoided expected loss |
| Warehouse/inspection congestion | staffing/cell count | queueing formula | discrete-event simulation | mean/p95 wait, WIP, throughput |
| Plant energy scheduling | proposed setpoints within modeled limits | fixed rule or simple tariff schedule | MPC/LP; physics model | energy cost, peaks, feasibility |

Optimization is not always necessary. If you have one machine and one straightforward rule, a deterministic heuristic may be excellent. If decisions are discrete, constraints on resources/skills/ordering matter more than a slightly better demand forecast. If the outcome is random, don't solve one optimistic point forecast and assume it will work. Use simulation to understand what could happen, and optimization to choose actions under explicit preferences. If an LLM is useful, let it explain already validated plan trade-offs using cited artifacts or parse review notes; it must not fabricate constraints, solver status, or authorize execution. Independent safety limits and mandatory work stay outside optional optimization.

## 2. Modeling vocabulary and math from first principles

- A **parameter** is known at the planning origin: current stock, available hours, unit contribution margin, typical service time or conditional scenario. A **decision variable** is something we can choose: how many units, whether to buy from a supplier, whether a person is assigned to a shift.
- An **objective** scores feasible choices (maximize profit, minimize cost, weighted tardiness or risk). A **constraint** says what is allowed. A resource limit is normally hard; a business target may be soft only if an authorized owner explicitly accepts a slack/penalty. Safety constraints must never be softened by a cost term.
- A feasible solution satisfies every hard rule in original units; an optimal solution is best within the model and solver's proven tolerance. A model that optimizes fabricated or stale parameters can be optimally wrong.
- A **solver** computes solutions. A **modeling library** represents a problem for a solver. **SciPy** exposes HiGHS; **PuLP** and **Pyomo** formulate models and can call HiGHS (or other configured engines). **OR-Tools CP-SAT** is a constraint/integer solver; **OR-Tools Routing** searches routes. **Gurobi** is a separate optimization engine. **SimPy** runs events, not exact optimization.

Let x be a vector of n decisions, c a vector of objective cost coefficients ($ per decision unit), A a matrix of resource consumption or balance coefficients and b a vector of capacity limits (units appropriate to each row). A basic linear program is minimize cᵀx subject to A x ≤ b and lower/upper bounds. A dot product cᵀx = Σ_i c_i x_i, i indexes decisions, is total dollars. Example: x=(3,4) units and c=(10,20) $/unit → cost $110; a constraint 2x₁+3x₂≤20 labor-hours is satisfied at 18h. Use equality for exact balance, and ≥ for minimum service. Maximize contribution margin by minimizing its negative.

LP uses continuous variables. MILP adds integer restrictions (count of units, orders or workers) and binary variables (0/1 selected). The feasible region of LP is a polytope; optimal LP can often be found by simplex or interior-point algorithms. MILP solvers combine relaxations, branching and cuts. For maximization the LP relaxation gives an upper bound on achievable integer objective; for minimization it gives a lower bound. A branch-and-bound example: LP says x=2.7 boxes → split branches x≤2 and x≥3, solving/pruning their relaxations. The optimum may be neither the result of rounding independently nor the choice with largest individual margin.

**MIP gap** compares an incumbent and a valid bound. For minimization example: feasible cost $104 and lower bound $100 → absolute gap $4, relative gap about 3.85% of incumbent (solver-specific denominator near zero). It does not mean every decision has a 3.85% error or operational risk. If solver stops with infeasible, unbounded, unknown, numerical failure or timeout, never assume returned variables are an optimum. The local labs intentionally require optimal termination for exact examples; a production deadline may permit a separately checked incumbent within an agreed gap. Routing is explicitly heuristic and checked separately.

Our [model builder](model.py) uses named variables and named linear constraint rows. It returns a verified vector plus objective/status. It independently checks finite values, bounds, integrality, each row and the recomputed objective; only then rounds nearly integral values. No unsafe rounding, silent relaxing or purchasing.

~~~python
from projects.optimization.model import Model
m = Model()
boxes = m.var("boxes", cost=-5, upper=3, integer=True)
# Maximize contribution $5/box subject to two labor-hours per box.
m.row("labor_hours", {boxes: 2}, upper=5)
x, info = m.solve()
print(x, info)  # 2 boxes, objective_min=-10
~~~

**Hard/soft example:** if a deadline target is not mandatory, add nonnegative tardiness T≥C−due to penalty objective, not to prohibited safety limits. If physically impossible, ask the planner to change the authorized input/resource scenario, not let the optimizer violate a mandatory constraint.

## 3. Product mix: LP, MILP, duals and multi-objective optimization

[Production module](production.py) reuses the introductory [production MILP](../../labs/optimization.py) without erasing it. Product A contributes $5,000/unit, B $7,000/unit. Hours per unit and available hours:

| Resource | A | B | Capacity |
|---|---:|---:|---:|
| Fabrication | 8 | 12 | 480 |
| Assembly | 10 | 8 | 400 |
| Test | 2 | 3 | 120 |

Let a,b physical units A,B. Maximize 5000a+7000b dollars subject to 8a+12b≤480 h; 10a+8b≤400 h; 2a+3b≤120 h; a,b nonnegative integers. (a,b)=(15,30) uses 480/390/120 hours → $285,000. The legacy optimum is preserved.

What if a line must make whole batches of A=4 units and B=6 units? Set a=4u and b=6v where u,v integer **batch counts**. Each batch has proportionate hours and margin. The [implemented lab](production.py) solves the LP relaxation via SciPy linprog, the integer problem via HiGHS MILP, and enumerates every feasible pair as an independent small oracle. It compares against floor rounding (valid only here with all resource usage positive, no minimum-demand constraints) and producing only product B.

Measured: LP $285,714.29 (physically fractionable relaxation); integer $272,000 (4 A, 36 B); floor-rounded LP $248,000; all-B $252,000. The LP bound minus actual MILP optimum is $13,714.29. Do not call that money lost to the optimizer; it's the relaxation gap from indivisibility.

The LP dual/shadow price tells you the local marginal objective change per extra capacity unit around the continuous solution, not a guarantee for an integer problem. Example: linprog returns assembly marginal −$71.43 per extra hour for a **minimized negative margin**, i.e. locally +$71.43 maximum contribution per additional assembly hour under the same active basis. Extra labor-hour cost must be compared with actual incremental realized margin. Fabrication and testing constraints are dependent here; individual shadow prices may be nonunique. Check sensitivity by re-solving rather than extrapolate a dual across large changes or changing lot sizes.

**Multi-objective:** Suppose product A uses 50 and B 35 modeled kg CO₂e per unit. Maximize margin subject also to carbon budget 50a+35b≤E kg; E an approved upper limit. A=4, B=36 uses 1,460 kg. At E=1,200 optimum becomes B=30, $210,000; at E=1,500 the $272,000 plan is feasible. The epsilon-constraint method varies a limit and exposes trade-offs rather than pretend arbitrary weights have universal meaning. A Pareto-efficient point cannot improve one objective without worsening another in the feasible set; these sampled bounds are not a full certified frontier. Weighted trade-offs should use agreed comparable units or normalized targets (e.g., $ margin − $/kg equivalent × modeled emissions), not a subtraction of dollars and kilograms without conversion.

~~~python
from projects.optimization.production import build, evaluate
import numpy as np

lots = np.array([4, 6])
model = build(lots, carbon_limit=1500)
batch_counts, information = model.solve()
print(evaluate(batch_counts, lots), information)
~~~

### Same problem using different solvers

[solver_comparison.py](solver_comparison.py) represents the identical named model in SciPy, PuLP/HiGHS, Pyomo/HiGHS and optional local Gurobi. All returned $272,000 against independent enumeration. PuLP and Pyomo are not additional independent mathematical optimization algorithms in this comparison: both use HiGHS. Gurobi was tested with a tiny locally available package license; no cloud credentials, license activation or paid service. Only run the opt-in on an authorized local installation. Review [vendor terms](https://www.gurobi.com/) and compatibility for any real workload. The default installation/run does not require Gurobi.

PuLP 4.x uses problem.add_variable and returns solve-statistics object; older 3.x examples may construct LpVariable directly and check integer status. Don't blindly mix APIs. The first run identified that exact API difference, corrected it, and reran.

| Tool | Strong fit | Limitations |
|---|---|---|
| SciPy linprog/milp | CPU teaching LP/MILP, lightweight arrays | less modeling ergonomics for giant symbolic models |
| PuLP + HiGHS | small/medium readable LP/MILP | solver/version features differ; modeling overhead |
| Pyomo + HiGHS | expressive symbolic families, scenarios, many solver integrations | model generation overhead and engine dependency |
| OR-Tools CP-SAT | discrete scheduling/logical constraints | integer coefficients/time scaling; not general continuous LP |
| OR-Tools Routing | practical routing search with dimensions/time windows | local search is not always globally optimal |
| Gurobi | sophisticated commercial mathematical solver | authorized license + TCO; benchmark fit, don't assume superiority |
| SimPy | event simulation and bottleneck analysis | not an optimizer, assumptions need validation |

Other alternatives: CBC and SCIP (use actual compatible install), network flow algorithms, dynamic programming for finite-state stage decisions, nonlinear/quadratic programming for nonlinear costs/physics. These additional engines are conceptual references, not falsely reported as executed. Use open-source first unless a commercial vendor empirically improves performance, maintainability or support.

## 4. Job-shop scheduling with CP-SAT

A product mix chooses *how many*; a job shop chooses *when* and *in which order*. Four fabricated jobs follow ordered operation routes:

| Job | Operations (hours) | Due hour | Priority |
|---|---|---:|---:|
| Lift frame | weld 5 → paint 3 → assembly 4 | 17 | 2 |
| Truck body | weld 4 → paint 4 → assembly 3 | 15 | 3 |
| Service module | paint 2 → weld 3 → assembly 2 | 13 | 1 |
| Prototype | weld 3 → assembly 5 | 22 | 1 |

Overlapping machines violate physical capacity. Planned maintenance blocks weld [7,9), paint [10,12), assembly [16,18). Variables S_jk (start hour) and E_jk (end hour) for job j, operation k; E_jk=S_jk+p_jk duration hours. Precedence S_j,k+1≥E_jk. Example 5h weld starts hour 2 → end hour 7, next paint may start at hour 7 or later. Two operations on same machine must not overlap; CP-SAT interval no-overlap models this directly, including fixed maintenance intervals. If machine assignments are flexible, use optional intervals and exactly-one selection (extension).

Completion C_j is final end hour, due d_j (hour). T_j=max(0,C_j−d_j) tardiness hours; C_max=max_j C_j makespan. Example finish at 22, due17 → T=5. Priority weight w_j dimensionless. Minimize Σ_j w_j T_j first, then C_max. To encode exact lexicographic order in bounded integer-hour setting use (H+1)Σ_j w_j T_j + C_max where H is valid horizon bound; one weighted-hour improvement exceeds all possible changes of makespan between 0 and H. This is a scalar ranking, not dollars; choose priorities with planner.

[CP-SAT lab](scheduling.py) compares a feasible earliest-due-date serial schedule against optimal scheduling with concurrent machines. It independently audits every operation, exact duration, precedence, overlap with other operations and maintenance. Measured: baseline 41h makespan, 69 weighted late hours; optimized 27h, 15 weighted late hours, objective bound equals incumbent. Serial baseline is deliberately simple, not a claim against a mature scheduler; also benchmark stronger dispatch rules, alternate shifts, setup time, release times and overtime.

~~~python
from projects.optimization.scheduling import serial_baseline, optimize, check
baseline = check(serial_baseline())
schedule, result = optimize()
print(baseline, result)
# A tested checker can reject bad plans before review.
print(check(schedule))
~~~

CP-SAT handles interval constraints and logical assignment naturally. MILP can model ordering using binary decisions and carefully derived big-M/disjunctive constraints; overly large M causes weak bounds or numeric problems. If decisions are continuous use LP/MILP or another solver instead. If realistic variability/downtime changes outcomes, stress the plan in a discrete-event simulation, reschedule on relevant events and account for schedule stability (avoid changing every order every minute).

![Measured optimization diagnostics: feasible region, Gantt schedule, inventory risk and queueing](diagnostics.svg)

## 5. Network distribution and service-vehicle routing

**Transportation LP**: x_ij units shipped warehouse i to demand region j. Unit freight c_ij dollars/unit, supply s_i units, demand d_j units, lane upper bound u_ij units. Minimize Σ_ij c_ij x_ij subject to Σ_j x_ij≤s_i, Σ_i x_ij=d_j, 0≤x_ij≤u_ij. Example 10 units at $4/unit → $40 freight; two warehouses send 6 and 4 to meet demand 10. A closed lane has bound zero, not a low penalty. This simple network matrix with integral data often yields an integral extreme solution; arbitrary additional side constraints can remove integrality.

[Transportation lab](transportation.py): three warehouses (90,70,60 supply), three regional demands (65,55,75), fictional costs and lane limits. Exact shipped 195 units, unused supply 25; checked baseline $705 vs optimum $635. Supply decisions, truck fixed charges, consolidation, lead time and shipment indivisibility may require MILP.

**Vehicle routing:** instead of quantity across lanes, choose ordered stops. Binary x_ijv=1 if vehicle v traverses arc i→j; travel cost t_ij minutes or dollars; objective sum t_ij x_ijv. Each customer visited exactly once, route starts/ends depot, no disconnected subtours, sum payload≤vehicle capacity; service starts respect windows and precedences. Example a van with 6 units carrying loads 2+3+2=7 is infeasible; split deliveries require a different model. If travel=8 min, service 5 min and next site earliest time 25, arrival after previous start 10 is max(10+5+8,25)=25 min. Routing engine uses capacity and time dimensions plus route construction/local search, not independent point ordering.

[OR-Tools routing lab](routing.py): 6 fake grid sites, 2 vans, capacity 6 each, 120-minute shift, 5-minute service and individual windows. Travel cost is twice Manhattan grid distance, no real roads. Evaluate independently by reconstructing earliest feasible arrival, load, depot return and unique service. Baseline 128 travel-min, heuristic 112; exhaustive two-route enumeration on this tiny fixture also found 112. The heuristic engine alone does **not** prove optimum. Larger routing problems use bounded searches and feasible incumbents; exact enumeration scales factorially. In real work use licensed distance matrices, lawful working-time limits, vehicle skills, traffic uncertainty, breaks, customer access and route reassignment approval.

~~~python
from projects.optimization.transportation import run
from projects.optimization.routing import optimize, exact_oracle
print(run()["optimized"])
print(optimize())
# Only six stops: independent exact oracle usable for teaching.
print(exact_oracle()["travel_minutes"])
~~~

## 6. Sourcing: risk, cost and supplier diversification

[Supplier example](sourcing.py) assumes three hypothetical sellers, capacity, MOQ, per-unit procurement costs, purchase setup $40, estimated late probability p_i, estimated defect rate r_i. These are input assumptions, not validated rates from a trained model; connect to [Volume 02 supplier project](../structured_ml/README.md) later. For supplier i choose q_i units and y_i in {0,1} selected. Link MOQ_i y_i≤q_i≤capacity_i y_i. If MOQ=20, capacity=100, y=0 forces order0; y=1 permits 20..100. Sum q_i=120 required. At least two vendors, none supplies >60% (72 units); total spend≤$2,520; expected defective count ≤.013×120=1.56. These are business constraints, not guarantees of actual defect rate.

Minimize Σ_i (c_i+λ L p_i)q_i + F y_i: c_i procurement $/unit, L disruption $/late unit, λ dimensionless risk preference, p_i calibrated probability late per order assumption, F fixed ordering dollars. Example c=$17, p=.34, L=$18, λ=1 → $23.12/unit expected risk-adjusted cost. Expected late units 20×.34=6.8, not necessarily fractional physical late shipments. Linear expectation requires marginal probabilities; actual correlated delays and whole shipment disruption change tail risk. Avoid assuming every unit arrives independently.

Measured cost-only spends $2,321, expected late units 24.72; risk-aware spends $2,336, expected late units 23.52; risk adjusted cost $2,765.96 → $2,759.36. Increasing λ to 1.5 uses backup vendor and budget $2,520, reduces expected late units to16.56, albeit higher expected cost at the original weight. Review quality, cost, dual sourcing, geography and supplier criticality. Use historical scenario dependencies, not fabricated certainty; compute uncertainty around probability estimates, validate causal impact of expediting and business approvals. When budget impossible, solver returns infeasible—not an unauthorized order.

## 7. Workforce and optional maintenance decisions

[Workforce lab](workforce.py) uses binary x_wdsr for worker w, day d, shift s, role r; 1 if employee assigned. Create variables only for qualified roles. Exact coverage Σ_w x_wdsr=need_dsr. Each worker performs max one role/shift/day, max shifts, night-to-next-day rest constraint. Example two binary assignments for same worker on one day must sum≤1; employee qualified for welding only can't be assigned assembly. Objective Σ c_ws x_wdsr costs $ per shift (eight hours × wage × hypothetical 1.2 night factor), e.g. $25/h day=$200; night=$240. Existing roster $2,032 vs optimized $1,616, same eight shifts/64 person-hours. Real union, jurisdiction-specific labor limits, privacy, operator certifications, availability, accessibility, equity and fairness must be explicitly modeled and reviewed with HR. This exercise does not define real legal compliance. Do not score people with protected attributes or use optimizer to evade worker safety. Consider max undesirable shifts, preferences, rotating duties, and lexicographic fairness bounds rather than simply cheapest labor. Check every readable roster independently.

[Maintenance interventions](interventions.py): for optional non-safety-critical task i, x_i∈{0,1}, p_i predicted failure probability, loss_i avoidable loss USD, effect_i probability/expected fraction prevented if failure would occur, cost_i intervention spend USD. Expected net B_i=p_i×loss_i×effect_i−cost_i. Example .8×$25,000×.6−$3,000=$9,000. Maximize Σ B_i x_i under budget Σ cost_i x_i≤$8,000 and crew Σ hours_i x_i≤10h. Baseline probability-first selects A,C,D ($17,275 assumed expected net); exact optimizer picks A,B ($19,500). Half the assumed intervention effect cuts selected plan expected net to $6,000. This is not causal evidence or actual savings: model probability does not establish intervention effectiveness. Required inspections and independently validated safety responses are never optional items, even if estimated net benefit is negative.

~~~python
from projects.optimization.sourcing import run as suppliers
from projects.optimization.workforce import solve as roster
from projects.optimization.interventions import run as interventions
print(suppliers()["risk_aware"])
print(roster()["optimized"])
print(interventions()["optimized"])
~~~

## 8. Stochastic and robust inventory — directly connected to Volume 06

Read [Volume 06 joint-demand forecasting](../forecasting/README.md) first. Instead of ordering each SKU independently to P90, a portfolio planner must share scarce budget/space and reason about uncertainty. This is a two-stage model: choose one order vector now; then model the consequences after uncertain demand is realized. It is not permissible to choose a different order for each scenario before seeing actual demand.

[Inventory lab](inventory.py) uses three fictional SKUs (dense-01, seasonal-01, lumpy-01). At as-of origins 84 and 90, generate 40 three-month demand paths from Volume 06, aggregate each *joint temporal path*, then optimize. Independent SKU random streams approximate cross-SKU independence (no estimated network correlation). Current stock from historical demand only. No future target is used in scenarios or order computation. All models share $1,900 procurement limit, 240 equivalent unit slots, integer order batches [5,5,2], purchase costs [$9,$11,$14], unmet penalties [$38,$50,$70], holding costs [$2,$3,$4] per ending unit/protection bucket. All order units assumed available before aggregated demand, **not** a multi-period arrival, varying lead-time or backorder simulator. See Volume 6 for a sequential replenishment simulator and future capstone for combined constrained sequential policy.

Let q_i=L_i b_i units, L_i units/lot, b_i nonnegative integer lots. I_i starting on-hand units. Demand d_is units in scenario s, U_is unmet and V_is leftover units. Constraints:
- procurement Σ_i c_i q_i ≤ B dollars; storage Σ_i (I_i+q_i)≤K unit slots. Example q=10 units at $9 consumes $90, with I=5 uses 15 slots.
- inventory balance I_i+q_i+U_is−V_is=d_is. E.g. stock5, order10, demand18 → shortage3, leftover0; demand9 → shortage0, leftover6. Nonnegative recourse. Cost C_s=Σ_i(c_i q_i + u_i U_is + h_i V_is), dollars, u_i shortage penalty per unit, h_i ending holding penalty per unit. For example order10 cost90 + shortage3×38 = $204 if no leftover. Independent post-solve evaluation computes canonical unmet=max(d−available,0), leftover=max(available−d,0); no gaming recourse.
- Deterministic **mean-demand** solve uses average demand as one scenario. Expected-cost stochastic solve minimizes (1/N)Σ_s C_s on N=40 training paths. Example costs $100,$200,$600 → mean $300.
- **Finite-scenario robust** (minimax) minimizes η subject to C_s≤η for all training scenarios. η dollars, worst sample cost, e.g. $600 above. This protects modeled scenarios only, not all conceivable demands. A high-cost rare path can distort allocation across SKUs. Classical robust optimization can define interval, polyhedral or budgeted uncertainty sets; evaluate conservatism and tractability.
- **CVaR** (conditional value at risk, upper tail for cost) at level α=0.9 minimizes η + [1/(N(1−α))]Σ_s z_s, with z_s≥C_s−η, z_s≥0. η (threshold) and z_s (exceedance) dollars; α dimensionless. With 10 equally weighted costs, α=.9 targets highest cost; with 20, average of two worst. For 4 costs [0,38,76,114] and α=.625, 1.5-sample tail → (114+.5×76)/1.5=$101.33. CVaR differs from VaR (a quantile only). Risk preference belongs to decision owner, not model developer.

For each policy evaluate fixed orders on 500 **fresh conditional draws** (different seeds, same fitted forecast, not independent field data) and the actual three-month synthetic holdout at each origin. Do not reoptimize on holdout. Mean-demand baseline satisfies all same constraints. The expected policy obtained lower fresh-path mean cost than mean-demand at both origins. The robust and CVaR demos sometimes did worse on fresh tails/actual outcomes, illustrating finite scenario sample/model error; don't cherry-pick a policy after observing test. A realistic validation sequence would select scenario size, robust uncertainty set, cost risk weight, service constraints and policy on independent validation, then test on separate horizons and pilot. Include scenario correlations, installed-base shifts, minimum service for critical parts, supply delay and shelf life, storage volume by SKU, supplier budget/lot MOQ, terminal and capital valuation. Optimize an explicitly chosen objective subject to service guarantees or chance constraints only if calibrated and authorized. This lab has no hard minimum fill-rate requirement, and shortage penalties are soft economic trade-offs, not safety rules.

~~~python
from projects.forecasting.data import generate
from projects.optimization.inventory import scenario_draws, initial_stock, plan, evaluate

panel = generate()
origin = 84
fit_paths = scenario_draws(panel, origin, 40, 42 + origin)
stock = initial_stock(panel, origin)
order, diagnostics = plan(fit_paths, stock, policy="expected")
fresh_paths = scenario_draws(panel, origin, 500, 842 + origin)
print(order, evaluate(order, stock, fresh_paths))
~~~

## 9. Queueing theory and discrete-event simulation

Ask “How many inspectors do we need for incoming parts?” Forecast gives arrivals/hour; constraints and variability determine backlog. Mean utilization near 100% is fragile because available work and service are random.

Start with an M/M/c queue: Poisson arrivals λ parts/hour, exponential service μ parts/hour **per station**, c independent parallel FCFS stations, stable infinite waiting space, no blocking/rework. Offered load a=λ/μ (dimensionless), utilization ρ=a/c. Example λ=9/h, μ=6/h, c=2 → a=1.5, ρ=.75; c=1 unstable (ρ=1.5; no finite steady-state wait). M/M/1 Wq=λ/[μ(μ−λ)] hours for λ<μ, e.g. λ=4, μ=6 → 1/3 h=20 min. General Erlang C:
- P_wait = [a^c/(c!(1−ρ))] / [Σ_(k=0..c−1) a^k/k! + a^c/(c!(1−ρ))]. Here factorial and sum count possible occupancy states; P_wait dimensionless.
- Wq=P_wait/(cμ−λ) hours, expected queue delay; for c=2, λ=9, μ=6 → P_wait≈.64286, Wq=.21429h=12.86 min.
- Little's law Lq=λ Wq expected parts waiting in stable steady state; 9×.21429≈1.93 parts. W includes wait + service; don't mix queue-only Lq with total system time.

Real factories have batch arrivals, setup, skill changes and non-exponential times. [SimPy lab](queueing.py) models arrivals, FIFO resource waits and departures. It compares two vs three stations on identical draws for each of 16 independent replications (common random numbers), generating arrivals for 160h, discarding first40h arrivals and draining the rest. Exp arrivals model checks M/M/c, then mixture of short/long gaps has same expected arrival rate but greater variability. All draws seed 42–57; no actual plant distributions. Estimate a 95% t interval of independent replication means m ± t_(.975,n−1) s/√n: m mean minutes, s sample SD of replication means minutes, n=16, t critical dimensionless. Example m=10,s=2,n=16,t≈2.13 → 10±1.065 min. Do not treat serially correlated per-job waits as independent samples. Paired CI for reduction uses difference by replication; p95 reported is mean of per-replication p95, not pooled quantile.

Measured mean wait:
- Exponential: 2 stations 12.30 min (analytical 12.86); 3 stations 1.50 (analytical 1.58).
- Bursty: 2 stations 39.37 min; 3 stations 8.18 min. Same expected rate, different queue behavior.
- Hypothetical staffing economics: lost opportunity $30/part-hour of wait, extra station $40/h, difference λ×paired reduction (in hours)×$30−$40/h. For exponential reduction 10.80min at 9/h gives $8.62/h net under assumptions; bursty $100.36/h. Wait value may not correspond to revenue or savings. Verify incremental throughput and labor, WIP financing, idle downstream cells, route changes and safety before investing. Pilot and test different service distributions, warm-up length, shifts, breakdown, rework, rejection and priority disciplines.

~~~python
from projects.optimization.queueing import mmc, generate, simulate
print(mmc(9.0, 6.0, 2))
arrivals, services = generate(seed=42, bursty=True)
print(simulate(arrivals, services, 2))
print(simulate(arrivals, services, 3))
~~~

Discrete-event simulation evaluates consequences for a given policy; to find best staffing, enumerate candidate c values, compare confidence intervals/cost and enforce service SLA. For expensive simulations consider simulation optimization, surrogate model, Bayesian optimization or designed experiments; validate using new random seeds and actual observations. Simulation does not prove a real line will meet service.

## 10. Receding-horizon control / model predictive control (MPC)

An optimizer for energy scheduling repeats as the state changes. A generic industrial example is an approved thermal buffer for a facility: model state E_t kWh, input u_t kWh in a 1h interval, efficiency e dimensionless, load d_t kWh; E_(t+1)=E_t+e u_t−d_t. At E=6, e=.9,u=4,d=3 → E_next=6.6kWh. Require 2≤E≤12 kWh, 0≤u≤8kWh per interval, and final reserve. Minimize Σ_t p_t u_t where p_t tariff $/kWh, e.g. .45×4=$1.80. Optimize future inputs across horizon H=4, propose first action, then re-observe state/reforecast and replan.

[MPC lab](mpc.py) uses deterministic, perfectly known **toy** future loads and prices; known future is an explicitly optimistic assumption, no actual controller. Compare flat buffer policy (replace load) against shifting purchases before high prices over 12 hours with same end reserve 6kWh and total input. Costs $13.26 vs $6.03. This is not a field energy saving, no thermal losses/nonlinear equipment limits/ramp/min cycles/real time-series uncertainty or supervisory hardware. In real engineering use system identification, uncertainty propagation, state-estimator and safety layer, separate validated PLC limits and fail-safe behavior. If missing/invalid sensor, forecast, solver feasibility or state limits, operator/validated controller takes over. Never wire this toy to actuators.

~~~python
from projects.optimization.mpc import plan
# Propose inputs only; this is an offline synthetic exercise.
proposed, status = plan(6., [3.,3.,4.,5.], [.1,.1,.12,.45])
print(proposed, status)
~~~

## 11. Run from repository root (no GitHub Actions)

~~~bash
python -m venv .venv-opt
source .venv-opt/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-optimization.txt
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
python -m projects.optimization.production
python -m projects.optimization.transportation
python -m projects.optimization.sourcing
python -m projects.optimization.workforce
python -m projects.optimization.interventions
python -m projects.optimization.inventory
python -m projects.optimization.scheduling
python -m projects.optimization.routing
python -m projects.optimization.queueing
python -m projects.optimization.mpc
python -m projects.optimization.solver_comparison
python -m projects.optimization.visual_examples --output outputs/optimization-diagnostics.svg
python -m pytest -q tests/test_optimization_projects.py

# Optional, authorized local Gurobi only; not needed for other examples:
# python -m pip install gurobipy==14.0.0
# python -m projects.optimization.solver_comparison --local-gurobi
~~~

Optional versions are [pinned](../../requirements-optimization.txt) from an actual Linux Python 3.12 installation. Core SciPy/NumPy examples require no additional solver libraries. For the full repository test suite install sequence and vision dependencies too (see root README); no GPU needed. Existing packages from Volume 6 can conflict with newer OR-Tools protobuf or other optional dependencies; isolate environments, not an unpinned kitchen sink. No GitHub Actions workflow is enabled.

Reference materials: [SciPy MILP](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html), [SciPy HiGHS LP](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html), [HiGHS](https://highs.dev/), [PuLP](https://coin-or.github.io/pulp/), [Pyomo](https://pyomo.readthedocs.io/), [OR-Tools job shop](https://developers.google.com/optimization/scheduling/job_shop), [OR-Tools vehicle routing](https://developers.google.com/optimization/routing), [SimPy](https://simpy.readthedocs.io/), [Gurobi](https://docs.gurobi.com/). These are official documentation entry points; version-specific behavior was checked by running the actual installed APIs.

## 12. Production workflows, troubleshooting and practice

Continue to [system design, contract, ROI, alternatives and worked exercises](systems-design.md). This is essential: an optimum in a toy notebook is not an industrial system.

**Executed, not yet field-ready:** LP/MILP, named independent audit and enumeration, real CP-SAT and Routing, PuLP/Pyomo/Gurobi, stochastic/finite-scenario robust/CVaR using Volume 06 paths, transportation, supplier/maintenance decisions, workforce, SimPy and analytical queueing, MPC demo, synthetic evidence and regression tests. Remaining: real approved ERP/MES and constraints, correlated/variable lead scenarios, multi-period inventory balances, stronger industrial scheduler/routing baselines, scale/timeout and infeasibility analysis on representative data, true physics/field integration, licensing and safety review, pilot ROI and capstone integration. No real scheduling, purchase order, vehicle dispatch or physical machine action occurred.
