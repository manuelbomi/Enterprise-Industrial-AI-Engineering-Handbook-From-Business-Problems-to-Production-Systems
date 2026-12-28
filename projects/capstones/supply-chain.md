# Capstone 4 — Enterprise supply-chain intelligence

**Decision:** Which purchase orders should procurement expedite or investigate? Ranking by probability alone ignores differing financial exposure, capacity and costs.

![Supply chain data and decision architecture](diagrams/supply_chain.svg)

## Executed system

Run python -m projects.capstones.supply_chain. [Source](supply_chain.py) creates independent chronological cohorts (800 train, 300 validation split 150 calibration/150 policy selection, 160 shifted test) with lead days, historic supplier load, criticality, intervention cost and avoidable loss available before decision; binary late label and intervention response draw are simulated, not features. Fit RF (70 trees); logistic probability map calibrated on first validation half, thresholds frozen on second. Report prior/raw/calibrated test on same population. Inspect Brier and cost, not just AUC. MILP selects at most 20 actions with $4,000 budget; reused Volume 07 named model audited independently. Compare no action, risk ranking under same limits and expected-benefit optimizer. Synthetic potential-outcome draw permits paired hypothetical cost, not real causal estimate. Ledger creates procurement review only.

## Math and business worksheet

Expected benefit_i = p_late_i × e_i × L_i − C_i, USD/order. Here p is calibrated probability, e=.6 hypothetical conditional success, L avoidable loss and C expedite expense. Example p=.5, e=.6, L=$2,000, C=$250 → $350. Maximize sum benefit×binary action, constrained by staffing and budget. High-probability low-impact order may rank below medium-risk critical part. The proxy classifier error cost ($100 FP/$600 FN) differs from policy's actual per-order cost; do not conflate. Estimate actual causal effect via approved experiment; avoid double-counting downstream losses. Compare logistic, XGBoost, survival/time-to-arrival, supplier scorecards and market procurement solutions.

## Deploy and operate

Authorized ERP commitments → timestamped order, promise-date revision, quantity, receipt, availability contracts → daily risk → constrained optimizer → analyst → approved procurement system. Avoid historical leakage from revised promises. Use batch for routine planning or stream disruptions. Score not permission to penalize supplier or override terms. Audit exact policy/version, scope, budget and feasible constraints. If stale supplier data or infeasible solution, no new recommendation; planner fallback, never relax hard constraints silently. Illustrative SLO: before shift, 100% capacity/budget adherence, input freshness and intervention outcomes. Monitor drift, cohort calibration, actual OTIF and cost.

## Practice

Invalid probabilities/negative costs must reject. Add per-supplier and site staff capacity; compare sourcing/MILP in Volume 07. Validate intervention effectiveness rather than assuming .6, measure label delay and operational acceptance.

[Evidence](../../reports/volume-14-validation.md) | [Structured ML](../structured_ml/README.md) | [Return](README.md).
