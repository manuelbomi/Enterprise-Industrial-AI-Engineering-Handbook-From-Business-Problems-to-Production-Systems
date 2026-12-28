# Demand forecasting and uncertainty

A forecast is not a purchase order.

## Full learning volume

Start with [Volume 06: Forecasting and probabilistic analytics](../../projects/forecasting/README.md). Includes mathematical explanations, commented runnable code, five synthetic demand regimes, rolling backtests, joint uncertainty, actual framework execution, deployment patterns, economic simulation, architecture/diagnostics, practice and troubleshooting. See [measured results](../../reports/volume-06-validation.md).

## What you will learn

Croston, SBA, TSB, SES, Holt, Holt-Winters, SARIMA, Prophet, DeepAR, N-HiTS, TFT, Darts, PyTorch Forecasting, StatsForecast.

## When to use it

Croston separates demand size and intervals; SBA corrects bias; TSB updates occurrence each period. DeepAR samples autoregressive trajectories; N-HiTS predicts horizons with multiscale interpolation; TFT combines static and time-varying covariates with attention and gating. Use rolling origin validation and avoid MAPE on zeros.

## Industrial example

Aftermarket pumps, seasonal snow equipment, obsolete controllers and installed-base demand.

## Try it

`python -m labs.forecasting`

## Architecture

![Reference architecture](../../images/06-forecasting.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
