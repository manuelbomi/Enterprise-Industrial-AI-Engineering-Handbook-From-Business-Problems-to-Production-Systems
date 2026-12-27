# Deep learning for sequences and anomalies

Learn useful representations when engineered features are insufficient.


**Expanded engineering labs:** [Volume 04 learning guide](../../projects/sequence_models/README.md) — asset/time-purged fleet benchmark, LSTM/GRU/1D CNN/TCN, TensorFlow/Keras and healthy-only anomaly detection. Each guide includes data contracts, math, annotated implementation, independent evaluation, alternatives, deployment, ROI and exercises. [Measured local evidence](../../reports/volume-03-05-validation.md).

## What you will learn

PyTorch, TensorFlow/Keras, LSTM, GRU, TCN, 1D CNN, dense AE, LSTM AE, VAE, PINN, sensor fusion.

## When to use it

LSTM handles ordered history; CNN captures local patterns; TCN offers parallel causal convolutions. Autoencoders learn normal reconstruction, not failure probability. Train on healthy data and validate thresholds on independent healthy and fault records.

## Industrial example

Motor vibration, hydraulic degradation, battery RUL and multi-sensor anomaly detection.

## Try it

`python -m labs.deep_learning`

## Architecture

![Reference architecture](../../images/04-deep-learning.svg)

## Before production

Define the decision owner, input contract, independent evaluation set, baseline, latency budget, business KPI and rollback plan. Document failure modes and what happens when data or inference is unavailable.

[Return to handbook](../../README.md)
