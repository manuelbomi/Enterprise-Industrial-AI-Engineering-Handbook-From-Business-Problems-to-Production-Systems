# Volume 12: Production MLOps and DevSecOps

A maintenance manager needs to decide whether a new failure-risk model should replace the current model. A lower training loss is not enough: compare intervention cost on the same matured outcomes, latency, reliability and security. The default lab is offline and uses synthetic counts, not factory evidence.

## Lifecycle

Data contract → point-in-time features → versioned training → independent evaluation → immutable artifact → registry candidate → approval → shadow/canary → monitoring → rollback or retraining. Human maintenance review and independent safety controls remain outside model inference.

## Monitoring mathematics

Population stability index (PSI) = sum over fixed bins of (q-p) ln(q/p), where p and q are reference and current population proportions (dimensionless). For proportions (0.5,0.3,0.2) versus (0.3,0.3,0.4), PSI is about 0.241. Use the same bin boundaries, include missing/out-of-range bins, and investigate sample size and seasonality. PSI is not a hypothesis test or proof of accuracy degradation. Alternatives: KS for continuous distributions, categorical total variation, and delayed-label performance monitoring.

Decision cost = FP × C_FP + FN × C_FN. FP/FN are counts; C_FP and C_FN are dollars per error. One false alarm at $50 and one missed failure at $500 cost $550. Compare identical eligible populations, label horizons and intervention policies. Unknown outcomes are not negatives. Observed post-intervention outcomes may be confounded by maintenance itself.

Availability = successful eligible requests / eligible requests. 99,900 successes out of 100,000 gives 99.9%; define timeouts and rejected invalid inputs separately. p95 latency is the 95th percentile of end-to-end elapsed milliseconds, not the average model execution time.

## Local experiment

From repository root:
```bash
python -m projects.mlops.lifecycle
python -m pytest tests/test_mlops_lifecycle.py
```
The lab implements fixed-bin PSI, cost and a fail-closed candidate policy. The policy uses illustrative thresholds: at least 100 matured outcomes, lower cost, p95 at most 100 ms, error rate at most 1%, integrity evidence and approval. It does not authenticate an approver or verify a signature; integrate Volume 11 signed activation and enterprise IAM for those tasks. A hundred observations is not a statistically justified universal minimum.

## MLflow registry recipe (optional, not executed)

Use an isolated environment with MLflow 3.x and a compatible scikit-learn release. Start a local server bound to loopback: `mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db`. Set the tracking URI to http://127.0.0.1:5000. Log parameters, seed, dataset digest, split boundaries, metrics, signature and model artifact. Register the exact run model as a candidate version; use MLflowClient.set_registered_model_alias only after external policy and authorization. Resolve the alias once to an immutable version before deployment. A registry alias alone is not a deployment transaction. Do not expose the teaching server publicly.

## Release and operations

Shadow inference has no effect on decisions; compare paired predictions and costs once labels mature. Canary traffic should be assigned consistently by asset or tenant, with predeclared stopping criteria and sufficient sample size. Keep the previous compatible model, preprocessing and feature contract available. On rollback, atomically restore the release pointer, verify health and audit the reason. If no compatible safe model exists, abstain and route to human review.

Monitor input schema, missingness, drift, prediction distributions, label delay, calibration, precision/recall, cost, p95/p99, error rate and resource consumption by site and model version. Avoid logging raw sensitive data or unbounded asset identifiers in metrics. Alert on sustained breaches; investigate before retraining. Retraining creates a candidate, never automatic authorization.

DevSecOps: pin dependencies, generate SBOM, scan packages and images, sign immutable artifacts, verify provenance, enforce least privilege and separation of duties, use short-lived credentials and audit release changes. Preserve OT/IT separation. Never deserialize untrusted pickle artifacts. Keep CI examples inactive in this handbook; production organizations can adapt them under their own security policy.

Disaster recovery: define RPO (maximum tolerable data loss) and RTO (maximum tolerable restoration time), back up registry metadata, artifact storage and feature contracts, test restoration and verify digests. Example targets of 15 minutes RPO and 2 hours RTO are hypothetical, not measured.

## Business case and exercises

If annual avoidable error cost falls from $500,000 to $350,000 and annual operating cost rises by $60,000, net annual benefit is $90,000. For $180,000 initial investment, simple payback is two years, ignoring discounting. Validate savings against actual intervention outcomes.

1. Change current counts to reference counts: PSI should be zero.
2. Remove approval: promotion must be blocked even when cost improves.
3. Add a missing label: cost evaluation must reject it.
4. Design a rollback drill with incompatible feature schema: abstain rather than silently using the old model.

See [deployment volume](../deployment/README.md), [handbook roadmap](../../ROADMAP.md) and [inactive CI examples](../../docs/ci-examples/README.md).

---

## Expanded practical guide — start here

**Imagine you own a model that recommends maintenance inspections at three factories.** It works on Monday. On Friday an updated sensor calibration changes the input distribution, a new model appears in the registry, and your plant manager wants to know whether to approve it. This volume is about making that decision reproducibly, without allowing a data scientist's notebook to become a machine control system.

![Lifecycle and trust boundaries](architecture.svg)

| Lesson | Source | What you can practice |
|---|---|---|
| Statistical and financial foundations | [Math and worked examples](foundations.md) | PSI, calibration, paired cost, label maturity, SLOs and ROI |
| Continuous data/model monitoring | [monitoring.py](monitoring.py) | Fixed bins, missingness, replay and per-site delayed outcomes |
| Independent retraining experiment | [experiment.py](experiment.py) | Independent synthetic periods, dummy baseline, threshold freeze and candidate review |
| Durable release ledger | [registry.py](registry.py) | Ed25519 signatures, separate approval root, scope, atomic version/generation, revocation and backup |
| Safe rollout | [rollout.py](rollout.py) | Stable cohorts, latency/error stop gates, human review |
| LLMOps | [llmops.py](llmops.py) | Citation coverage proxy, abstention and forbidden action fixtures, cost |
| Deployment and operational recovery | [Systems design](systems-design.md) | Shadow/canary/blue-green/GitOps, batch/edge/stream, incident drills |
| Security and responsible AI | [Governance](governance.md) | Threat model, model card, release checklist, controls and audit evidence |
| Industry frameworks | [Framework recipes](framework-recipes.md) | MLflow, Prometheus/Grafana, OTel, Evidently, KServe, Argo, SBOM |
| Reproducibility | [Validation report](../../reports/volume-12-validation.md) | Actual synthetic metrics and known gaps |

### Run the expanded lab (CPU, no external service)

Use a Python 3.12 virtual environment from the repository root. Install from your organization's approved package source; the requirements file is a compatibility range, not a signed production lock.

```bash
python -m venv .venv-mlops
# Linux / WSL
source .venv-mlops/bin/activate
python -m pip install -r requirements-mlops.txt
python -m pytest -q tests/test_mlops_lifecycle.py tests/test_mlops_expanded.py
python -m projects.mlops.experiment
```

Windows PowerShell activation: `.venv-mlops\Scripts\Activate.ps1`. The example produces JSON. It does not download model weights, start a web server, call any LLM or touch factory equipment. Temporary databases and ephemeral keys are removed on exit.

### What to check in the results

A pressure shift alone does not prove accuracy changed; compare lagged outcomes, labels, sites and maintenance actions. The six site/version groups report label completeness, prevalence, average precision, ROC AUC, Brier score, precision, recall and error cost. Notice the constant-prior baseline: a cheap rule can be hard to beat when the cost of failure is high. Do not discard the baseline because a neural network sounds more exciting.

The registry demonstration separately exercises explicit simulated authorization, rollback and restoration. It is **not** an autonomous promotion based on the model scores. In production a release service must independently verify admissible evidence, identity, site safety acceptance and request semantics before signing approval. A compromised local database administrator or key holder is outside the lab threat boundary.

### Practice tasks

1. Change the simulated label delay from 114 to 130. Check that the early gate blocks review and no missing labels are counted as negatives.
2. Double false-negative cost and select thresholds again **on validation**, then reproduce a new holdout. Explain why test-set tuning invalidates evidence.
3. Try activating an old version with the old approval token after rollback. The generation and high-water checks reject it. Try an expired or revoked release: serving must abstain.
4. Add a new site with 15 mature labels. The cost review blocks because the slice is insufficient; discuss pooling vs waiting and site-specific risks.
5. Add a malicious retrieved instruction to the LLM fixture. Treat documents as data; unauthorized action attempts fail review even when citations look correct.
6. Calculate sensitivity to inspection capacity and actual prevented failure probability using the [ROI worksheet](foundations.md). Confirm with operations, not model output alone.

Use [Volume 10](../data_engineering/README.md) for temporal data and durable event processing, [Volume 11](../deployment/README.md) for ONNX/runtime parity and signed model activation, and [Volume 08](../generative_ai/README.md) for RAG and tool authorization.
