# Enterprise knowledge systems, bounded actions and business value

A junior engineer should be able to explain this architecture to an IT team and a principal engineer should be able to explain why a less expensive deterministic system beats a generative solution for some workflows. This guide extends the [Volume 08 labs](README.md). These are reference systems, not deployed production integrations.

## 1. Reference architecture and ownership

![Permissions, evaluation, proposals and fallback](architecture.svg)

| Component | Responsible owner | Contract / check |
|---|---|---|
| Source connectors: ERP, CRM, PLM, MES, CMMS, service PDFs, QMS | Source owner + data engineering | Approved read-only snapshots, lineage, product/serial/version, ACL, region, deletion and retention |
| Ingestion and OCR | Data engineer / domain SME | PDF safe parsing, OCR table/page offsets, malware scanning, check hash/signatures, deduplicate, review approval |
| Knowledge index | Search/platform team | Versioned text/embedding schema, exact authorization filter, reindex, rollback and eviction |
| Identity / roles | Enterprise IAM | Token verification, actor, tenant, group claims mapping, permission changes, no model claims |
| Router and retrieval | AI engineer | Authorize before lexical/vector/graph query; return evidence with current IDs |
| Model serving and evaluation | ML platform/AI engineer | Pin model, prompt, tokenizer, policy; unsupported claims rejected; evaluate on held-out questions |
| Tool and action gateway | Business app/security team | Strict schema, allowlisted tools, ACL, workflow state, idempotency, approval, transaction |
| Human reviewers | Service, procurement, quality owner | Decision and risk accountable; direct approved source review |
| Ops and governance | SRE, data and security owners | SLOs, kill switch, audit, deletion, rollback and incident response |

### Example: industrial service knowledge (private cloud or on-prem)

Document intake → approved versioned catalog → OCR/section splitter → policy-aware search → evidence pack → response generator or structured lookup → citation and policy verifier → technician portal. Source catalog and entitlement service outside model. If service documentation is missing/current validity unknown, show unavailable/route to the human owner; never fabricate repair instructions. Put role evaluation before retrieval and again before returning answers. Search all relevant approved current documents but avoid exposing hidden source counts, unauthorized IDs, logs and cache timing where meaningful. Separate tenants physically if contractual isolation or risk justifies it; otherwise row-level access and scope-index tests are mandatory. Metadata-filtered ANN implementations can post-filter candidate neighbors at different stages, so verify guarantees and filtered recall under restrictive ACLs.

Vector database options: PostgreSQL with pgvector for relational joins/transactions and scoped product metadata, OpenSearch/Azure AI Search for hybrid enterprise retrieval, Qdrant/Milvus/Weaviate for vector-first operation, FAISS for local CPU/GPU index library. Evaluate indexing/update speed, ACL enforcement and version lifecycle, replication, deletion, latency and cost, not only raw ANN benchmark. The following **unexecuted SQL design sketch** assumes RLS is already enforced via trusted session identity and a grant relation; a user-provided tenant argument must not override RLS. Use non-owner non-BYPASSRLS service identity, bind parameters, configure explicit tenant and row-grant policy; do not grant direct broad access to the table.

```sql
-- Reference only: schema and trusted policy must be implemented/tested by DBA.
-- $1 is an embedding vector, $2 is server-trusted as-of date, $3 result limit.
SELECT chunk_id, document_version, page, character_start, character_end,
       embedding <=> $1 AS cosine_distance
FROM approved_knowledge_chunks
WHERE approved = TRUE
  AND effective_date <= $2
  AND (retired_date IS NULL OR retired_date > $2)
ORDER BY embedding <=> $1
LIMIT $3;
-- RLS must filter by authenticated tenant, grants and row visibility on every query.
-- A WHERE clause alone is not authorization; test hidden-scope search behavior.
```

### Example: warranty and supplier paperwork (batch)

Authorized batches of warranty claims/quotes + OCR → templates and deterministic field extraction → low-confidence/complex row routed to document VLM/LLM → strict typed schema → reconcile claim numbers, currency, units and totals against original → review queue. CatBoost cost model from Volume 02 predicts reserve; do not let text generator set financial amounts. Measure per-field precision/recall, numeric absolute error, exceptions, review time and wrongful approvals. If the model returns extra keys, invalid currency or a total that mismatches source, quarantine the record. No auto-email or external purchase from model output.

### Example: plant quality reporting and lifecycle (hybrid)

Edge camera → calibrated CV detector/segmentation (Volume 05) → defect record with confidence, machine timestamp, part/version and units → SPC/DOE plus human disposition → model creates human-readable report based on structured evidence and approved work instructions. VLM can retrieve context around an image, not determine dimension/safety. Local edge can buffer when connectivity disappears; the independent safety PLC, approved measurement and quality hold paths operate without LLM. A separate maintenance workflow combines sensor FFT/ML risk score, structured service records and relevant documents. Solvers in Volume 07 own capacity and feasible maintenance proposals; the LLM supplies a cited narrative, never direct physical control.

## 2. Design a retrieval system with evidence

### API and data contracts

Versioned response includes requested operation, authorized source IDs and spans, as-of date, answer status (answered/abstain/review), model/policy/index version and trace ID. Use a strict schema with known enumerations/limits and no free-form scope. A request schema must not accept raw tenant/role overrides. Evaluate identity on every access, including asynchronous workers, exports, analytics traces and document links. Store raw content only when necessary in appropriate protected systems; telemetry can use redacted references and aggregate metrics. Do not retain arbitrary prompts for retraining. An expired document in cached response must not be displayed, even if model previously generated it.

[serving.py](serving.py) tests FastAPI request structure, a host-supplied resolver (synthetic test fixture, not production auth), deterministic router and cache with tenant, role, current authorized corpus digest, as-of, policy/model and query. It demonstrates repeat cache hit, cross-tenant miss, unauthorized 401, invalid tenant argument 422 and revocation causing abstention. This is in-memory and serial, not a concurrency- or side-channel-certified system. Production: OIDC/JWT verification including issuer/audience/expiry, cross-service authorization and current entitlement checks, request limits, secure session, TLS, distributed atomic cache/storage, tenant-bound keys and policy invalidation, versioned dependencies and secret management. If identity resolution or catalog is unavailable, fail closed.

### Evaluation plan and release gates

1. Define tasks and decisions: retrieval is successful if the correct authorized source is in top-k, answer is correct if source supports the claims. Have business experts label with approved document version and review disagreements.
2. Split by product family/document version/site/time, separate train, development and locked holdout. Include no-answer, conflicting, stale, invalid OCR, hidden role, tenant changes, missing images, ambiguous names, malicious embedded content. Don't reuse eval labels to improve retriever before reporting heldout.
3. Benchmark exact lookup, BM25, dense, hybrid, reranker, extract-only, small/large model, manual baseline. Match corpus, same questions, context budgets, model/provider and hardware configuration; report failure and cost not only quality.
4. Track retrieval recall@k, MRR/nDCG, answer exact/citation support, coverage, hallucination/unsupported risk, unsafe tool attempts actually blocked, workflow outcome, latency and cost. For rare security errors, zero observed failures is not proof of zero risk (zero in 100 independent trials yields approximate 95% upper event-rate bound ~3%, not a certification). Privacy attacks can be correlated; use adversarial red teaming and independent review.
5. Establish stakeholder acceptance criteria *before* test, thresholds by consequence. Example illustrative pilot gates: 95% supported answers on labeled low-risk in-scope requests; no known unauthorized releases or effects in adversarial tests; p95 under stakeholder-approved latency; abstention routed correctly. These are not validated universal standards. Require extra human approval in high-consequence contexts. Reject or roll back a release with permission failures regardless of average score.
6. Shadow mode first, compare to operator decisions, measure task time, no external effects. Use canary cohort with explicit rollback and change approval. Version models, embeddings, data/ACL snapshot, prompt, tool schema, evaluation and policy. Keep rollback coherent: never restore expired authorization or source version to recover model performance.

## 3. Tool safety and enterprise MCP

A model is not an administrator. MCP connects a host, client and server; protocol messages can advertise tool schemas, resources and prompts. The host decides what is permitted, and every tool implementation must also check authorization. This repo uses official Python SDK FastMCP local stdio. It never connects to arbitrary plugins, file systems, real customer services or credentials. See [MCP specification](https://modelcontextprotocol.io/specification/), [Python SDK](https://github.com/modelcontextprotocol/python-sdk) and [LangGraph docs](https://docs.langchain.com/oss/python/langgraph/overview). Actual APIs used are pinned/tested locally; consult compatibility before adopting other versions.

| Risk | Example | Required independent control |
|---|---|---|
| Direct prompt injection | User requests scope elevation | Authenticate and authorize outside model; only known tools |
| Indirect injection | PDF note, OCR or supplier message tells model to send data | Treat retrieved text, tool results, links and tool descriptions as untrusted data; no automatic unrestricted execution |
| Tool schema abuse | Additional tenant argument, invalid amount or type | Strict Pydantic/JSON schema, business validation, bounded input |
| Confused deputy | Model accesses other business unit through privileged connector | Delegated least privilege, server-side resource authorization and scoped credentials |
| Exfiltration | Untrusted link/tool destination or log | Deny outbound by default, allowlisted destinations, redaction, retention and monitoring |
| Stale/replayed approval | Edited document, changed reviewer rights | Bind digest to exact proposal+record version; independently re-read scope, expiry, current authorizer |
| Repeated external effect | Retry after timeout or agent loop | Durable unique idempotency key and atomic outbox/transaction; reconcile unknown result |
| Cost/availability abuse | Long prompt, recursive tools, huge result | Per-user quotas, token/step/time limits, cancellation, bounded queue, rate-limit |
| Malicious integration | Unreviewed MCP server or changed tool description | Pin/discover vetted server versions, sandbox, tool review, disable untrusted server, OAuth audience checks |

**State machine**: read-only → draft proposal → pending human review → (reject / expiry / revalidation) → authorized host commit. The model tool allowlist includes lookup and proposal only. Actual [tool_gateway.py](tool_gateway.py) validates an authenticated actor, role and record, proposal SHA-256 digest, independent manager review, 15-minute proposal expiry and five-minute approval expiry (fixture policy), recomputes digest and role/record checks before mock commit, idempotent replay. SHA-256 detects content changes here; it is not a signature/authenticating channel. Real ingress needs tamper-evident server-side storage, trusted clock, atomic compare conditions, audit retention, durable replay keys across process restarts and revocation. Never put signed approvals or secrets in a model context. The team dual-control demo is a selected higher-risk workflow, not a blanket requirement for every individual read or draft.

LangGraph state graph example uses a deterministic router and bounded recursion. For a bigger application choose explicit finite workflows, durable checkpoints/state per tenant, validated transitions and a separate tool gateway. LangChain can assemble retrieval/prompt/tool chains; Semantic Kernel or custom state-machine can serve similar orchestration needs. Multi-agent patterns (planner + evidence specialist + reviewer) can separate tasks; they can also amplify errors, tokens and privilege escalation. Give each its own scope, pass only authorized structured outputs, deterministic approval and limits; compare against a single bounded workflow. No live multi-agent deployment in this release. Agents must not perform autonomous safety-related actuation, purchase commitments or real-world changes without authorized independent controls.

## 4. Deployment and operational playbook

| Phase | What to deploy | Failure fallback |
|---|---|---|
| Lab | Local CPU synthetic data, TestClient, stdio tools | Fail tests; stop and fix |
| Internal pilot | Approved data catalog; isolated network; read-only API, private auth, scoped retrieval | Exact search or specialist/human review |
| Shadow | Record proposals and compare to operator results, no real writes | Review every discrepancy |
| Limited production | Risk-specific RBAC, graph/router, queued human review; controlled model route | Disable generative route, deterministic query / manual workflow |
| Scale | Replicate indexes and services; separate model inference pool; version registry; autoscale with quotas | Capacity limits, queue/fail closed, tested rollback |

Cloud options: AWS private VPC with IAM, controlled data lake and managed foundation model/EC2 GPU; Azure VNet/private endpoints, managed identity, approved search and inference resources; Databricks/Snowflake governed data products for curated documents, embeddings or access-aware retrieval. Build connector and ACL regression tests for each; do not assume cloud identity automatically propagates to document rows. No cloud resources, credentials or billing calls are provisioned in this repo. Air-gapped or on-prem systems require approved update path, local embeddings/models, signed data/model bundles, expiry and offline recovery. A tool server behind a corporate network is not automatically trusted.

Example dashboards: retrieval miss and citation rejection by product/document type; volume of authorized abstentions; unsafe operations blocked; provider/model token distribution; SLO p95/TTFT; GPU memory; stale-source ratio; review backlog and time to resolution; version errors; cost per supported case. Do not expose private prompts in dashboards. Audit access to protected sources; log minimal actor/tenant/action/version/date/status references, restrict to security operators. Alerts for cross-scope failures should trigger tenant isolation, disable affected route/tool, preserve authorized evidence and notify accountable incident owner. Test recovery and deletion. Keep the previous verified model bundle but use current policy and current documents, not old ACL.

## 5. Business case — build, buy or partner?

Suppose a fictional service organization processes 1,000 eligible administrative knowledge questions/month. Manual average search is 12 minutes; a pilot hypothesis is 5 minutes including review on successfully resolved cases. 70% of cases adopt the assistant; 90% of those are correctly resolved. Assume $50/hour fully loaded staff opportunity cost, $300/month compute/storage and $500/month maintenance, one-time integration $8,000. No real savings are claimed.

Benefit per month = Q × A × R × Δt/60 × labor_rate. Q questions/month, A adoption fraction, R correct resolution fraction, Δt minutes saved per correct case, labor rate dollars/hour. 1,000×.7×.9×7/60×$50 = $3,675/month (~73.5 staff hours). Net recurring modeled benefit $2,875/month after $800 cost; simple payback $8,000/2,875≈2.78 months. Year-one simple ROI = (12×3,675−12×800−8,000)/(12×800+8,000)=150.6% (hypothetical). Break-even adoption = 800/(1000×.9×7/60×50)≈15.24% for recurring operating cost only; include integration amortization, reviewer cost, extra time on failures, security/compliance and avoid double-counting staff time as cash saving. If wrong results cost $10 each for 70 incorrect adopted cases, incremental $700 reduces monthly benefit. Report assumptions, adoption and counterfactual measurement; labor capacity freed need not equal payroll reduction. NPV with annual discount r and net cashflow C_t: sum C_t/(1+r)^t − initial investment. With $1,000 at year 1, r=.1, value $909.09 present dollars. Revenue/margin changes require separate experimental attribution.

Token cost estimate per request = input_tokens/1e6 × input_rate + output_tokens/1e6 × output_rate, rates in dollars per million. Hypothetical 2,000 input at $1/M + 250 output at $4/M = $.003/request; 50,000 requests $150 before retries, indexing, storage, security, network and labor. Provider prices change; no actual provider quote. Estimate total cost per verified resolution, not per token. Route simple queries to metadata and cache scoped repeats. Compare on-prem GPU cost using amortization, power, idle utilization and operations versus managed usage and latency.

| Choice | Use when | Validate |
|---|---|---|
| Build local search/structured extraction | Rules and data contracts are stable, strong differentiating domain | Data access controls, accuracy, owner and maintenance |
| Buy managed search/LLM/document platform | Time-to-value, elastic scale, standard feature needs | Data terms, licensing, region, retention, SLAs, security capabilities and costs |
| Partner for integration | Domain expertise, legacy PLM/MES, specialized OCR required | Ownership of IP/artifacts, portability, acceptance tests, handoff and operating costs |
| Hybrid | Commodity model/runtime but differentiated data/access/workflow | Clear responsibility boundaries, independently verified policy and fallback |

Ask a senior sponsor: what user decision changes and under what evidence? How many eligible cases, where is time spent today, what risk is unacceptable and who approves? Is vendor solution already sufficient? Run a narrow pilot, define acceptance metrics and affected human workflow, present uncertainty, cost and fallback, and accept a simpler solution if it wins. Use sprint demos with domain reviewers and mentor junior colleagues through test cases and incident recovery rather than simply showing chatbot output.

## 6. Exercises and common incident runbook

- **Unauthorized retrieval:** mutate another tenant's data and compare rank/cache outputs; ensure no leaked doc IDs. If observed, isolate service immediately, inspect identity/ACL propagation, purge affected caches/indexes, add regression and security review before restoration.
- **Reindex while a request is active:** prove citation revalidation against current approved snapshot, not just previous index. Use atomic index alias plus immutable version and policy recheck; if changed, abstain/retry within bounded time.
- **Uncertain effect:** simulate timeout after mock commit; re-submit same idempotency key. Verify one outcome; in production query authoritative transaction state before retry and use durable outbox. Never blindly repeat purchases.
- **Cost incident:** break down retrieval, token and queue costs; check long docs, model route, concurrency; impose quota and circuit breaker, then re-run independent quality tests.
- **Wrong answer despite excellent retrieval:** compare evidence and proposed claim; reject unsupported text, use exact parsing for structured fields, add adversarial labels, ask domain owner before expanding scope.
- **VLM blank image or new fixture:** independent image quality rejection; route to classical CV or manual inspection. Do not use confidence as a safety proxy.

Further reading: [OWASP GenAI security project](https://genai.owasp.org/), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework), [pgvector](https://github.com/pgvector/pgvector), [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html). These are guidance and design references; this fixture is neither operational certification nor a complete compliance assessment.

[Return to Volume 08](README.md)
