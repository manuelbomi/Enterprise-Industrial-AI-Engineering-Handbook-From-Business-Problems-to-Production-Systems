# Capstone 3 — Aftermarket demand and inventory optimization

**Decision:** Which spare parts should a planner replenish within financial, storage and lot constraints? Excess stock ties up cash; shortage loses service and may extend downtime. Never equate a forecast with an order.

![Inventory data and decision architecture](diagrams/inventory.svg)

## Executed system

Run python -m projects.capstones.inventory. [Source](inventory.py) reuses Volume 06 ERP panel (five segments, 96 months/SKU; three selected dense/seasonal/lumpy), seed 1421. Unconstrained demand is observed in simulation; real sales can be censored. Compare naïve, mean, seasonal naïve, SES, Croston, SBA, TSB using validation origins 48/54/60/66; select lowest sum absolute error. Holdout 84/90 nonoverlapping 3-month targets; only data before origin enter forecast. SES nonconvergence triggers logged mean fallback. Point comparison is separate from the empirical scenario model used by optimization.

Actual optimized plan uses dense/seasonal residual blocks and lumpy recency-weighted occurrence/size. Separate SKU streams do not model cross-SKU correlation. Sum 24 paths per origin over 3 months. Deterministic trailing-mean and stochastic plans share Volume 07 MILP, lots [5,5,2], costs [9,11,14] USD, $1,900 budget and 240 slots. Beginning stock from prior history. Compare frozen orders on realized demand without reoptimization. Ledger contains purchase proposals, not ERP writes.

## Mathematics and economic worksheet

Absolute error sum |forecast−actual| in units. For forecasts 8,10 and actuals 5,12, absolute total=5, MAE=2.5. WAPE=absolute total/actual total, undefined for all zeros. Croston updates size/interarrival, TSB decays probability on zero; not a distribution.

Decision q_i integer multiple of lot L_i. For scenario demand d_i, stock s_i, leftover=max(s_i+q_i−d_i,0), shortage=max(d_i−s_i−q_i,0). Minimize procurement+sample-average holding/shortage cost under budget and storage. Example $9/item, five-lot $45; stock 2, order 5, demand 9 → shortage 2. Audit feasibility independently. Single protection bucket assumes all orders available before demand, not receipt timing or multiechelon. Two realized buckets aren't statistically reliable evidence; preserve negative outcome.

Business worksheet: service fill, stockout cost, carrying cost and released working capital separately. Avoid double-counting purchase expense and inventory balance; optimizer cost is proxy. Establish actual critical parts, lead times, min orders, capacity and obsolescence with finance/planners.

## Deployment and failures

ERP contract → governed gold history → rolling forecast+scenario → MILP → feasible proposal → planner → authorized ERP transaction. Prefer batch planning, pin snapshot/policy/version. Compare TFT/DeepAR/N-HiTS on large panels and vendor inventory solutions; Volume 06 executes neural models separately, not here. For variable lead/correlated demand use joint scenarios and sequential stock simulation. Reject duplicate/missing histories, future leakage, report fallback and infeasible solver status. SLO: complete before planning cutoff, 100% lot/budget/storage compliance, fill by SKU class. Manual planner fallback; no autonomous PO.

## Practice

Change budget in a copy; test invalid non-lot quantity. Compare service/tail cost against robust/CVaR. Add demand-censoring and actual receipt-based backtest before field use; track actual cash release separately.

[Evidence](../../reports/volume-14-validation.md) | [Forecasting](../forecasting/README.md) | [Optimization](../optimization/README.md) | [Return](README.md).
