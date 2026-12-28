# Transformer, embedding, fine-tuning, VLM and inference engineering

This companion to [Volume 08](README.md) explains what the models calculate and how to choose a deployment. Training experiments are real but deliberately tiny. Do not confuse scratch architectures with pretrained commercial/open-weight foundation model capability.

## 1. How language models work

### Tokens, embeddings and attention

A tokenizer converts text into integer token IDs. A subword tokenizer such as BPE starts with small units and iteratively merges frequent adjacent pairs in a training corpus. Common suffixes, codes, words and Unicode characters can take multiple tokens; context length is in model tokens, not words. If a seven-token input becomes nine tokens after adding document identifiers, reserve room for the system prompt, citations and answer. OOV behavior, byte fallback, normalization, and chat-template formatting affect quality.

An embedding layer maps token IDs to trainable d-dimensional vectors; position information (e.g., absolute positions or rotary positional embeddings) distinguishes order. Transformer layers transform these contextual representations using attention, feedforward networks, residual connections and normalization. A decoder predicts the next token; the same weights are applied at all positions, but a causal mask prevents seeing future tokens in training. Encoders may attend bidirectionally; encoder-decoder models cross-attend to input representations while generating output.

With X an n×d matrix of n token embeddings of dimension d, learned projection matrices W_Q, W_K, W_V map to queries Q, keys K, values V (each n×d_k for equal key/value head dimensions):

```math
Q=XW_Q,\quad K=XW_K,\quad V=XW_V
```

```math
A=\mathrm{softmax}_{\mathrm{row}}(QK^T/\sqrt{d_k}+M),\quad Z=AV
```

A is n×n attention, M has 0 or negative infinity for masked token pairs, Z is n×d_k, and dimensions/weights are unitless. Example: for one query, dot products 2 and 0 at d_k=4 give scaled scores 1 and 0, weights e/(e+1)=.731 and .269. With values (2,0) and (0,4), attended output (1.462,1.076). If the second position is future-masked, its weight is 0. Multiple heads learn different projections, concatenate them and project to model width. Attention is not a faithful explanation of truth. Standard full attention builds a quadratic n×n relationship; fused kernels reduce intermediate memory, not the fundamental requirement to compute attention relationships. Sparse/linear/long-context variants have different trade-offs.

Pretraining a causal LM maximizes next-token likelihood. For T supervised target tokens, true token y_t and predicted conditional probability p(y_t|previous tokens), mean negative log-likelihood:

```math
L=-\frac{1}{T}\sum_{t=1}^T\ln p(y_t\mid y_{<t},x)
```

x is optional prompt, L is in nats/token, perplexity exp(L). With two targets assigned .8 and .5 probability, L=−ln(.4)/2=.458 and perplexity≈1.58. Perplexity depends on tokenizer/data and cannot compare arbitrary vocabularies fairly. Lower loss does not guarantee correctness or business benefit.

Generation converts logits z_i into probabilities softmax(z_i/temperature). For z=(2,1), temperature 1 gives first token .731; .5 yields .881. Greedy selects largest logit, top-k truncates to k candidates, nucleus/top-p retains a smallest high-probability set reaching p probability mass. Sampled generation may diversify drafts but does not establish facts; even greedy may differ across runtimes. JSON schema, constrained decoding and function signatures improve format, not source correctness or authorization.

| Architecture | Use | Example families (reference, not run here) |
|---|---|---|
| Encoder | Embeddings, classification, reranking, NER | BERT, RoBERTa, domain sentence encoders |
| Decoder-only | Drafting, dialogue, structured proposals | Llama, Qwen, Mistral families |
| Encoder–decoder | Conditional generation, translation/summarization | T5-style models |
| Vision transformer / VLM | Visual embeddings, image-conditioned reasoning | ViT, CLIP-style, LLaVA, Qwen-VL families |

Framework Hugging Face Transformers provides architectures, tokenizers, training/generation APIs; PyTorch supplies tensors/gradients; Hugging Face PEFT supplies adapter methods. Model weights, model licenses and hosting rights are independent of the library license. Inspect model/data cards, redistribution terms, output policies, human-language coverage, supported context and hardware; pin exact approved weights/tokenizer/template, never use unreviewed remote code. This lab creates all weights locally. If you use Azure/AWS/managed LLM inference, review data retention, region, isolation, identity, network and cost before sending enterprise content.

## 2. Dense embeddings and contrastive training

A sentence transformer encodes query and passage into vectors with shared or distinct encoders, pools token embeddings and normalizes. With batch size B and paired query vectors q_i and relevant passage vectors d_i, in-batch contrastive loss:

```math
L=-\frac{1}{B}\sum_i\ln
\frac{\exp(s(q_i,d_i)/\tau)}{\sum_j\exp(s(q_i,d_j)/\tau)}
```

s is cosine similarity (unitless), τ positive temperature, j ranges over the batch. One query with correct cosine .8, negative .2, τ=.2: correct probability e^4/(e^4+e^1)=.953, loss .049. Other real relevant passages must not be accidental negatives. Hard negatives should be similar but demonstrably wrong (e.g., different family and same topic), not alternate valid sources. A cross-encoder instead jointly encodes query + candidate and can improve precision, but scores every candidate independently. It is more expensive than encoding once and approximate search.

Run [dense_encoder.py](dense_encoder.py) to create a small byte-pair tokenizer and real BERT encoder from scratch; use real SentenceTransformer Transformer+Pooling with normalized embeddings; contrastive train on 96 questions and 48 designated train-family documents, one fictional tenant in a batch. FAISS IndexFlatIP builds from eligible current documents for each principal. Training loss 2.708→.0021, but the held-out ranking only reaches R@5=.625 (untrained .188). This is a vivid overfitting/coverage warning and not a fair benchmark of production pretrained embeddings. Benchmark a licensed general/domain encoder against BM25, acronym/part-number retrieval and hybrid on the exact same independent query set; verify dimensions, normalization, distance metric and embedding model version. Re-embed the corpus atomically when changing encoder; do not compare incompatible vector spaces. A 768-dimensional float32 vector uses 3,072 raw bytes, one million ≈3.072 GB excluding indexes and metadata.

## 3. Fine-tuning, adapters and knowledge freshness

Use RAG for changing product/parts policy, fine-tuning for task behavior/style/format, both when necessary. Instruction-tuning prepares prompt/context and desired answer; mask prompt label positions so loss targets answer/EOS. DPO (direct preference optimization) uses paired preferred/rejected completions; RLHF uses preference/reward training and policy optimization. These can change behavior, not guarantee source correctness or business permissions. Use held-out prompts by document/plant/time; maintain a safety regression set and never use restricted tenant data in multi-tenant fine-tuning without authorization. PII redaction alone cannot guarantee confidentiality; assess memorization and deletion obligations.

### LoRA from first principles

Full fine-tuning updates a matrix W of size d_out×d_in. Low-rank adaptation freezes W and learns A (r×d_in) and B (d_out×r):

```math
W'=W+\frac{\alpha}{r}BA
```

r is rank (positive integer), α scaling hyperparameter, matrix elements unitless. Instead of d_out×d_in parameters, adapter learns r(d_in+d_out). A 4096×4096 weight has 16,777,216 entries; rank 8 learns 65,536 (0.39% for that matrix). At FP16 2 bytes per element that's ~128 KiB adapter versus 32 MiB base matrix, excluding optimizer, activations, adapter overhead and other layers. Actual full-model reduction depends on target modules. Biases/embedding/head settings matter. Merge into the base for inference if supported; adapter-specific serving shares the base but requires correct tenant/adapter version binding.

[instruction_tuning.py](instruction_tuning.py) initializes a real tiny Llama-style Transformer (43,824 parameters) on a fixed synthetic WordLevel tokenizer; pretrain on source records for 40 steps, then full SFT or PEFT LoRA for 200 steps. Train/test hold out ordered pairs rather than duplicate prompt variants: 424 train / 104 test questions, 106/26 combinations. The answer gate independently parses the supplied source grammar, checks exact generated value and EOS token, and abstains when wrong. Result:

| Method | Trainable parameters | Exact answer + EOS | Supported answers / 104 |
|---|---:|---:|---:|
| Source-only tiny base LM | 43,824 | 0% | 0 |
| Full supervised fine-tune | 43,824 | 42.3% | 44 |
| LoRA supervised fine-tune | 6,144 (of 49,968 including adapters) | 30.8% | 32 |
| Exact parsing | no learned model | 100% exact field | 104 |

Adapter merge output logits agreed within 1e-4 tolerance (max difference ~2.15e-6). All unsupported model generations are blocked by the narrow source-check gate. The full and LoRA learning rates differ; this is a simple educational comparison, not a controlled tuning study or a foundation-model ranking. If the task is fixed-grammar extraction, use exact parsing. For unstructured larger models, compare zero/few-shot, RAG and SFT on held-out evidence and evaluate latency and cost.

### QLoRA, distillation and quantization

QLoRA trains LoRA adapters on a frozen quantized base. NF4 represents weights with non-uniform levels designed for normal-like distributions; double quantization compresses quantizer constants; higher-precision compute can be used for arithmetic. It does not make all tensors or activations 4-bit. Official [PEFT quantization guide](https://huggingface.co/docs/peft/en/developer_guides/quantization) covers compatible configurations. **Reference recipe, not executed here:** in an approved accelerator/container, select compatible Transformers, PEFT, bitsandbytes/CUDA; load the authorized local checkpoint with 4-bit NF4 and chosen compute dtype; prepare quantized base for k-bit training; attach LoRA to tested modules; tokenize/mask labels; use small batch, gradient accumulation, checkpointing when needed; validate adapters and memory, store versioned artifacts separately. Do not enable remote model code or blindly install GPU packages. For example, the configuration pattern (optional, no download or execution here):

```python
# Optional reference: requires approved compatible GPU/backend and bitsandbytes.
import torch
from transformers import BitsAndBytesConfig
from peft import LoraConfig

quantization = BitsAndBytesConfig(
    load_in_4bit=True, bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16,
)
adapter = LoraConfig(r=8, lora_alpha=16, target_modules="all-linear",
                     task_type="CAUSAL_LM")
# Validate BF16 support and module names before loading a local model.
```

Distillation trains a smaller student on curated teacher outputs or soft targets. For probability distributions p_teacher and p_student over same tokens, KL divergence D(p||q)=sum_i p_i ln(p_i/q_i), unitless nats. With teacher (.8,.2) and student (.6,.4), KL≈.0915. Teacher errors and secrets can transfer; do not use proprietary outputs without permission. Distill only with approved data and independent benchmarks.

[quantization.py](quantization.py) instead demonstrates transparent symmetric per-row integer quantization (not NF4, optimized kernel or QLoRA). For a row w, qmax=2^(b−1)−1, scale s=max(|w|)/qmax; q=clip(round(w/s),−qmax,qmax), reconstructed w-hat=sq. w unitless weight, s weights per integer code, b bits, q signed integer. Row (−1,.3,1) at 4 bits has s=1/7, code (−7,2,7), reconstruction (−1,.286,1). Use scale 1 for all-zero rows. Packed 4-bit codes use nibbles, with scale storage counted. Actual 128×256 weights, 256 fresh vectors: FP32 131,072 bytes; 8-bit 33,280 bytes, 99.61% top-1 agreement; 4-bit 16,896 bytes, 83.59% agreement. This measures matrix/storage error, not LLM inference speed or task accuracy. Benchmark target kernels, quality and peak RSS/VRAM; dequantizing all weights before inference may erase memory gains.

## 4. Vision-language models (VLMs)

Traditional vision produces explicit boxes, masks, class probabilities or accurate calibrated coordinates. A VLM combines image representation and language; some models pair an image encoder with a decoder via a projector, others use joint/cross-modal attention; OCR/layout models may be better for invoices and forms. ViT divides H×W images into P×P patches, (H/P)(W/P) patches if divisible, e.g. 224×224 with P=16 gives 196 patches, plus optional class token. Flatten/project, add positional embeddings, self-attend. Image patches provide key/value representations; query text cross-attends to image features. CLIP-style contrastive training aligns caption and image embeddings with bidirectional paired loss; image retrieval may need no decoder. A multimodal LM uses visual tokens in its generation context; count them in latency/context budget.

Run [vision_language.py](vision_language.py) for actual Hugging Face ViT + a trainable question embedding, cross-attention and a closed answer vocabulary. Synthetic panels are 32×32 two shapes/colors on a background; 600 training panels × four predefined questions = 2,400 image-question pairs, 120 independent IID test panels, 120 fresh compositional panels with unseen shape/color pairings. This is a tiny visual QA analogue with a closed answer head, **not** an open-vocabulary generative VLM. Zero pretrained weights. Actual 12 epochs result: 17.29% untrained IID, 91.46% trained IID, 71.25% novel combinations, 33.33% blank images. Softmax ≥.8 selects 84.17% IID with 97.03% conditional accuracy; on blank image selects 100% yet only 33.33% correct. Confidence is not trustworthy under domain shift. Check image integrity, quality and OOD independently. Specialist CV plus OCR and validated measurement should make defect/geometry decisions; VLM drafts an explanation from approved outputs. Never use a chat answer to certify a part or guide safety-critical controls.

Examples: a technician uploads a picture of an asset nameplate (OCR, validate serial against authorized registry, VLM summarize approved document); packaging photo (classical detector and barcode for counts, VLM for operator-directed narrative); warranty forms (OCR bounding boxes, schema and reconciliation, VLM for ambiguous fields with reviewer). Compare actual VLM packages only using approved checkpoint, dataset, version and task metrics. [Volume 05](../industrial_vision/README.md) covers OpenCV, U-Net, TorchVision and industrial anomaly detection.

## 5. Serving, cost, memory and routing

The fastest model is often no model. Route exact lookups to SQL or deterministic code; small classifier to CPU/accelerator; retrieve before generation; require explicit escalation when knowledge is unsupported. A high-cost model can be a second tier, not a default. Estimate peak memory before selecting a GPU.

Approximate decoder KV cache bytes/request = 2 × layers L × KV heads H_kv × head dimension d_h × cached tokens N × bytes per element B. Example 32 layers, 8 KV heads, head dimension 128, 4,096 tokens, FP16/BF16 B=2 → 536,870,912 bytes =512 MiB per request, without weights/activations/page overhead. Eight such requests need ~4 GiB cache. GQA reduces KV heads relative to query heads; quantized caches change precision; prefix reuse helps only across authorized equivalent contexts. Base weights for 7 billion parameters ×2 bytes ≈14 GB (decimal), ignoring memory overhead. An RTX 4070 laptop with typically 8 GB VRAM cannot be assumed to fit that model fully in FP16; CPU offload or a validated quantized smaller model may be appropriate. Profile actual VRAM availability.

| Deployment | When | Engineering considerations |
|---|---|---|
| CPU, ONNX Runtime or quantized llama.cpp-style runtime | Short offline documents, small local models | Tokenizer and model compatibility, memory, CPU latency |
| Private GPU, vLLM / TGI-style servers | Shared high-throughput decoder workloads | Continuous batching, paged KV cache, stream tokens, quotas, backpressure; hook auth before server |
| NVIDIA TensorRT-LLM or Triton compatible backend | On-prem NVIDIA accelerator, measured high-throughput need | Engine build/model/op compatibility, driver, profiles, calibration |
| Azure/AWS/managed inference | Avoid operating GPU fleet, regional capacity | Private endpoints where available, identity, retention, SLAs, spend limits, egress and provider fallback |
| Edge (small CPU/GPU/Jetson where tested) | Offline industrial assistant, sensitive photos | Validate device budget, signed updates, local document expiry; safe unavailable state |
| Offline batch | Nightly approved report extraction, embedding reindex | Idempotent jobs, checkpoint, version and lineage, output reconciliation |

Measure end-to-end p50/p95/p99 latency, time-to-first-token (TTFT, seconds), inter-token latency or TPOT (seconds/token), output tokens/sec, throughput requests/sec, input/output token distributions, queue time, memory, GPU utilization, success/abstain, cost/verified resolution. Example 1.2s TTFT + (100−1)×.035s =4.665s approximate generation response; add network/client overhead if not already included. 10 requests/s×4.665s ≈47 concurrent under steady flow (Little's law, matching population). Streaming helps perceived responsiveness but not factual correctness; don't stream unverified consequential facts. Limit context, output and retries; use backpressure, avoid cross-tenant prefix cache and shared session leaks. Test exact model, tokenizer/template, dtype, runtime version, hardware, context sizes and load curves. Do not assume an engine optimized for CV is the correct LLM backend. [Volume 11](../../chapters/11-deployment/README.md) covers inference generally.

Official source reading: [Transformers](https://huggingface.co/docs/transformers/), [PEFT](https://huggingface.co/docs/peft/), [FAISS exact and approximate indexes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes), [Sentence Transformers training losses](https://www.sbert.net/docs/package_reference/sentence_transformer/losses.html), [vLLM](https://docs.vllm.ai/), [LoRA paper](https://arxiv.org/abs/2106.09685), [QLoRA paper](https://arxiv.org/abs/2305.14314), [Attention Is All You Need](https://arxiv.org/abs/1706.03762). Links are reference guidance; optional runtime/vendor examples are not deployment evidence.

[Return to Volume 08](README.md)
