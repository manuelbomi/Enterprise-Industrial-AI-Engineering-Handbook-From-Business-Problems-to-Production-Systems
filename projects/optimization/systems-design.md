# Volume 07 — From a solved model to an enterprise decision product

This companion guide assumes you have worked through [Volume 07 labs](README.md). A working solver is a starting point. A real team must still preserve data lineage, prove the plan is feasible in original units, compare a decision with what would otherwise have happened, and earn stakeholder trust.

## 1. Discovery with the decision owner

Meet the production planner, service-parts planner, maintenance manager, procurement leader and IT/data owners. Start with:
- What decision happens every hour/day/week/month? Who owns it? Who approves it and when?
- Which constraints are non-negotiable (contract, capacity, qualified staffing, required minimum stock, safety), which are policy preferences, and which information is missing?
- Who defines the economic cost ($/unit short, overtime, margin, rush freight, working capital, warranty loss, cost to change a committed slot)?
- What if the plan is late, infeasible, or the source system is stale? What currently happens?
- How are current manual rules measured? Is there a strong dispatch heuristic or commercial planning system already available? Do not optimize against a deliberately weak baseline and label the result business value.
- Can we pilot one product family, warehouse, or plant with human approval? What scale and skill/team ownership are required?

Document the action, constraints, cost units/horizon, default and degraded paths, approval authority, expected KPI, data rights and required acceptance tests as a decision record. A principal engineer is responsible for the model *and* the operational process, not just the solver call.

## 2. Data contract and input snapshot

Optimization gets much of its value from high-quality data engineering. A precise forecast with wrong routings, outdated capacities or unavailable stock can generate an infeasible plan.

| Domain table / data product | Example fields (illustrative) | Validate before solve |
|---|---|---|
| Product/routing | SKU, version, BOM, batch size, operation machine, time/unit, release date | approved revision, positive durations, compatible routing, consistent units |
| Available capacity | resource/site, time bucket, available hours, outage/maintenance calendar, last update | no double counting, approved availability, timezone, nonnegative capacity |
| Demand/order | order ID, due date, qty, location, priority, commitments, as-of | duplicates/cancellations, maturity, contractual priority, locked orders |
| Inventory/supplier | SKU/location, on-hand, in-transit, reserved, MOQ, pack, lead, cost, quality | reconcile inventory position, open PO age, positive valid lot, allowed supplier and currency |
| Forecast artifact | model version, origin/cutoff, horizon, SKU, quantile/path ID and units | source availability, regime, no future realized outcomes, matching lead/window |
| Workforce/vehicle | pseudonymous worker/asset ID, skills, shift/time window, capacity, availability | authorized roles, rest/qualification rules, no irrelevant personal attributes |
| Economic parameters | currency, contribution/variable cost, holding/lost contribution, carbon or risk penalties, effective date | finance owner, consistent currency/time basis, scenario sensitivity |

Store an immutable versioned decision snapshot and a separate outcome table. In an event-driven architecture, handle event time and ingestion time, deduplication, delayed/corrected records, and receipt/issue reconciliation before feeding optimization. As far as model lineage goes, snapshotting input is analogous to [forecast vintage in Volume 06](../forecasting/README.md).

An illustrative JSON request is below; it is a contract sketch, not an implemented API. Note the units, planning horizon, forecast/input versions, and required decision owner. Avoid putting raw worker/customer names or credentials into repository examples.

~~~json
{
  "decision_type": "inventory_replenishment",
  "request_id": "demo-site-A-2026-12",
  "as_of_utc": "2026-12-01T00:00:00Z",
  "snapshot_id": "synthetic-erp-v3",
  "forecast_version": "paths-v1-origin-90",
  "scenario_set_id": "demo-40-paths",
  "constraint_version": "approved-demo-constraints-v1",
  "horizon": {"length": 3, "unit": "month"},
  "budget": {"value": 1900, "unit": "USD"},
  "capacity": {"value": 240, "unit": "equivalent_unit_slots"},
  "objective": "expected_total_cost_USD",
  "solver_budget_seconds": 30,
  "decision_owner_role": "service_parts_planner",
  "mode": "proposal_only"
}
~~~

An output should capture solver model/formulation version, package/engine version, status, feasible incumbent and bound if available, objective recomputed in original units, residual/violation list, decision quantities, input/vintage IDs, sensitivity notes, policy fallback, expiry, authorization context and constraint/model approval. Never label a merely feasible result as proven optimal. Avoid raw exception text in external APIs or secrets in logs. For large variable arrays, store encrypted artifact with checksum and return a scoped ID, not an unbounded JSON response. Attach plan hash to approval; changes invalidate previous approval. Exact constraint feasibility checks should not depend on an assistant's generated text.

## 3. Four deployment designs

### A. Nightly production and procurement planning

1. ERP/MES/WMS extracts (SQL or Spark) and approved planning master data land in data platform; retain versions.
2. Inbound contract quality check and feature/forecast refresh (Volume 06). Gate stale or invalid snapshot.
3. CPU container for the correct scope: LP/MILP/CP-SAT, small scenarios. Configure time limit, memory, concurrency, retry semantics, model version and objective policy. Partition only if cross-site coupling/cash constraints are respected; if shared constraints matter, solve globally or use validated decomposition such as Benders/Lagrangian methods (future work).
4. Independently validate plan in original data units, run reference baseline and compare risk/cost/service. Register proposal, solver status, objective, bound, validation and audit. Planner confirms current availability, approves alternative or requests re-solve.
5. Authorized ERP connector posts approved proposal using idempotency key; compare document ID and receipt; monitor planned vs executed and outcomes.

Databricks Jobs, AWS Batch, Azure compute, a VM or ordinary scheduler could run this (architecture guidance, no cloud deployment tested). Use a local CPU for the labs; GPUs/LLMs not generally required for standard MILP/CP-SAT. Select managed solver/vendor or internal package after empirical benchmark, data/security review, license cost and support assessment. Training/forecasts have their own independent model registry; solver & constraint definitions are versioned artifacts, not learned neural weights.

### B. Dynamic scheduling and event-driven exceptions

Current released work, labor, machines, maintenance and downstream capacity are hard inputs. Process receipt/cancellation/outage via Kafka/Flink or a durable event bus. Event-driven replan under a strict latency budget only for meaningful changes. Freeze work already started and locked customer commitments. Use current feasible plan as warm start where supported; penalize unnecessary disruption with approved units/costs. Run bounded solver search and show feasible incumbent + gap if accepted by reviewed policy. If no feasible incumbent, keep last plan only after new facts revalidate it; otherwise stop automation and notify planner. No fantasy output from a language model.

### C. Vehicle and warehouse operations

Routing service consumes validated capacities, real approved distance/time matrix and time windows. For real routing include traffic, depot loading/start/end, time-zone, legal driving/rest, accessibility, qualifications and restricted areas verified by operational owners. Validate stop coverage, route consistency, travel and time-window feasibility, and handoff to authorized dispatch. Do not publish raw addresses or personal movements. Warehouse queueing simulation helps decide inspection/cell count; ROS-style autonomy is a different layer (Volume 09) with independently validated motion/safety controls. Solver should not directly command robot movement.

### D. Receding-horizon facility decision support

IoT/sensors → bounded state and physics checks → updated forecast → MPC optimizer → proposed bounded setpoints in offline simulator or qualified control review. Production-control architecture requires independent safety-rated interlocks, qualified engineering approval, tested fail-safe behavior, validated plant model, authenticated interfaces and regulatory review. The handbook's model is an offline energy-buffer teaching example, not an actuator interface or production-certified controller.

## 4. Evidence, reliability and business case

Measure **solution quality** (feasibility, objective, incumbent, bound/gap, runtime), **decision performance** (actual lateness, service, utilization, cost, overrides and plan churn) and **economic/operational value** (causally attributable benefit, integration costs, support). Infeasible proposals are not savings. Gap and feasibility are different from forecast uncertainty, and neither establishes business ROI.

| Evidence | Minimum example |
|---|---|
| Baseline | current valid dispatch rule / incumbent / approved vendor |
| As-of policy validation | choose targets/penalty weights on past validation windows only; new actuals after maturity |
| Scenario evaluation | same fresh scenarios or historical block for every policy, stress extremes and dependence |
| Hard constraint checks | independently re-evaluate all unit/role/capacity/rest, MOQ/time-window constraints |
| Solve status | optimal vs feasible vs no feasible incumbent; bound/gap, time budget |
| Sensitivity | varying demand, costs, lead time, outage, capacity and risk preferences; record changed decisions |
| Scale test | representative number of SKUs/jobs/routes/scenarios; p50/p95 job runtime, memory and deadlines |
| Operational trial | shadow then limited authorized pilot; matched/controlled comparison |
| Governance | approved scope, provenance, overrides, access, audit, rollback/degraded mode |

For a planning optimization pilot, consider illustrative targets agreed with owner (not measured lab SLOs): every released plan passes hard constraints (zero violations); produce reviewed proposal by planning deadline, report solver budget/bound; stale source within defined allowed vintage triggers blocked state; planner override tracked by reason; measure fill/lateness and cost against a strong existing baseline with confidence intervals. Different urgency for monthly S&OP vs dispatch. Never require fast throughput at cost of feasibility.

Example finance worksheet (hypothetical): contribution $/unit not sales revenue, avoid double counting.
- Annual margin improvement attributed to better allocation: $100k.
- Annual lower overtime or expedite spend attributable to scheduling: $40k.
- Annual incremental platform/support/review cost: $35k.
- One-time build/integration/testing $80k.
Annual operating benefit = 100+40−35=$105k; first-year net=$25k. Simple first-year ROI relative to initial cost =25/80=31.25%. Discounted net present value = −I + Σ_(t=1..T) CF_t/(1+r)^t, with initial cost I dollars, period net cash flow CF_t dollars, period discount r dimensionless and horizon T periods. For one year $105k net, $80k setup and r=.10, NPV ≈ $15.45k. These assumptions illustrate calculation only; use finance-approved cash flows and realized effects with uncertainty. Include transaction costs, model upkeep, license and systems integration, review staff, changes in demand, spoilage/holding, phased adoption and potential new failure modes. Avoid counting the same lost margin and revenue twice. No handbook benchmark is company savings.

Build/buy/partner scorecard: benchmark same approved input snapshots and constraints, reproducible objective, feasibility, solve gap/time, scale, integration, data residency, access controls, exportable plan/constraints/audit, TCO, support, changeability and vendor exit. A mature commercial planning product is frequently the cheapest way to achieve outcome; don't build everything because the team likes Python. Teach juniors to write constraints together with planners, test impossible cases, review their own mathematical assumptions and communicate uncertainty rather than saying “the algorithm says.”

## 5. Failure modes and how to recover

| Symptom | Investigate | Response |
|---|---|---|
| Infeasible model | impossible demand, contradictory capacity, skills/maintenance, missing supply, wrong units | identify violated requirements with a diagnostic model or solver-supported infeasibility certificate/IIS; ask owner. Never silently relax hard constraints. |
| Unbounded model | missing resource/variable bound, wrong objective sign, negative-cost cycle | inspect variable and constraints; no order release |
| Timeout, high gap | huge formulation, weak big-M, symmetry, unnecessary horizon/scenarios, sparse data | valid bounds/scaling, tight formulation, warm-start or decomposition, allocate time budget; reviewed acceptance only for independently feasible incumbent |
| Fractions in unit/Boolean decision | LP relaxation mistaken for final, tolerance | validate integer variables, round only within tolerance, recheck |
| Schedule overlap | duration/timezone/calendar units, machine no-overlap, precedence | audit real schedule, stop release, fix data/model |
| Required service lost despite nice cost | objective penalty insufficient or service belongs as hard constraint | review decision owner's approved minimum; calibrate objectives on validation |
| Robust plan performs poorly | extreme sample/path misspecification, cross-product correlation, set too narrow/wide | larger representative scenarios and validation stress, calibrated risk selection |
| Cost objective jumps across runs | duplicate inputs, currency, model/version, solver nondeterminism/tie-break | compare snapshots, deterministic seeds and leader version; version tolerance/tie policy |
| Queue estimates far from observations | service distribution, nonstationarity, blocking, rework, warmup | instrument, fit distributions, use simulation and independent validation |
| Optimizer uses yesterday's capacity | snapshot expired or delayed events | freeze and revalidate last proposal against current inputs; planner escalation |
| ERP rejects or repeats command | concurrency, expired approval, retry duplication | idempotent submission, transaction/reconciliation, no blind retry |
| Unsafe physical request | unknown state, model mismatch or missing independent controls | do not actuate; route through qualified and validated safety process |

An IIS (irreducible infeasible subsystem) is a diagnostic subset of inconsistent constraints supported by some engines; it is not a unique root cause or permission to remove a constraint. A relaxed exploratory diagnosis can attach labeled slack only to approved soft business targets and report which changes would make model feasible. Production constraints remain enforced.

## 6. Exercises and worked answers

1. **LP versus MILP.** Why not round A=17.1429, B=28.5714 to nearest lots? Rounding to A=16 and B=30 uses fabrication 488h >480; rounding down both happens feasible but yields $248k. Exact integer model yields $272k. Test with model.audit.
2. **Shadow price.** With LP assembly marginal −71.43 $/h minimizing negative margin, how much benefit might another hour bring? Local modeled maximum margin increase about $71.43, not guaranteed for indivisible lots or beyond valid range. Re-solve changed capacity.
3. **Infeasible.** Procurement budget drops to $10 while 120 units and two sources required. Call sourcing.solve(budget=10); expect RuntimeError rather than order. Ask planner whether scope, funding or demand can be changed legitimately.
4. **Job scheduling.** Insert weld maintenance [7,9). An operation weld from 6 to 11 spans outage. Independent check rejects; CP-SAT no-overlap models outage as fixed interval. Try deleting a schedule row and observe rejection.
5. **Network vs routing.** Shipping 30 units on lane cost $4/unit yields $120; no truck route or time computed. Need routing or additional vehicle constraints for actual dispatch.
6. **Risk versus optimization.** A late probability .34 on 20 units yields expected late6.8 but one shipment might be entirely late. Model correlated scenarios for tail, not independent draws merely because expectation is linear.
7. **Inventory.** Order q=7 of SKU with lot size5: invalid even if budget fits. Call inventory.evaluate with incompatible quantities and confirm rejection. If demand is three months, sum joint paths, not separate P90s. For zero demand all fill rate denominator zero -> undefined, not 100%.
8. **CVaR.** Given four equally likely costs [0,38,76,114], tail mass .375×4=1.5; CVaR_.625 = (114+.5×76)/1.5 ≈101.33 dollars. Compare worst114 vs mean57. A model optimizing small-sample tail can fail on held-out costs.
9. **Queueing.** 9 arrivals/hour with one server processing 6/hour is unstable. With two, ρ=.75, Wq≈12.86min under M/M/c. Bursty data has different waits; use paired SimPy replications rather than rely on mean rates.
10. **Maintenance.** p=.8, loss=$25k, cost=$3k → break-even effect = 3000/(.8×25000)=.15, dimensionless. Estimated p alone doesn't tell prevention effect. Required safety maintenance is excluded from optional selection.
11. **MPC.** In toy buffer with E=2,u≤8,e=.9 and next demand100kWh, max E_next=2+7.2−100 negative, so no feasible plan. Run mpc.plan(2,[100],[.1]); expect explicit failure. Physical controller safety independent.
12. **System architecture.** If forecast generated with model v1 and input snapshot superseded after warehouse outage, approval hash invalidates. Rebuild snapshot, re-solve/revalidate, require new approval. Do not submit previous purchase/dispatch plan merely because previous solve was optimal.

## 7. Further expansions

Advanced formulations not implemented in this release: multiechelon inventory with variable lead time/backorders, stochastic program decomposition, distributionally robust chance constraints, flexible job-shop with changeovers, large vehicle routing with live traffic, integer network flows with fleet fixed costs, fairness-constrained multi-week shift rosters, mixed-integer MPC with real physics, nonlinear optimization (NLP), approximate dynamic programming/reinforcement learning for sequential decisions, full simulation optimization, IIS workflow or commercial-scale benchmark. These are valuable extensions but should be executed and validated before marking coverage as complete.

Return to [Volume 07](README.md), [benchmark evidence](../../reports/volume-07-validation.md), [roadmap](../../ROADMAP.md), [glossary](../../GLOSSARY.md) and [troubleshooting](../../TROUBLESHOOTING.md).
