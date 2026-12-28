# Inference mathematics for engineers

## 1. What does the probability mean?

The output of the teaching MLP is a score in [0,1]. Given the four raw features x, normalize each feature j: z_j=(x_j − μ_j)/σ_j. μ_j and σ_j are train-only mean and standard deviation in the feature's original units; z_j is unitless. At 135 bar with a mean 130 bar and standard deviation 25 bar, z=0.2. Do not normalize against the current live batch; the same asset would get a different answer depending on neighbors.

The network applies affine transformations and ReLU: h=max(0,Wz+b), then sigmoid p=1/(1+exp(−a)), where W and b are trained coefficients, h is unitless hidden activation and a is the logit. For a=−2, p≈0.119. BCE loss penalizes wrong probabilities: −[y log(p)+(1−y)log(1−p)], where y is the binary label. For y=1 and p=0.8, loss is 0.223 nats. This is a mathematical score, not a guaranteed calibrated physical failure probability. Check calibration and label definition with reliability plots, Brier score and event-level data.

A decision threshold t yields review if p≥t. On the validation split minimize C=C_FN FN+C_FP FP, where FN and FP are counts and costs have dollars per event (hypothetical here). At 4 missed cases costing $100 and 481 extra inspections costing $10, C=$5,210. Different costs, staffing or risk change the decision. If probabilities are perfectly calibrated and these are the only incremental costs, the Bayes threshold is C_FP/(C_FP+C_FN)=10/110≈0.091; an empirical threshold can differ because of limited data and miscalibration. The lab searches a predefined grid on validation and freezes t for all runtime comparisons. A review is not an automatically issued work order.

PR-AUC via AP describes precision-recall over thresholds, ROC-AUC measures ranking, Brier is mean (p−y)^2; for p=.8,y=1 the contribution is .04. Expected calibration error estimates weighted bin gaps; in a bin with 20% of records, mean score .25 and outcome frequency .35, contribution=.2×.1=.02. Report subgroup counts, event alert lead time, capacity and false negatives; aggregate ranking cannot establish safety.

## 2. Latency, throughput and queueing

Let total elapsed latency L (ms) = capture/ingest + decode/transform + queue + transfer + compute + postprocess + response/network + operator/system handoff. Example 8+4+7+3+12+2+6+15=57 ms. Measuring only the 12 ms kernel misses most time. Measure from a well-defined clock boundary; if clocks differ estimate uncertainty, skew and timestamp freshness.

Throughput R=N/Δt, N completed items and Δt wall-clock seconds. A batch of 32 rows every 8 ms is 4,000 rows/s at saturation *in that component*. It is not 4,000 independent end-to-end requests/s. If batching waits 10 ms, some items wait longer even when per-row compute is cheap. P95 is the latency below which approximately 95% of measured samples fall; P99 indicates tail, not maximum. Always report sample count, sizes, warm-up, cold start, concurrency, errors and deadline misses separately. 100 samples is not adequate for a precise production P99. A load generator should preserve arrivals even during slow responses (avoid coordinated omission), and distinguish accepted, complete, rejected, expired and missing.

Little's law L_q=λW_q in stable long-run averages, where L_q is mean queue length (items), λ arrival rate (items/s), W_q average queue time (s). At 120 requests/s and average waiting 0.025 s, average queue length is 3. It is not a percentile guarantee; if arrival rate exceeds capacity the queue grows indefinitely unless bounded. For one worker service rate μ=200 requests/s and λ=160, utilization ρ=λ/μ=.8. In ideal Poisson/exponential M/M/1 only, mean system time =1/(μ−λ)=.025 s. Real camera bursts, non-exponential batch service, deadlines, outages and multiple scopes violate the assumptions; simulate with [batching.py](batching.py), then run real load tests.

The simulator's service time S(b)=1+0.35b ms assumed, not measured. For b=1 S=1.35 ms; b=8 S=3.8 ms (≈0.475 ms/row). Partition by scope/model version, bounded pending requests, max wait timer, deadline before response, explicit overload. Do not mix customer's records merely because the shapes match. The simulator gives each key a separate worker; real shared scheduling needs global capacity/fairness and cancellation.

## 3. CPU vs GPU, memory and bandwidth

CPU is often better for single-row tree models, small MLPs, sparse rules, control-plane logic and light batch workloads. GPU excels when the math is large and parallel with adequate batches. A GPU is not automatically faster: kernel launch, PCIe copies, CPU decode/NMS, memory scheduling and queueing matter. Measure device-resident and end-to-end, as [gpu_lab.py](gpu_lab.py) does. GPU operations may be asynchronous; wall-clock timing requires synchronization around the region or CUDA events on the correct stream. Synchronizing each call intentionally measures sequential latency, not overlapped throughput.

Dense matrix multiply A[B,D] times W[D,H] costs roughly F=2BDH floating-point operations (multiply and add), assuming dense values. At B=32,D=H=256, F≈4.19 million FLOPs; output [32,256]. At ideal 100 GFLOP/s, 0.0419 ms compute, ignoring everything else. Minimum float32 resident bytes for input, weight and output M=4(BD+DH+BH); 327,680 bytes at this shape. This excludes workspaces, CUDA context, activation intermediates, caches, allocator fragmentation and model replicas. Measure peak allocated/reserved memory and device total; leave headroom for other workloads. Large models may not fit GPU memory at all.

Minimum bulk transfer time from bytes V (bytes) and sustained bandwidth β (bytes/s) is V/β. For 64 MiB (67,108,864 B) over 8 GB/s, ≈8.39 ms before launch overhead. Minimize transfers through fused preprocessing, pinned host buffers, asynchronous copies and on-device postprocessing where measured and supported. ORT I/O binding and specialized video pipelines avoid needless copies only if the device tensors/providers actually match.

LLM weights can dominate VRAM. For P parameters at b bits, ideal storage P×b/8 bytes excluding metadata; 7 billion ×4/8=3.5 GB decimal. KV cache roughly 2×layers×batch×tokens×kv_heads×head_dim×bytes per element for standard decoder attention. Example 32 layers, batch 1, tokens 2,048, 8 KV heads, head dimension 128, 2 bytes ≈268 MB decimal (256 MiB); actual paging and architecture differ. Prefill throughput and time-to-first-token are distinct from decode tokens/s and inter-token latency. Keep prompts/RAG scope bounded; route exact calculations to SQL/rules, embeddings/LLMs only when useful.

## 4. Quantization, precision and verification

Uniform affine quantization maps floating point x to integer q:
```
q = clip(round(x / s) + z, q_min, q_max)
x_hat = s * (q - z)
```
s is positive scale in original units per quantization step; z is integer zero-point; int8 q_min=-128,q_max=127. If pressure scale=1.5 bar/step and z=-128, x=135 bar maps to q=-38 and reconstructs 135 bar. But if vibration 0.4 and utilization 0.55 share that same raw tensor scale, they may both round to zero. This is why mixed feature units need deliberate design. Away from saturation, rounding error is up to s/2 in the original units. Calibrate on representative operating conditions; count clipping separately. Low saturation does not guarantee high resolution.

- FP32: strong numerical reference; not exact real arithmetic.
- FP16: smaller activations/weights, lower precision/range; validated GPU kernels and accumulators.
- BF16: wider exponent range than FP16 but fewer fraction bits; useful where supported.
- Dynamic INT8: quantize weights offline, activations during inference. Dynamic overhead may outweigh savings.
- Static QDQ: calibrate representative activation ranges, insert quantize/dequantize graph boundaries; provider support determines fused execution. Per-channel weight scales can help.
- Fully integer LiteRT: input and output quantized too. The lab compares raw and normalized-input contracts. Persist approved float normalization parameters and tie to model version when outside graph; the normalized graph expects trained z values, not raw bar/Celsius.
- Distillation: teacher guides smaller student, require same task and independent holdout. Sparsity/pruning: reduction only if runtime kernels use it. Compiled engines depend on target platform and profiles.

Compare absolute error e_i=|p_i^ref−p_i^candidate|. Mean is sum/n and max is worst tested; compare logits/probabilities as appropriate. With p_ref=.51,p_candidate=.49,t=.5, e=.02 but action flips. Report flips, precision, recall, PR-AUC, Brier, cost, per-segment errors and confidence intervals; inspect severe cases. Real defect detection also needs IoU/mAP, pixel/instance metrics and per-product/camera performance. FP32 portable model should match within a specified tolerance, not byte equality. INT8 acceptance is separately approved based on critical cases and robust cost, never an arbitrary universal tolerance.

## 5. Worked design exercise

A line produces 60 parts/min, two cameras each produce 10 frames/s, and review must occur within a hypothetical 100 ms event deadline. Estimate 20 frames/s aggregate; a batch window 30 ms leaves 70 ms for all other work. A CPU rule baseline processes 10 ms/frame on one worker (ideal 100 frames/s), but JPEG bursts and tails matter. If qualified CNN inference needs GPU, profile decode, resize, NMS, transport and PLC-independent handoff; test line-stop/restart, camera blindness and rollback. No result means unknown, not accepted part. A separate validated control system maintains protection regardless of this model.
