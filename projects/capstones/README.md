# Volume 14 — Seven integrated industrial AI capstones

You know how to train a model. Now imagine the plant manager asks, "How does that prediction get to a maintenance planner, and what happens when the camera, data feed or model breaks?" This volume connects earlier chapters into seven vertical slices: one business decision, data contract, model or optimization policy, evaluated result, and a durable mock review queue.

**These are independently runnable CPU-first synthetic reference systems, not certified industrial products.** Each default program executes its declared algorithms and writes temporary local SQLite advisory records. No actual purchase order, work order, machine reject, robot motion or cloud service is invoked. System designs describe optional enterprise integrations; they do not claim live Kafka, cloud, ROS middleware, MLflow, Kubernetes or site deployment.

| Capstone | Default executed vertical slice | Full guide |
|---|---|---|
| 1. Predictive maintenance | durable synthetic signal-window inbox → FFT/wavelets → XGBoost/LSTM → validated policy → maintenance review | [Maintenance](maintenance.md) |
| 2. Manufacturing quality | synthetic image + sensor → OpenCV features / PyTorch CNN → validated threshold → quality review | [Quality](quality.md) |
| 3. Aftermarket inventory | ERP-style monthly demand → statistical comparison + empirical scenario paths → MILP → purchase proposal | [Inventory](inventory.md) |
| 4. Supply chain | PO cohorts → Random Forest + held-out calibration → constrained expedite policy → procurement review | [Supply chain](supply-chain.md) |
| 5. Equipment lifecycle | warranty CatBoost + resale LightGBM → scoped cited retrieval → analyst review | [Lifecycle](lifecycle.md) |
| 6. Warehouse autonomy | discrete fleet allocation/reservations, paired EKF benchmark, occupancy and route supervisor → exception review | [Warehouse](warehouse.md) |
| 7. Enterprise AI platform | actual contract validation and durable stream/replay → signed logistic artifact → scoped inference → monitoring and rollback | [Platform](platform.md) |

Each project has a dedicated SVG, explanatory code, local evidence, baseline/comparison, failure checks, deployment guidance, and business worksheet. [Shared architecture and acceptance](integration-guide.md) defines security, contracts, audit, SLOs, handover and framework alternatives.

## Quick start

From repository root use Python 3.12 in an isolated environment. Install from an approved package source; requirements are compatibility ranges, not a reviewed production lock. For PyTorch select the approved CPU wheel when a GPU is unnecessary. No model weights are downloaded by programs.

```bash
python -m venv .venv-capstones
source .venv-capstones/bin/activate
python -m pip install -r requirements-capstones.txt
python -m projects.capstones.maintenance
python -m projects.capstones.quality
python -m projects.capstones.inventory
python -m projects.capstones.supply_chain
python -m projects.capstones.lifecycle
python -m projects.capstones.warehouse
python -m projects.capstones.platform
# All seven with JSON evidence:
python -m projects.capstones.run_all --output-dir /tmp/capstone-results
python -m pytest -q tests/test_capstones.py
```

Windows PowerShell: activate using .venv-capstones\Scripts\Activate.ps1 and choose a local output directory. Each module runs independently without outputs from another capstone; shared implementation imports earlier volumes. [Validation and raw evidence](../../reports/volume-14-validation.md) describes exact versions, results and limitations.

## Data-to-decision contract

The [common module](common.py) implements a bounded scoped advisory ledger: scope, event ID and kind together form an immutable idempotency key. Identical content retries deduplicate; conflict is rejected. Model/policy label and payload are recorded; state is always PENDING_HUMAN_REVIEW. There is no API to execute a business or physical action. The maintenance packet inbox stores acquisition/window-end and availability time, so a late packet cannot enter an as-of prediction. The platform uses prior Volume 10 validated transactional stream and Volume 12 signed version/generation-guarded registry.

Real production still needs authenticated identities, approved egress, independent authorized human review and site authority, durable cross-service audit and external transactions, qualified independent safety protections and monitored fallback. See [Volume 12](../mlops/README.md) and [Volume 13](../principal_engineering/README.md).

## How to work through the projects

1. Understand the decision and compare current process or simple rule.
2. Run the module and inspect raw results, including negative findings.
3. Trace feature availability and validation vs holdout boundaries.
4. Read the architecture and failure scenarios; run tests.
5. Swap one component under the same frozen evaluation.
6. Calculate intervention economics with approved representative data; no synthetic result is a personal or company achievement.
7. Independently approve site-specific security, reliability and safety before deployment.

[Return to expanded volumes](../../EXPANDED_VOLUMES.md).
