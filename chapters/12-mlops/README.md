# MLOps, security and responsible AI

A model is not finished when training ends.

> **Where is the expansion?** [Read the MLOps foundation guide and code](../../projects/mlops/README.md) and [all volumes](../../EXPANDED_VOLUMES.md). **Volume 12 is incomplete.** MLflow, monitoring, release integration and comprehensive validation have not yet been delivered.

## What you will learn

MLflow, registry, CI/CD, monitoring, automated retraining, canary, rollback, lineage, governance, model cards.

## When to use it

Version data, code, features and artifacts. Monitor drift, delayed labels, calibration and business outcomes. Retraining creates a candidate, not automatic production approval. Sign artifacts, restrict access, audit decisions and segment OT and regulated workloads.

## Industrial example

Shared model portfolio with business-specific validation and approved rollout.

## Try it

[Offline MLOps foundation](../../projects/mlops/README.md): `python -m projects.mlops.lifecycle` and `python -m pytest tests/test_mlops_lifecycle.py`. [Inactive CI teaching examples](../../docs/ci-examples/README.md).

## Architecture

![Reference architecture](../../images/12-mlops.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
