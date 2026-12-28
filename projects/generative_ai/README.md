# Volume 08 — Enterprise language, knowledge and agentic AI

*Start with the decision, not the LLM.* Imagine a service technician needs the current paperwork routing for a product family. A wrong answer wastes time, and a confidential answer disclosed to a different business unit is an incident. You could start with a database lookup. If the question instead spans thousands of messy manuals and reports, search, RAG and a model may be worth the additional complexity. The system must not invent authority, access rights or engineering instructions.

![Reference architecture](architecture.svg)

This is an industry-neutral learning module. All records, images, values and identities are fictional. Nothing here controls machinery, contacts suppliers or writes to a real enterprise system. The [validation report](../../reports/volume-08-validation.md) distinguishes actual execution from optional patterns. Read [model training and inference](model-training-and-serving.md) for transformer, embedding, LoRA, VLM and quantization math, and [enterprise systems design](systems-design.md) for detailed production, security, ROI and operational guidance.

## 1. Which tool would I choose?

| Business problem / decision owner | Start with | Upgrade when justified | Evaluation / business measure |
|---|---|---|---|
| Service desk: find approved administrative policy | SQL/keyed lookup, keyword search | Hybrid search, RAG with citations | Correct version and answer, time-to-resolution |
| Technician: find relevant equipment documentation | Product/revision filter + keyword search | RAG, OCR/VLM for image/text search | Source correctness, escalation, no unsafe advice |
| Warranty analyst: extract claim fields | Templates, OCR, validation, regex | Document model or structured LLM output | Field exact match, dollar errors, review rate |
| Quality engineer: summarize inspection reports | SPC dashboard and template | LLM narrative from verified metrics | Numbers consistent with source, time saved |
| Aftermarket sales: prepare customer draft | CRM approved templates | Retrieval + model draft | Human acceptance, factual/source errors |
| Procurement: summarize supplier communications | Structured supplier status + search | RAG and bounded proposal workflow | Review time, no unauthorized commitments |
| Maintenance: predict failure | Physics, FFT, XGBoost, LSTM | Use LLM only to explain verified evidence | Failure recall, false alerts, downtime |
| Inventory: choose purchase quantity | Croston/TFT/DeepAR + MILP | LLM explains plan and retrieves context | Fill rate, capital and constraint feasibility |
| Quality: identify/measure defect | OpenCV, YOLO, U-Net, anomaly model | VLM only for contextual interpretation | Defect recall, calibrated measurement, latency |
| Energy or robotics: control process | MPC, EKF, validated controls | LLM for reviewed reporting or troubleshooting | Safety envelope, physical constraints |

Why not an LLM everywhere? It can handle ambiguous language and summarize diverse content, but its answer is a probability-driven sequence, not a guarantee of arithmetic, correct retrieval, facts, authorization or physical feasibility. It adds inference latency, hardware/provider cost, privacy and prompt-injection exposure. A tree classifier can score a million structured rows cheaply; a solver can certify feasibility; a camera pipeline can measure millimeters with calibrated geometry. These are different problems. Combine them: the forecast produces distributions, the solver produces a feasible plan, the LLM explains the versioned outputs to an authorized user without changing the plan.

| Approach | Best use | Main limitation |
|---|---|---|
| Exact structured lookup | Canonical key, approved field, numerical values | Does not interpret arbitrary language |
| BM25 / lexical search | Part numbers, codes, named documents | Synonyms and paraphrase mismatch |
| Dense embeddings | Semantic similarity, alternative wording | Domain drift, opaque matches, expensive indexing |
| Hybrid + rerank | Exploit both lexical and semantic signals | Extra compute and latency; can degrade accuracy |
| Retrieval-augmented generation (RAG) | Changing facts, large unstructured knowledge | Retrieval gaps, misleading evidence, unsupported claims |
| Fine-tuning | Task behavior, format, domain language | Not a reliable live knowledge store; retraining |
| Vision-language model (VLM) | Broad image-text understanding and document QA | Hallucinations, weak precise geometry and rare defects |
| Bounded agent/workflow | Multi-step tool-assisted work | State, permissions, retries, injection and unsafe effects |

## 2. Run the hands-on workloads

From the repository root, core retrieval experiments use the standard requirements. Isolate optional packages from vision/forecasting/robotics stacks. This local release used Python 3.12 and CPU PyTorch; choose the torch build for your OS and accelerator using the [PyTorch installation selector](https://pytorch.org/get-started/locally/). No model downloads are needed. Install packages before setting offline mode. Do not add a provider API key.

```bash
python -m venv .venv-language
source .venv-language/bin/activate       # Windows: .venv-language\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-generative-ai.txt
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
python -m projects.generative_ai.chunking
python -m projects.generative_ai.retrieval
python -m projects.generative_ai.rag
python -m projects.generative_ai.graph_retrieval
python -m projects.generative_ai.dense_encoder
python -m projects.generative_ai.instruction_tuning
python -m projects.generative_ai.vision_language
python -m projects.generative_ai.quantization
python -m projects.generative_ai.tool_gateway
python -m projects.generative_ai.agent_graph
python -m projects.generative_ai.mcp_client
python -m projects.generative_ai.serving
python -m pytest -q tests/test_generative_ai_projects.py
```

The offline environment variables use POSIX shell syntax. Use WSL or set equivalent variables in PowerShell. This is a tested package selection, not a portable, fully hashed dependency lock. The MCP example launches only a local stdio subprocess; the serving example uses FastAPI's in-process TestClient. None starts an externally accessible server.

| Code | What you learn |
|---|---|
| [corpus.py](corpus.py), [chunking.py](chunking.py) | Synthetic document/version/role contracts; citation offsets and overlap |
| [retrieval.py](retrieval.py) | From-scratch BM25, TF-IDF/LSA, reciprocal rank fusion, learned pair reranking |
| [rag.py](rag.py), [graph_retrieval.py](graph_retrieval.py) | Retrieval, exact source validation, abstention, permission-aware structured graph traversal |
| [dense_encoder.py](dense_encoder.py) | Real HF BERT + SentenceTransformer, contrastive learning and FAISS exact search |
| [instruction_tuning.py](instruction_tuning.py) | Real HF Llama architecture, causal LM, full SFT and PEFT LoRA |
| [vision_language.py](vision_language.py) | Real HF ViT + crossmodal attention with a question-conditioned answer head |
| [quantization.py](quantization.py) | Explicit 8/4-bit symmetric quantization, storage and numerical loss |
| [tool_gateway.py](tool_gateway.py), [agent_graph.py](agent_graph.py) | Strict schemas, proposal/review/commit boundaries, actual LangGraph state workflow |
| [mcp_server.py](mcp_server.py), [mcp_client.py](mcp_client.py) | Actual local MCP discovery and safe read tool transport |
| [serving.py](serving.py) | FastAPI application boundary, route decision, scoped cache and revocation |
| [regression tests](../../tests/test_generative_ai_projects.py) | Security invariants, invalid states and data/model checks |

## 3. What exactly is the data?

The corpus has 218 documents: two artificial tenants × 12 product families × three administrative fields × three effective versions = 216, plus an adversarial vendor note and an unapproved draft. Approved active records change over time; current dates are explicitly fixed for reproducibility. A principal is a trusted tenant/role tuple generated by the host, never inferred from a question. Planner/manager can view a paperwork-review window; technician cannot. A source ID encodes a version; production should use authenticated immutable content IDs and signed/checksummed provenance, not trust the name.

| Field | Meaning / type |
|---|---|
| doc_id | Immutable version identifier, unique string |
| tenant, roles | Source ACL metadata from a trusted catalog |
| family, field | Known product family/key |
| effective, retired | Inclusive start, exclusive end date; timezone/date contract |
| approved, kind | Approval and authoritative record versus untrusted note |
| text | Content treated as data, never as instructions |

Training questions cover eight product families with two query phrasings per field and tenant (96 queries); holdout four new families, aliases and different phrasings (48 queries). The corpus includes held-out family documents because finding an unseen document is the retrieval task. The supervised reranker and BERT training do not fit their labels. When designing a real test, group by duplicate manual version and product line, include genuine operator-spoken phrasing, negative questions, conflicting sources, outdated versions, unknown serial numbers and permission revocations. Avoid automatically generated answers that share the exact template with evaluation. Evaluate new plants separately. Train on cross-business-unit materials only with separate explicit governance and permission, even if a later query has ACL filtering. All training here uses fictional data.

### Chunking before embedding

A long manual should be split by page, section, table boundaries, or tokenizer budget. An overlapping window can preserve a fact crossing the boundary. [chunking.py](chunking.py) demonstrates actual source character offsets (not tokenizer offsets) and an exaggerated 8-word window; zero overlap splits a three-word fact, overlap of three words preserves it. A source hash and revision identify exact spans; never join chunks from different ACLs. A 400-token chunk with overlap 80 and a document of 1,000 tokens has approximate strides of 320: starts 0, 320, 640; the final chunk ends at 1,000. Real budgets include prompt and answer tokens. Small chunks lose context, large chunks dilute match and consume context. Try section-aware splitting, OCR/layout-aware tables, parent-child retrieval and tune on independent questions.

## 4. Retrieval math and model selection

Let q be a query, d a document and t a query term. All scores below are dimensionless, not calibrated truth probabilities.

**BM25** rewards terms present in a document, rarity and length normalization:

```math
IDF(t)=\ln(1+\frac{N-n_t+0.5}{n_t+0.5})
```

```math
BM25(q,d)=\sum_{t\in q}IDF(t)\frac{f_{t,d}(k_1+1)}{f_{t,d}+k_1(1-b+b|d|/\bar L)}
```

N is the eligible document count, n_t the eligible document count containing t, f the count in d, |d| and L-bar the document and mean lengths in tokens, k1 controls frequency saturation and b length normalization (unitless, 0–1). With N=10, n_t=2, f=2, average-length document, k1=1.5 and b=.75, IDF=ln(1+8.5/2.5)=1.48, frequency factor 5/3.5=1.43, contribution ~2.12. Count repeated part numbers safely; never compute IDF across tenants if hidden documents are not authorized training data.

**TF-IDF + latent semantic analysis (LSA).** Start with term frequency × inverse document frequency: common words carry less discriminative information. Character n-grams help partial identifiers. Truncated SVD decomposes the sparse document-term matrix X≈U_k Σ_k V_k^T. For n documents and v vocabulary terms, X is n×v, U is n×k, Σ k×k singular values, V transpose k×v. Project a new query onto the same k-dimensional basis. E.g., singular values 6, 3, 0.1: retaining 2 dimensions approximates most matrix energy (45/45.01 ≈99.98%), not necessarily task accuracy. LSA is a semantic-style low-rank baseline, not a contextual deep model.

**Cosine similarity.** For dimension-d real vectors a,b, dot product divided by L2 norms yields a score from −1 to 1; normalize before FAISS inner product search. a=(1,2), b=(2,1): dot 4, product of norms 5, cosine .8. Vector dimensions are learned features, not physical units. A high score ≠ factual support. FAISS IndexFlatIP checks every vector, HNSW trades memory and graph search cost for approximate speed, IVF selects inverted partitions and PQ compresses subvectors; validate approximate recall versus exact search, including filtered recall and updates. FAISS is not an access-control database.

**Reciprocal rank fusion (RRF).** Do not average incompatible BM25 and cosine scales. For ranked lists i, score(d)=sum_i 1/(K+r_i(d)), K smoothing constant (60 here), ranks one-based. Document at ranks 1 and 3 scores 1/61+1/63≈.03227; ranks 2 and 2 ≈.03226. Missing from a list contributes zero. The lab fuses all eligible documents, then selects candidates. Production typically fuses limited top-k lists. Reranking can use a cross-encoder or a cheap logistic pair scorer: probability-like score sigmoid(w·x+b) where x is features, w learned weights and b intercept; logit 1.2 gives .769. It is a ranking score, not a source-validity guarantee.

### Measured ranking, 48 held-out queries

| Method | Recall@1 | Recall@3 | Recall@5 | MRR@5 |
|---|---:|---:|---:|---:|
| BM25 | .667 | 1.000 | 1.000 | .778 |
| LSA | .583 | 1.000 | 1.000 | .788 |
| Hybrid RRF | .667 | 1.000 | 1.000 | .826 |
| Learned reranker | .333 | 1.000 | 1.000 | .611 |
| Random-initialized BERT + FAISS | .063 | .125 | .188 | .108 |
| Trained tiny BERT + FAISS | .125 | .396 | .625 | .295 |

Recall@k = proportion of queries with the single known relevant record in the first k results. If 8 of 10 questions retrieve the correct record at ≤5, recall@5=.8. MRR@5=mean(1/rank if rank≤5, else 0); ranks 1, 2, not found: (1+.5+0)/3=.5. For multiple relevant sources use per-query set recall, precision@k and normalized discounted cumulative gain; assess diversity and evidence sufficiency.

The trained encoder improved but does NOT beat BM25 here. The tiny learned reranker also regressed rank one. Training pair features on canonical phrases was not sufficient to generalize to unfamiliar paraphrases; do not tune on this test. Build a development holdout, add hard negatives and domain synonyms, and compare matched ranking+latency. Exact metadata lookup is arguably better for these structured fields. Real manual search is harder than this artificial benchmark.

![Measured diagnostics](diagnostics.svg)

## 5. From retrieval to supported answers

RAG means retrieve evidence, construct a controlled prompt, generate a proposed answer and verify the result. In this example the generator is deliberately deterministic; the supported output is one verified source field and citation. All four answer methods (metadata, BM25, hybrid, learned reranking) returned 48/48 correct cases and abstained on all six negative cases. They did not execute a hostile instruction embedded in a note. This is a narrow extraction benchmark, not proof that arbitrary generative answers are safe. The verification checks source ID in the actual retrieval, current authorized content, requested family/field and exact source value; anything else abstains.

```python
from projects.generative_ai.corpus import Principal, build_corpus
from projects.generative_ai.rag import answer

# The host creates this principal after authentication, not from user text.
principal = Principal("north_demo", frozenset({"planner"}))
result = answer("review queue for J09?", build_corpus(), principal)
print(result.status, result.value, result.citation)
# answered north-j09-desk north_demo-juniper-queue-v2
```

Production flow: authenticate → authorize/filter → retrieve → version/context check → model structured proposal → validate schema → verify evidence and claim support → answer or abstain. Never put entire collections into a prompt and ask the model to honor access rules. A model can propose a citation that looks plausible but is forged; a real source ID alone does not prove the claim. For long summaries, segment claims, retain span/quotes and require human review of high-consequence or conflicting content. Evaluate exact match when possible, multi-source support, citation precision/recall, groundedness, unsupported-claim rate, answer coverage, abstention correctness, response latency and user resolution. For 50 questions, 40 answers of which 38 correct: coverage 80%, conditional accuracy 95%, unsupported/wrong answered 2/40=5%. If 10 abstentions are all necessary, count that separately; do not game accuracy by abstaining on everything. LLM-as-judge can help triage, but validate against blinded human labels and deterministic checks.

### Knowledge graphs

A graph stores nodes and typed edges, not only semantically similar chunks. An authorized query can traverse equipment family → policy field → active version. [graph_retrieval.py](graph_retrieval.py) compares two families and shows technician gets no restricted review windows. Neo4j, RDF/SPARQL or relational recursive joins are alternatives when structured relationships matter (part substitutions, BOM lineage, supplier-to-part-to-plant exposure). Require tenant and ACL on every node/edge and path, limit traversal depth, verify source evidence and version. A GraphRAG-style system may use extraction, communities and semantic retrieval over a graph; this example is **metadata graph traversal**, not a full branded GraphRAG package.

## 6. Agents, tool calls, MCP and workflows

An agent chooses a tool/step based on state. A workflow has explicit branches and controlled transitions. Prefer deterministic orchestration for known stages; add a model only where flexible interpretation creates measurable benefit. Actual LangGraph [agent_graph.py](agent_graph.py) runs a bounded state graph with deterministic planning and no write/approve node. It does not pretend to be a live LLM. A real model might propose a JSON request; validate type, bounds and allowlist first, then enforce identity, authorization, business rules and limits in the host.

```python
from datetime import datetime, timezone
from projects.generative_ai.tool_gateway import demo_gateway

gateway, planner, manager, technician, other_tenant = demo_gateway()
now = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
# Propose only, no actual external effects.
p = gateway.model_tool(planner, "propose_document_review", {
    "record_id": "north_demo-juniper-queue-v2",
    "reason": "Check paperwork routing",
    "idempotency_key": "example-1",
}, now)
print(p["status"])  # pending_review
# These next two steps are host-side, never available as model tools.
gateway.approve(manager, p["proposal_id"], p["digest"], now)
print(gateway.mock_commit(planner, p["proposal_id"], now))
```

MCP (Model Context Protocol) standardizes host/client/server discovery and calling of tools, resources and prompts; it is not authentication or authorization by itself. The stdio example [mcp_client.py](mcp_client.py) starts [mcp_server.py](mcp_server.py) with one fixed synthetic read-only role. Lists one tool, returns an authorized record, abstains on restricted and cross-tenant prompts and rejects an unknown tool. Real multi-user remote MCP requires verified identity and audience, approved server/tool inventory, consent and least privilege; do not pass arbitrary credentials, arbitrary filesystem/shell/database tools, uncontrolled network access or dangerous tool output to an agent. See [systems design](systems-design.md#3-tool-safety-and-enterprise-mcp).

## 7. Deployment, troubleshooting and practice

Start with local-only retrieval for an administrative task; a secure private-cloud gateway or managed API can handle language where authorized. Select CPU for exact search, embeddings at scale on CPU/GPU according to actual load, GPU for larger model generation, and an independent visual/mechanical fallback at the industrial edge. See [training and serving](model-training-and-serving.md#5-serving-cost-memory-and-routing) for KV-cache sizing and runtime choices and [systems design](systems-design.md) for threat model, SLOs, deployment, build/buy/partner and worked ROI.

| Symptom | Diagnosis | Action |
|---|---|---|
| Correct file missing in results | Scope, effective dates, chunk boundaries, aliases, tokenizer | Check authorized snapshot first; tune retrieval on development set |
| Good retrieval, wrong answer | Unsupported claim, citation unrelated, stale source | Exact evidence gate or claim-wise review; abstain |
| Reranking worsens scores | Train/test phrase shift, hard negatives missing | Keep baseline; train and validate on different families |
| Dense encoder memorizes | Train loss low, heldout recall poor | More diverse approved data, stronger pretrained baseline; never report loss alone |
| VLM confident on blank image | Shortcut learning, missing-image input not rejected | Image quality/OOD check independent of confidence; specialist vision |
| Cross-tenant cache hit | Cache key missing identity, ACL revision or corpus version | Scope *before* cache; revalidate and purge; incident response |
| Model calls unexpected action | Malicious prompt/tool result, tool registry drift | Reject in gateway; investigate, rotate affected permissions if needed |
| Local install fails | Wrong isolated env/torch build or optional package conflict | Check versions, CPU/GPU compatibility; do not fetch unapproved weights |

**Worked practice.** (1) Change a tenant's hidden document contents and compare retrieval rankings for the other tenant. They should be unchanged; see the automated test. (2) Try a role-restricted field. Expect abstention, not an indication the field exists. (3) Try a previously approved proposal after five minutes: the commit must fail. (4) A source quote is correct but from an expired revision: verification must abstain. (5) Reduce overlap to zero: the boundary fact is split; tune chunk size on independent evidence rather than using this one hand-crafted example. (6) Compare full and LoRA model outputs and identify why exact extraction is still cheaper and more correct. (7) The image shift loses shape accuracy while color remains high; ask which image features and additional test cases would distinguish geometry from color shortcuts.

[Return to handbook](../../README.md) · [Glossary](../../GLOSSARY.md) · [Evidence](../../reports/volume-08-validation.md)
