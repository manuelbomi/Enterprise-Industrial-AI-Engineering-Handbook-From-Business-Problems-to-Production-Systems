# Cloud, edge and accelerator deployment runbooks

Use approved access, namespaces and read-only diagnostics. Commands below are illustrative and were not run against any enterprise infrastructure. Avoid exporting logs with credentials or confidential content. Never change production cluster settings from a reference handbook.

| Symptom | Inspect | Alternatives / safe recovery gate |
|---|---|---|
| Import or ABI mismatch | interpreter, package lock, OS/architecture, wheel ABI, driver/runtime compatibility | isolated environment; repeat known fixture; no blanket reinstall |
| ONNX export mismatch | opset, dynamic shapes, dtype, preprocessing, provider list, output names | native runtime baseline, supported ops, versioned export; aligned parity and decision threshold |
| NVIDIA GPU OOM | allocated vs reserved memory, batch/input shape, concurrent streams, decode buffers, device allocation | measured batch/shape/concurrency tradeoff; qualify TensorRT; do not assume GPU faster |
| Intel / CPU saturation | thread pools, NUMA, CPU quota, OpenVINO device/provider, queue | cap concurrency, compare ORT/OpenVINO, benchmark actual hardware |
| LiteRT bad INT8 outputs | scale/zero-point, normalization, representative calibration, operator support | float baseline, correct quantization and on-device validation |
| DeepStream missed frames | decode throughput, timestamps, stream reconnects, batch timeout and source ID | bounded frame age, per-stream monitoring, approved review on missing frames |
| Triton timeout | model instance, dynamic batching, queue time, model readiness and device memory | compare direct runtime vs server; preserve deadline and tenant scope |
| KServe pods unready | events, readiness, resource requests, model fetch auth, revision and cold start | approved rollback only if still authorized; verify declared resource and actual model |
| Cloud cost spike | request count, token/compute, replicas, egress, idle capacity and billing allocation | batch/routing, smaller model, caching by authorized scope; measure cost per good decision |
| Edge disconnected | release expiry, clock integrity, offline queue and reconnect conflicts | explicit approved degraded mode; isolate stale output; reconcile on reconnect |

### Read-only examples
~~~bash
python -m pip --version
python -c "import onnxruntime as ort; print(ort.get_available_providers())"
nvidia-smi
# Only in a specifically authorized Kubernetes context/namespace:
kubectl config current-context
kubectl get pods -n APPROVED_NAMESPACE
kubectl describe pod APPROVED_POD -n APPROVED_NAMESPACE
~~~

Never paste production logs into public issue trackers. Verify device-specific versions against official documentation: [ONNX Runtime](https://onnxruntime.ai/docs/), [TensorRT](https://docs.nvidia.com/deeplearning/tensorrt/), [DeepStream](https://docs.nvidia.com/metropolis/deepstream/), [Triton](https://docs.nvidia.com/deeplearning/triton-inference-server/), [Kubernetes troubleshooting](https://kubernetes.io/docs/tasks/debug/), [OpenVINO](https://docs.openvino.ai/), [LiteRT](https://ai.google.dev/edge/litert). These are reference links, not evidence of a live deployment.

### Latency and load measurement

Record device, driver, model hash, batch, input dimensions, concurrency, warm-up, timing boundaries, sample size, errors/timeouts, throughput, p50/p95/p99 and memory. Measure acquisition, decode, preprocessing, queue, transfer, inference, postprocessing and response end to end. Stage percentiles cannot generally be summed into the end-to-end percentile; correlate trace IDs and measure per-request totals. A healthy throughput figure achieved by dropping frames is not an acceptance result.

For details and measured CPU comparisons see [Volume 11](../deployment/README.md). For release and evidence management see [Volume 12](../mlops/README.md).
