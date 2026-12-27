# Supplier delivery delay — Random Forest

**Decision:** At purchase-order release, should procurement review alternate
sourcing or expediting? The output is a probability, never an automatic
order change.

![Workflow](architecture.svg)

## Data and assumptions

Each artificial PO contains release_day (days), supplier ID (audit only),
historical late rate (0–1), capacity utilization (0–1), open orders (count),
lead days and lot size (units). The target is late=1, generated from a
congestion mechanism. Real labels compare receipt vs contract promise with
rules for partial shipments, cancellations and date revisions. Historical
supplier metrics must use only receipts that were known at release. The
generator simulates independent snapshots, not actual vendor histories; use
a 45-day maturity purge and test on unseen suppliers separately if required.

## Method and code

A forest trains randomized trees on bootstrap samples. At each node,
a split minimizes impurity, e.g. Gini=1-Σp_c², where p_c is the class
proportion. A node with 20% late and 80% on-time has Gini=.32. Average
leaf probabilities over trees. An inner time split of the training period compares minimum leaf sizes 8, 18 and 36 by average precision; the test cannot choose the winner. Minimum leaf size limits tiny groups;
compare logistic and training prior. See [run.py](run.py) for the complete
generator and model; [shared code](../common.py) does calibration and
policy evaluation. Start with 120 trees and inspect stability; more trees
cost latency and memory. Logistic or historical rate is simpler; survival
analysis models time to delivery and open orders, while XGBoost can model
nonlinear capacity interactions.

    python -m projects.structured_ml.supplier_delay.run

## Decision economics and deployment

Expediting costs $3,000; assume $25,000 avoidable disruption cost and 60%
effectiveness. Break-even risk=3000/(25000×.6)=20%. At p=.8, expected net
value is $9,000 under these assumptions. The validation policy may differ
from the theoretical threshold because scores and costs are uncertain.
A real buyer must check stock, lead-time alternatives, contracts, aggregate
capacity and supplier relationships; optimize multiple options with MILP.

Nightly ERP/PO extract → release-time feature table → calibrated model →
ranked procurement review queue → actual receipts and reviewed actions.
Log prediction and policy versions, missing fields, confidence and actual
intervention expense. Do not expose sensitive supplier terms across business
units. When the data feed is stale, fall back to delivery watchlists. Monitor
calibration by supplier family/region, actual delay cost, alert backlog and
changes in promise-date definition.

Exercise: change expedite cost to $15,000; at 60% effectiveness and $25,000
loss, only p=1 breaks even. A conservative policy may choose no expedite.
If random splitting makes the result look much better, check repeated
supplier records and as-of features rather than claiming a better model.
[Measured run](../../../reports/volume-01-02-validation.md).
