# Inference runtimes and serving

Training and serving are different jobs.

**Expanded Volume 11:** [Open the complete deployment guide](../../projects/deployment/README.md) with executable CPU labs, mathematical foundations, frameworks, diagrams, industrial selection, architecture, deployment fault handling, ROI and evidence.

## What you will learn

ONNX, ONNX Runtime, TensorRT, OpenVINO, DeepStream, Triton, LiteRT, KServe, FastAPI, Docker.

## When to use it

ONNX is a representation; ORT executes it; TensorRT targets NVIDIA; OpenVINO targets Intel; DeepStream handles video pipelines; Triton serves models; KServe manages Kubernetes serving; LiteRT targets small devices. Benchmark end-to-end latency, accuracy and energy.

## Industrial example

Edge inspection, offline equipment monitoring, centralized APIs and nightly batch forecasts.

## Try it

[Portable runtime and serving labs](../../projects/deployment/README.md#4-run-from-repository-root) · [Optional recipes](../../examples/optional-recipes.md) · [Measured validation](../../reports/volume-11-validation.md)

## Architecture

![Reference architecture](../../images/11-deployment.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
