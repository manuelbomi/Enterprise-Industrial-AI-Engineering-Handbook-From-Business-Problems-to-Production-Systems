# Signals, IoT and predictive maintenance

A sensor stream is not a spreadsheet until you summarize it.


**Expanded engineering labs:** [Volume 03 learning guide](../../projects/signal_iot/README.md) — spectral features, stateful filtering, order tracking, wavelets, physics and event-time stream-window simulation. Each guide includes data contracts, math, annotated implementation, independent evaluation, alternatives, deployment, ROI and exercises. [Measured local evidence](../../reports/volume-03-05-validation.md).

## What you will learn

CAN/J1939, MQTT, FFT, RMS, kurtosis, rolling statistics, order tracking, hydraulic efficiency, Kalman filtering, anomaly detection.

## When to use it

Use FFT for stationary vibration windows; order tracking for changing RPM. Compute pressure differential times flow / 600 for hydraulic kW. Join telemetry to future failure labels with adequate follow-up. Separate known failure classification, unknown anomaly detection and censored RUL.

## Industrial example

Fleet pump monitoring: edge features → risk service → maintenance review; no model overrides safety controls.

## Try it

`python -m labs.statistics_signals`

## Architecture

![Reference architecture](../../images/03-signals-iot.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
