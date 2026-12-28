# Volume 08 — observed local validation (2026-12-28 UTC)

**Scope:** artificial administrative records, generated shape/color panels and random matrices only. All 12 demo entry points executed locally, including real Transformers/PEFT/SentenceTransformer/FAISS, LangGraph and MCP SDK APIs. No downloads of pretrained weights, paid API, network-serving deployment, commercial provider benchmark, real enterprise writes, industrial measurement or real customer data.

## Environment and commands

Linux x86_64, Python 3.12.16, Intel Xeon Platinum 8573C, 9 logical CPUs visible, CPU only; torch 2.16.0+cpu; NumPy 2.2.6; SciPy 1.18.1; scikit-learn 1.10.0; pytest 9.2.0; Matplotlib 3.11.2. Actual optional package versions: Transformers 5.27.1, tokenizers 0.23.3, PEFT 0.22.0, Sentence Transformers 6.3.0, FAISS CPU 1.16.1, LangGraph 1.3.6, LangChain Core 1.9.7, MCP 1.29.0, Pydantic 2.14.4, FastAPI 0.141.1 and HTTPX 0.28.1. The optional requirements record the tested framework versions; they are not a complete frozen environment. See setup in [Volume 08](../projects/generative_ai/README.md#2-run-the-hands-on-workloads).

With offline model/telemetry flags, OMP/OpenBLAS/MKL=2 and torch threads=2 in training scripts, run each entry in a separate process from repo root. Wall times include imports/startup, are one observed run on a shared machine, not latency or fair throughput comparisons. Packages were installed in advance.

| Module (python -m projects.generative_ai.NAME) | Wall seconds | Observed result |
|---|---:|---|
| chunking | 0.064 | Exact offsets, no overlap misses boundary fact; overlap preserves it |
| retrieval | 2.660 | 218 records, 96 train queries, 48 holdout; 4 rankers |
| rag | 3.841 | 48/48 correct cases × 4, 6/6 negatives abstained × 4 |
| graph_retrieval | 0.052 | Authorized multi-record traversal; restricted role gets empty |
| tool_gateway | 1.722 | 5 model requests blocked; 1 authorized mock effect, replay same result |
| agent_graph | 2.676 | Actual LangGraph deterministic read/proposal workflow, zero commits |
| mcp_client | 3.597 | Actual stdio tool discovery, allowed read and restricted cases, unknown rejected |
| dense_encoder | 16.184 | Real scratch HF BERT pooled sentence embeddings, 120 contrastive steps, FAISS |
| instruction_tuning | 12.693 | Real scratch Llama + full SFT + PEFT LoRA; merge logits checked |
| vision_language | 12.333 | Real ViT + cross-attention, 12 epochs, IID/shift/blank-image evaluation |
| quantization | 0.125 | Actual 8-/4-bit payloads and held-out logit comparison |
| serving | 1.651 | FastAPI TestClient route, scoped cache, revocation, 401/422 |
| All pytest tests | 18.210 | 86 passed, 1 warning; 22 new Volume 08 tests, no skips |

The pytest warning is a third-party anyio plugin's deprecated pytest CallSpec2 alias; the MCP client rejected an unlisted tool as expected, and SentenceTransformer warned about an internal deprecated tokenizer method. No failures were ignored. The report does not infer production reliability from passing unit tests. No GitHub Actions workflows are needed.

## Measured model evidence

- [retrieval.json](volume-08/retrieval.json): eight train families vs four holdout families, different query aliases/phrases; 2,304 labeled training pairs, 96 positives. BM25, LSA and hybrid recall@5 1.0; rank-one scores .667/.583/.667. Hybrid MRR@5 .826 vs BM25 .778. Learned reranker rank-one .333 and MRR .611, not an improvement.
- [rag.json](volume-08/rag.json): deterministic exact-field generator, not live generative RAG. Correct citation/current answer for all 48 positives and all six negative abstentions across all four routes; no unsupported answers observed. Restricted scope, malicious vendor note and conflicting intents tested. Claim verification is intentionally narrow, not a hallucination detector.
- [dense_encoder.json](volume-08/dense_encoder.json): 96 train questions, 48 train documents, seed 42, dimension 48, 380-token vocabulary, 120 steps; 48 holdout queries. R@1 .0625→.125; R@5 .1875→.625; MRR@5 .108→.295. Loss .0021 by end; simpler rankers win. No unauthorized candidates observed in fixture; does not certify real multi-tenant training or performance.
- [instruction_tuning.json](volume-08/instruction_tuning.json): seed 42, 106 train/26 test ordered value combinations, 424/104 prompts, 40 source-only steps, 200 SFT steps; base 0/104, full 44/104, LoRA 32/104 exact value+EOS; deterministic source parser 104/104. LoRA 6,144 trainable of 49,968 total; full 43,824 trainable. Mean training losses sampled, not independent validation loss. Adapter merge max absolute logit difference 2.1458e-6; all unsupported generations rejected by exact grammar gate. Tiny randomly initialized architecture, not pretrained Llama quality and not QLoRA.
- [vision_language.json](volume-08/vision_language.json): 600 panels ×4 questions train seed42, 120 IID panels seed4242, 120 fresh unseen shape-color pairs seed8424, four questions per panel, 12 epochs, 59,110 parameters. IID .9146, shift .7125, blank .3333 accuracy. At threshold .8, blank-image coverage 100% and conditional accuracy .3333. Closed-label visual QA, not a generative VLM or real metrology.
- [quantization.json](volume-08/quantization.json): 128×256 weights seed42, 256 fresh 256-dimensional vectors seed4242. FP32 131,072 bytes; 8-bit 33,280 bytes including scales (3.94× compression), top1 agreement .9961, max logit error .103; 4-bit 16,896 (7.76×), agreement .8359, max logit error 1.751. Toy matrix numerical comparison, not measured model runtime compression, NF4 or service latency.

Other raw evidence: [chunking](volume-08/chunking.json), [graph retrieval](volume-08/graph_retrieval.json), [tool gateway](volume-08/tool_gateway.json), [LangGraph](volume-08/agent_graph.json), [MCP](volume-08/mcp_client.json), [serving](volume-08/serving.json), [wall times](volume-08/timings.json). Regenerate the diagnostic chart with `python -m projects.generative_ai.plot_diagnostics`.

## Remaining work before industrial adoption

Real approved documents, representative multilingual and noisy OCR datasets, legal/model licenses, stronger pretrained embedding/LLM/VLM baselines including managed vendors where permitted, real retrieval DB and ACLs, robust open-ended claim/attribution evaluation, cross-encoder reranking, real QLoRA and distillation, secure remote MCP/OAuth, persisted transaction/approval controls and concurrent isolation, real GPU CPU-edge serving and performance/SLO profiling, signed releases, cost and red-team audits. The educational identity resolver, authorization and audit are not complete enterprise IAM. Documented pgvector SQL, bitsandbytes QLoRA config, graph database, vendor cloud and deployment options have not been executed. No company-specific internal architecture or proven production ROI.

[Return to Volume 08](../projects/generative_ai/README.md)
