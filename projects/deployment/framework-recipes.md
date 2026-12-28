# Framework-specific deployment recipes

**Evidence labels:** locally executed CPU; reference only (commands and configurations require compatible target, reviewed versions, privileges and explicit site authorization). Vendor APIs, SDKs and container tags change. The actual versions used are recorded in the [validation report](../../reports/volume-11-validation.md). No cloud resources, container pulls, drivers, remote services or real machine endpoints are created by the default labs.

## ONNX and ONNX Runtime

ONNX represents a computation graph; the execution provider does the work. Export model in evaluation mode, choose an opset supported by target, freeze nonbatch dimensions for contractual features, inspect I/O and initializers and check graph. An exported ONNX file is still untrusted input; verify provenance and resource bounds before loading. The TorchScript exporter is selected explicitly for the simple model here (legacy, deprecation warning); evaluate modern dynamo export when upgrading.

```python
from projects.deployment.runtimes import Ort
from projects.deployment.data import make_split
# model.onnx must be a locally generated, verified artifact.
runner = Ort("/approved/local/model.onnx")
scores = runner(make_split("test")[0][:8])
```

Actual code: [model.py](model.py), [runtimes.py](runtimes.py). On a validated GPU environment, inspect `onnxruntime.get_available_providers()` before constructing a GPU session; specify provider order, monitor unsupported ops and unexpected CPU fallback. Do not silently use CPU if GPU was an SLO requirement. CUDA/TensorRT execution providers have version compatibility constraints; check driver, toolkit, libraries, ops and provider options. ORT I/O binding can avoid host copies; bind correctly placed tensors, check output allocation and provider compatibility. Compare full pipeline with normal `session.run()` before claiming a speedup. [ORT I/O binding](https://onnxruntime.ai/docs/performance/tune-performance/iobinding.html) · [quantization](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html).

## OpenVINO

```python
from projects.deployment.runtimes import OpenVino
from projects.deployment.data import make_split
runner = OpenVino("/approved/local/model.onnx", hint="LATENCY")
print(runner(make_split("test")[0][:1]))
```

On Intel IPC start with device CPU, fixed input shape/range and latency hint. For independent streams compare throughput hint, asynchronous inference and number of requests. Check supported devices via `ov.Core().available_devices`; do not assume NPU or iGPU supports every graph. The lab sets FP32 inference precision hint; hardware and plugin may affect actual kernels. Measure exact deployment version and test numerical parity. For compiled IR artifacts, verify model XML/BIN pair and provenance. [OpenVINO performance hints](https://docs.openvino.ai/2025/openvino-workflow/running-inference/optimize-inference/high-level-performance-hints.html).

## LiteRT

Use separate converter and interpreter environments. [lite_convert.py](lite_convert.py) translates the trained dense layers to TensorFlow operations, not a generic ONNX → LiteRT converter. Float and full INT8 conversion are tested. For int8, evaluate representative dataset across operating and device regimes; read input/output scale and zero point, quantize and dequantize in code. Raw mixed-scale input performs badly, normalized version improves it. Version the input normalization and graph contract together; the normalized model is not interchangeable with the raw-input model behind an unmodified client. On phones or low-power Linux devices test supported delegates (XNNPACK, appropriate GPU/NPU), memory, battery/thermal behavior, unsupported ops and input resize. On microcontrollers, TFLite Micro/LiteRT for microcontrollers has different runtime/operator constraints, not the desktop interpreter; check actual RAM/flash and compile on target. [LiteRT quantization](https://ai.google.dev/edge/litert/models/post_training_quantization).

## TensorRT: GPU optimization — reference only

TensorRT builds a platform-specific engine from supported graphs. Build engine on approved compatible target (or follow documented compatibility modes); do not assume an engine built on RTX will run on Jetson or across SDK versions. Separate build duration and memory from inference. A dynamic model needs optimization profiles (min, opt, max) and explicit shape bounds; out-of-profile input must be rejected. For our toy model, these are batch dimension 1–64 and fixed 4 columns. Use separate engines for vision dimensions if needed.

First generate a local model repository in a new temporary parent. No service starts.

```bash
LAB_DIR="$(mktemp -d)"
python -m projects.deployment.prepare_repository "$LAB_DIR/model-repository"
# On qualified NVIDIA target ONLY: inspect trtexec --help for version.
# Example TensorRT 10-style CLI; this was not executed here.
trtexec --onnx="$LAB_DIR/model-repository/hydraulic_risk/1/model.onnx" \
  --saveEngine="$LAB_DIR/risk.fp16.engine" \
  --minShapes=telemetry:1x4 --optShapes=telemetry:8x4 --maxShapes=telemetry:64x4 --fp16
trtexec --loadEngine="$LAB_DIR/risk.fp16.engine" --shapes=telemetry:8x4
```

Check actual engine precision, fallback layers, memory and error cases; trtexec generated inputs are performance diagnostics, **not** the validation data. Export the identical held-out arrays and reference scores and run engine with correct bindings, contiguous tensors, CUDA stream and buffer lifetimes; use target TensorRT Python API for the installed version. Compare decision flips, calibration, subgroup metrics, latency at min/opt/max and unsupported shapes. Explicit INT8 QDQ requires properly calibrated graph and target support; FP16 flag alone does not establish numerical acceptance. Benchmark warm/cold, transfer/no transfer and batch size; use Nsight Systems/Compute if permitted. Keep engine hash, build config, driver/SDK and target hardware ID. [Dynamic shapes](https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/work-dynamic-shapes.html) · [support/compatibility](https://docs.nvidia.com/deeplearning/tensorrt/latest/getting-started/support-matrix.html).

## DeepStream: video systems — reference only

YOLO is a detector family; DeepStream is an NVIDIA optimized multi-stream processing pipeline that can *host* a compatible detector. It handles decode, batching, inference integration, tracking and metadata. For four cameras on a line, start with one prerecorded synthetic test source, known frames and correct model parser. Configure the installed version (DeepStream 7.1 reference) for camera sources, memory layout, inference engine, input color/scale, batch shape, tracker, output metadata and a sink. Example design:

```text
source A -> decode -> queue -> mux sink_0
source B -> decode -> queue -> mux sink_1
nvstreammux -> nvinfer (approved compatible detector/parser)
            -> nvtracker (optional, per camera IDs)
            -> metadata quality gate -> review queue and metrics
            -> fakesink (offline lab)
```

In the SDK sample application, edit a copy of the shipped example with local file URIs and fakesink, never plant camera credentials. Set streammux batch size to number of sources for the chosen scheduling policy; specify timeouts and model batch support. Set inference unique IDs, model engine/config file, class labels, parser and network type for the actual model. Do not treat any YOLO export as a drop-in TensorRT network; validate NMS, coordinates/letterbox, BGR/RGB, normalization, versioned parser and output shape. On target, compare source frames vs emitted decisions, per-camera P95/P99, FPS and drops, NVDEC saturation, end-to-end delay, tracker ID switches, blind/occluded cameras, reconnection and safe manual path. Never assume tracker metadata is a safety PLC signal. Actual [OpenCV camera fixture](vision_pipeline.py) tests ingestion/identity/age and a transparent defect rule, not DeepStream accuracy. [DeepStream 7.1 reference app](https://docs.nvidia.com/metropolis/deepstream/7.1/text/DS_ref_app_deepstream.html).

## Triton — reference server, actual client construction

Triton is a dedicated model server with gRPC/HTTP protocol, backend-specific model execution, metrics, schedulers and model versions. Use private network/internal identity gateway. Dynamic batching trades queue delay for throughput; max queue and timeout, version policy, per-tenant separation and data governance. [config.pbtxt](recipes/config.pbtxt) corresponds to this model's FP32 [B,4] and [B,1]; dims omit the leading batch dimension when max_batch_size>0. CPU instance group avoids assuming GPU. For TensorRT backend use separate reviewed engine format and config. Repository layout:

```text
model-repository/
  hydraulic_risk/
    config.pbtxt
    1/model.onnx
```

```bash
python -m projects.deployment.recipes.triton_client
# The above constructs the real client tensor, no network.
# On an approved isolated host, after selecting a compatible pinned Triton
# server image digest and reviewing its license and security:
# run server with read-only repository and explicit approved model control,
# listen on loopback only (publish 127.0.0.1:8000, no public metrics/gRPC).
# Then explicitly opt in to the loopback-only client:
python -m projects.deployment.recipes.triton_client --local-server
```

No Triton server is included or executed. The raw model endpoint does not perform the advisory policy or per-asset authorization; only synthetic data in isolated lab, gateway for enterprise. Test model metadata/readiness, inference errors, queue rejection, batch sizes and versions; compare actual outputs to reference and check server metrics (queue, compute, request failures). [Triton architecture](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/architecture.html) · [metrics](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/metrics.html).

## Docker, Kubernetes and KServe — reference only

[Dockerfile.example](recipes/Dockerfile.example) shows a nonroot local simulation, not a serving image. Real release: use approved base digest, hash-locked wheels, build in approved network, scan images/SBOM, sign, no secrets in layers, read-only filesystem, least privileges, resource caps, image provenance and target acceptance. Do not use arbitrary `latest` tags. The fixture container runs the batching simulation only.

[Kubernetes deployment template](recipes/kubernetes.example.yaml) illustrates probes, resource requests/limits and internal service with ingress/egress policy (requires supporting CNI); image intentionally nonexistent. Real deployment needs verified image, dependencies/secret mounts and authorized model distribution; adapt network policies deliberately, preserve default deny. Startup probe shields slow load; readiness means approved nonexpired model; liveness detects hung process, not transient upstream database outages. GPU variant requests supported device-plugin resource (e.g. nvidia.com/gpu: 1), driver/device plugin and approved node scheduling. Probe and HPA design must account for queue/cold start/latency and GPU saturation, not CPU alone. [Kubernetes probe documentation](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/).

[KServe InferenceService](recipes/kserve.example.yaml) is CRD syntax reference for a private approved ONNX model runtime, **not** an already configured endpoint. Cluster admins must check installed KServe CRDs, supported runtime/backend, storage initializer IAM, network policy, ingress/authorization and serving mode. Require explicit immutable artifact, approved release and raw V2 endpoints behind policy. V2 inputs include name, shape, datatype and data; validate metadata/model version; a KServe resource cannot guarantee the model format is supported. Avoid autoscale-to-zero when cold start exceeds decision deadline. Inspect rollout health, cost and response metrics; test shadow/canary and rollback before production. [Inference V2 protocol](https://kserve.github.io/website/docs/concepts/architecture/data-plane/v2-protocol).

## RTX 4070 laptop + WSL development

For personal WSL Ubuntu on Windows use the Windows WSL-compatible NVIDIA driver; do not install a separate Linux display driver inside WSL as a replacement. Verify host driver/WSL version, check GPU visibility with `nvidia-smi` (where available), PyTorch `torch.cuda.is_available()` and device name, then select compatible CUDA user-space toolkit and PyTorch/ORT/TensorRT build for the task. Python environment and driver compatibility matter more than the maximum CUDA version printed by nvidia-smi. Keep CPU and GPU envs separate. Run `python -m projects.deployment.gpu_lab --device cuda` only on your own approved machine. Compare batch sizes and device transfer timings. DeepStream support depends on SDK, OS/WSL/container configuration; don't assume every desktop installation supports all camera/video paths. [NVIDIA CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html).

## Cloud documentation for design review

- [Amazon SageMaker inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model.html)
- [Azure ML managed online endpoint network isolation](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-secure-online-endpoint?view=azureml-api-2)
- [NIST SP 800-82 Rev. 3 OT security](https://csrc.nist.gov/pubs/sp/800/82/r3/final)

Review current official support before using recipes. No services or cloud fees are incurred by the handbook.
