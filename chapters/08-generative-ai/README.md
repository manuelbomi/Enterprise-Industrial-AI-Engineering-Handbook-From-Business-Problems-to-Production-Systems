# LLMs, RAG, agents and vision-language models

Use language models for knowledge work, not every numerical prediction.

## Expanded engineering module

[Volume 08 — Enterprise language, knowledge and agentic AI](../../projects/generative_ai/README.md) provides complete local runnable learning experiments, first-principles retrieval and transformer math, source permissions and verifiers, actual HF/PEFT/SentenceTransformer/FAISS, LangGraph and MCP, closed-label visual QA, toy quantization, API cache, deployment and business ROI. See [observed local validation](../../reports/volume-08-validation.md). The model examples use tiny synthetic data and scratch weights, not production LLM quality.

## What you will learn

Hugging Face, embeddings, vector search, RAG, tool calling, MCP, VLM, Qwen-VL, LLaVA, structured output, evaluation.

## When to use it

Image encoders map patches to representations projected into a language model. VLMs help technicians interpret photos but do not replace validated metrology. Retrieve approved documents with tenant filters; cite sources, validate tool arguments and require authorization for consequential actions.

## Industrial example

Service manual assistant, warranty document extraction, quality report generation and supplier communications.

## Try it

`See examples/optional-recipes.md`

## Architecture

![Reference architecture](../../images/08-generative-ai.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
