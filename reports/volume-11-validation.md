# Volume 11 — observed local validation (2026-12-28)

All examples use synthetic observations or synthetic camera data. No GPU, industrial device, real factory, cloud, container, deployed Triton server or KServe cluster was available. No industrial safety, ROI or provider superiority is established. Release recipes are inactive. No GitHub Actions required.

## Environment and reproducibility

Linux x86-64 (kernel 6.18.64, glibc 2.41), Python 3.12, local CPU, 2 configured intra-op threads and BLAS threads. PyTorch 2.16.0+cpu; NumPy 2.2.6; ONNX 1.24.0 (opset 17); ONNX Runtime 1.32.0; OpenVINO 2026.5.1; TensorFlow CPU 2.22.1 isolated converter; LiteRT 2.5.0; OpenCV 5.1.0; Cryptography 50.0.0; Triton client 2.76.0. No assertion of production support on any other platform. See [environment and commands](../projects/deployment/README.md#4-run-from-repository-root). Local timing is shared-host, single synchronous process, not hardware qualification. GPU command explicitly errors if requested and unavailable.

Commands actually run: `python -m projects.deployment.model`, `runtimes`, `litert_lab --converter-python ... --converter-pythonpath ...` (isolated TF dependencies), `batching`, `gpu_lab`, `vision_pipeline`, `service_demo`, Triton client request construction and local model repository generation (no server); `python -m pytest tests/test_deployment_projects.py -q`.

## 1. Same model and independent test split

Train 1,600 (seed 1101), validation 400 (1102), calibration 256 (1103), test 800 (1104), model fit seed 712. Each is independent fictitious asset observations. Prevalence 21.625% (173 positive), not a real failure rate. Train preprocessing/weights, validation threshold, representative calibration ranges, test evaluation. Logistic baseline threshold independently selected on same validation rows. Both cost functions assume $100/miss, $10/extra review, not field cost.

| Model | PR-AUC (AP) | ROC AUC | Brier | Threshold | Precision | Recall | FN | FP | Assumed cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Logistic regression | .641 | .845 | .119 | .04 | .284 | .977 | 4 | 427 | 4,670 |
| Small Torch MLP | .625 | .813 | .127 | .02 | .260 | .977 | 4 | 481 | 5,210 |

The simpler baseline wins on this data. Use the MLP specifically to study neural portability and precision; do not recommend it for maintenance based on these results.

### Runtime comparison

All variants compare with the frozen MLP on the **same 800 rows** and use t=.02. Actual graph export is 8 nodes, 10,939 bytes. Runtime bytes represent input file, not compiled-memory footprint. ORT INT8 and static QDQ are distinct optimizations. Local LiteRT normalized INT8 uses train-only statistics before the quantized graph (changed model input contract).

| Variant | Bytes | Max absolute probability error | Flips | Assumed cost | Batch-1 P95 ms | Batch-64 rows/s |
|---|---:|---:|---:|---:|---:|---:|
| ORT FP32 | 10,939 | 0.000000119 | 0 | 5,210 | .028 | 1,647,566 |
| OpenVINO FP32 | 10,939 | 0.000000417 | 0 | 5,210 | .123 | 619,151 |
| ORT dynamic INT8 | 8,120 | .0282 | 2 | 5,210 | .052 | 971,529 |
| ORT static QDQ | 8,774 | .0501 | 16 | 5,070 | .033 | 1,309,541 |
| LiteRT FP32 | 11,792 | 0.000000238 | 0 | 5,210 | .053 | 827,864 |
| LiteRT raw INT8 | 7,496 | .8837 | 141 | 6,090 | .061 | 704,238 |
| LiteRT normalized INT8 | 7,160 | .0496 | 13 | 5,100 | .341 | 866,080 |

100 sequential warm calls per batch size (1,8,32,64), 15 warmups each. Validation and result copy included, no cloud/network/queue. Init measured separately for ORT/OpenVINO. Tiny graph and CPU timings are sensitive to scheduling; normalized INT8 P95 illustrates noise. P99 of 100 observations is not production evidence. Throughput counts rows in one local batch call, not requests per second. Neither lower assumed test cost for some quantized variants nor lower file size authorizes a policy change; measure independently on target holdout, critical segments and operational data. Raw int8 shared-scale loss is severe despite low saturation. Normalizing inputs reduces flips substantially, not to zero.

Raw logs: [runtime JSON](volume-11/runtime-benchmarks.json) · [LiteRT JSON](volume-11/litert-benchmarks.json) · [SVG](../projects/deployment/quantization-results.svg). Raw outputs preserve metrics, timing, error and saturation.

## 2. Additional actual and simulated results

- [CPU matrix timing](volume-11/gpu_lab.json): 32×256 by 256×256 FP32, 100 calls; resident P95 .048 ms, host-to-device-and-back P95 .065 ms (CPU only, no actual GPU copies). No GPU claim. Minimum tensor bytes 327,680; excludes runtime.
- [OpenCV synthetic JPEG](volume-11/vision_pipeline.json): 100 frames, obvious artificial dark defect, precision 1 / recall 1, local decode P95 .299 ms, preprocessing/rule scoring P95 .552 ms. No real camera/lighting/line throughput validation; no deep detector trained here.
- [Queue simulation](volume-11/batching.json): explicitly hypothetical service time 1+0.35b ms. 100 arrivals, isolated per-scope workers. Single-item policy completed 37, rejected 16, expired 47; max batch 8 and wait 3 ms completed 100 with simulated P95 6.1 ms. This is arithmetic simulation, not runtime measurement.
- [Signed ASGI demo](volume-11/service-demo.json): readiness 200, versioned advisory, missing token 401, wrong asset 403, stale 422. No network listener. Model verification uses in-memory bytes, fake model scope and ephemeral key; no claim of real IAM, persistent anti-rollback, trusted clock or parser sandbox.

## 3. Tests and review

Targeted Volume 11 command: **34 passed, 4 warnings in 10.36 s**, no skips. Coverage: contract/splits, FP32 ORT/OpenVINO parity and actual quantized graphs, signature/digest/key/scope/version/expiry rejection, local fenced activation, scoped ASGI and stale/future/range/body/duplicate-field failures, expired-during-inference and invalid output, queue disposition and deadlines, OpenCV camera duplicate/corrupt/stale handling, CPU matrix and actual Triton request construction. Warnings: legacy Torch exporter and future pytest/Starlette API changes; document version and reassess on upgrade. Actual LiteRT FP32/INT8/normalized conversion/inference tested by complete separate executable run, not counted as unit tests.

**Cross-volume regression:** previous Volume 10 main had 164 passing tests. The aggregate rerun was interrupted after progress output by the environment blocking an unexpected Google Analytics request with unknown payload. No aggregate PASS is claimed; do not authorize telemetry blindly. The new targeted tests passed independently. No prior executable paths modified. Before another all-volumes run, identify the dependency responsible and obtain an approved offline test environment/configuration. No external analytics authorization was requested or supplied.

## 4. Remaining acceptance gaps

No actual CUDA, TensorRT engine/GPUs, DeepStream/target cameras, Triton server, KServe/Kubernetes, Docker, AWS/Azure endpoints or real site deployments tested. No formal threat model audit, production IAM/TLS, distributed durable activation, secure artifact packaging/rotation or parser isolation, field calibration, target heat/load/fault recovery, operational labels, safety certification or production ROI. Vendor recipes are purposefully explicitly reference-only and include target acceptance steps. All examples are advisory; independent site protection and approval remain mandatory.
