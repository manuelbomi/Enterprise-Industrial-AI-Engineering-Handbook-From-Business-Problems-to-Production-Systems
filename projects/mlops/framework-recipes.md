# Framework selection and integration recipes

**Status:** The three Python framework integrations and all Kubernetes/security CLI examples on this page are optional reference recipes, not executed in the local validation environment. They are not installed by the core requirements. Pin reviewed package and image versions in an isolated approved environment; verify API compatibility against vendor documentation (links checked or provided as references December 2026). No remote calls, CI runs or deployments are necessary for this handbook.

| Tool | What it does | Choose it when | Alternative / trade-off |
|---|---|---|---|
| MLflow | run tracking, artifact lineage, model registry | many experiments/teams, reproducible candidates | local JSON/SQLite for small work; managed registry when governance services already exist |
| Evidently | data/model quality reports | recurring cohort and drift analysis | SQL, custom fixed-bin/KS, Great Expectations contract checks |
| Prometheus / Grafana | scrape time-series metrics / dashboards | online service SLO and resource alerts | managed Azure Monitor/CloudWatch; warehouse for delayed outcome analysis |
| OpenTelemetry | standard trace, metric/log instrumentation | distributed feature/model service latency | structured logs for small batch jobs |
| Argo CD / Flux | desired state reconciliation | controlled Kubernetes release repository | managed deployment tools, signed edge update service |
| Argo Rollouts / KServe | progressive rollout / K8s inference | cluster-hosted traffic management | blue/green managed endpoints, batch artifact resolution |
| Syft / Grype / Trivy / Cosign | inventory, scan, signature/provenance | release supply chain and image verification | approved enterprise scanners/signing services |
| MLflow LLM evaluation, Ragas, promptfoo | text/RAG regression evaluation | approved golden/red-team suites with human checks | deterministic checks, custom task rubric; judge bias and data egress risk |

## MLflow experiment tracking and registry

Run the optional [local script](recipes/mlflow_local.py) with MLflow 3.x, scikit-learn and reviewed dependencies. It creates a temporary SQLite backend and local artifacts, logs seed, digest, validation threshold and holdout cost, then registers a candidate. The signature in MLflow describes model inputs/outputs, not an Ed25519 signature. No production champion alias is set. A real deployment resolves the requested alias to an immutable version, obtains artifact bytes from an authorized store, verifies signed digest and contract, checks external approval and uses the rollout mechanism. Never deserialize arbitrary external model flavors.

```bash
# Optional isolated environment, after review/installation from approved mirror:
export MLFLOW_ENABLE_TELEMETRY=false
python -m projects.mlops.recipes.mlflow_local
```

For team use: authenticated private tracking service, database for metadata, object storage for artifacts, versioning, encryption, backups, RBAC, retention, auditing. OSS MLflow and a managed registry differ in IAM and tenancy; test access across scopes. Example managed options: Databricks Unity Catalog models, Azure ML registry and SageMaker Model Registry. A tracking metadata system is not a serving authorization service. [MLflow registry documentation](https://mlflow.org/docs/latest/ml/model-registry/) and [tracking](https://mlflow.org/docs/latest/ml/tracking/).

## Prometheus, Grafana, OpenTelemetry and Evidently

[Observability example](recipes/observability.py) uses an isolated registry and in-memory tracing: no network exporter. The histogram is in seconds (not milliseconds). In an approved server integration, expose metrics only to the authenticated private scraper, authorize health endpoints separately, never log raw serial numbers or prompts. Restrict labels to a bounded set of site/model/result values; do not put request IDs in metric labels. Connect Grafana to Prometheus to plot latency, availability, saturation and model/version activity.

PromQL examples (adapt actual metric names, scope and thresholds):
```promql
histogram_quantile(0.95, sum by (le) (rate(advisory_latency_seconds_bucket[5m])))
sum(rate(advisory_requests_total{result="error"}[5m]))
  / sum(rate(advisory_requests_total[5m]))
```
No requests means insufficient evidence, not automatically 100% availability. Track counter resets and a minimum request rate. For a 99.9% SLO, burn rate = observed error ratio / .001; 1% errors means 10× burn. Use long and short windows and page on sustained burn.

[Optional Evidently report](recipes/evidently_local.py) compares synthetic feature distributions. The core lab uses stable explicit bins; default library-selected tests may differ by column type or sample size. Version configuration and interpret drift against domain changes and mature labels. The report is not a promotion gate on its own.

References: [Prometheus instrumentation](https://prometheus.io/docs/practices/instrumentation/), [Grafana](https://grafana.com/docs/grafana/latest/), [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/instrumentation/), [Evidently](https://docs.evidentlyai.com/).

## DevSecOps release pipeline (reference only)

1. Review exact commit and dependency lock with hashes; use isolated nonprivileged build and restricted egress. Run unit, integration, contract, leakage, parity, abuse and load tests.
2. Build image to immutable digest, generate SBOM with approved Syft or equivalent; scan using Grype/Trivy, using dated vulnerability DB and explicit exception owner/expiry. Do not insert secrets in image or SBOM.
3. Attest build provenance (source commit, builder identity, build materials), sign digest with organization-controlled KMS or verified keyless identity. Verify signer identity/issuer and digest in an independent release policy, not whatever public key is bundled with the artifact.
4. Record security, model, business and site approval. Mirror artifact to allowed environment. Admission policy enforces digest, signature, runtime restrictions and approved configuration; separate serving identity cannot mutate release.
5. Deploy shadow/canary, verify runtime contract and SLO, review matured outcomes and use explicit rollback. Observe and reconcile emergency rollback into GitOps source so it is not reverted automatically.

Example commands are illustrative placeholders, **not instructions to run now**. Replace the digest and paths with approved local artifacts; scanning/signing can contact update services or transparency logs depending on setup, so use approved offline mirrors/policies and never send private material:

```bash
syft oci-archive:approved-image.tar -o cyclonedx-json > sbom.json
grype sbom:sbom.json --fail-on high
# Verify against independently pinned organization key and exact approved digest:
cosign verify --key /approved/trust/release.pub registry.example/model@sha256:APPROVED_DIGEST
```

These checks do not prove correctness. Use [SLSA](https://slsa.dev/), [Sigstore Cosign](https://docs.sigstore.dev/cosign/), [Syft](https://github.com/anchore/syft), [Grype](https://github.com/anchore/grype) and organizational policy. Existing inactive repository CI example: [docs/ci-examples](../../docs/ci-examples/README.md). No workflow belongs in `.github/workflows/`.

## GitOps progressive delivery

KServe manages inference runtime; Argo CD reconciles declared resource state; Argo Rollouts can progress ReplicaSets and coordinate traffic/analysis. Integration depends on installed CRD, ingress/service mesh and controller versions. Avoid two controllers owning the same rollout. The conceptual desired state in [release manifest](recipes/release-plan.example.yaml) is a review record, **not** a Kubernetes CRD or runnable manifest. Pair with Volume 11 [cluster templates](../deployment/framework-recipes.md).

- Argo application points to restricted deployment repository and namespace; deny privileged workloads and unapproved images.
- Rollout controller exposes stable and candidate services, routes controlled traffic, evaluates pre-agreed analysis templates. Asset-stable cohorts require a suitable routing layer; simple weighted requests are not asset-stable.
- On failure abort candidate and align desired state. For an expired or revoked prior version, do not fall back automatically; abstain/manual policy.
- Use blue/green in disconnected plants with validated local update and rollback; use batch model pinning for monthly forecasts instead of unnecessary always-on infrastructure.
- Verify network policy, mTLS/workload identity, pod security, artifact mounting, resource limits, readiness, liveness, disruption budgets, capacity, rollback and audit under actual target versions. Never deploy to production from a teaching example.

References: [Argo CD](https://argo-cd.readthedocs.io/), [Argo Rollouts](https://argo-rollouts.readthedocs.io/), [KServe](https://kserve.github.io/website/).

[Return to Volume 12](README.md)
