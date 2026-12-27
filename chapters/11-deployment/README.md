# Inference runtimes and serving

Training and serving are different jobs.

## What you will learn

ONNX, ONNX Runtime, TensorRT, OpenVINO, DeepStream, Triton, LiteRT, KServe, FastAPI, Docker.

## When to use it

ONNX is a representation; ORT executes it; TensorRT targets NVIDIA; OpenVINO targets Intel; DeepStream handles video pipelines; Triton serves models; KServe manages Kubernetes serving; LiteRT targets small devices. Benchmark end-to-end latency, accuracy and energy.

## Industrial example

Edge inspection, offline equipment monitoring, centralized APIs and nightly batch forecasts.

## Try it

`See examples/optional-recipes.md`

## Architecture

![Reference architecture](../../images/11-deployment.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
