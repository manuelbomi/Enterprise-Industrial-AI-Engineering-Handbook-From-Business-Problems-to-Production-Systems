# MLOps, security and responsible AI

A model is not finished when training ends.

## What you will learn

MLflow, registry, CI/CD, monitoring, automated retraining, canary, rollback, lineage, governance, model cards.

## When to use it

Version data, code, features and artifacts. Monitor drift, delayed labels, calibration and business outcomes. Retraining creates a candidate, not automatic production approval. Sign artifacts, restrict access, audit decisions and segment OT and regulated workloads.

## Industrial example

Shared model portfolio with business-specific validation and approved rollout.

## Try it

`See .github/workflows/ci.yml and examples/optional-recipes.md`

## Architecture

![Reference architecture](../../images/12-mlops.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
