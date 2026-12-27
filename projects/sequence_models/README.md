# Volume 04 — Deep learning for sensor sequences and anomalies

A fleet engineer has daily temperature, pressure, vibration and duty cycle.
Does an LSTM make sense? Maybe, if order and history improve decisions beyond
a trailing mean, trend or boosted tree. The purpose of this lab is to measure
that choice, not declare all industrial signals deep-learning problems.

![Sequence and anomaly architecture](architecture.svg)

## Run on CPU (separate environments)

~~~bash
# In a venv, install a matched PyTorch build from pytorch.org/get-started/locally,
# then install the CPU-first requirements. No pretrained weights.
python -m pip install -r requirements-sequences.txt
python -m projects.sequence_models.benchmark
python -m projects.sequence_models.anomaly
python -m pytest -q tests/test_sequence_projects.py
# Independent TensorFlow/Keras venv:
python -m pip install -r requirements-tensorflow.txt
python -m projects.sequence_models.keras_lstm
~~~

See [data.py](data.py), [benchmark.py](benchmark.py), [anomaly.py](anomaly.py),
[keras_lstm.py](keras_lstm.py) and [observed metrics](../../reports/volume-03-05-validation.md).
Torch CPU and TensorFlow CPU actually ran; GPU/multi-device performance
was not measured. If CUDA is needed, inspect driver/library compatibility
and use an isolated environment; no GPU is necessary for the examples.

## 1. Define the outputs first

| Problem | Input | Output | Train labels |
|---|---|---|---|
| Failure risk | sequence before decision | probability in next H days | verified future events |
| Condition classification | vibration trace | current state class | matching inspection |
| Forecast | past sensor values, known future covariates | future values/quantiles | future observations |
| Anomaly | healthy reference, current window | deviation score | normal data; abnormal cases for evaluation |
| RUL | lifetime/condition history | distribution of remaining lifetime | censored and observed failures |

A point estimate of RUL cannot substitute for a reliability distribution.
For repairable systems, time since last repair, multiple events and
censoring matter. Start with Weibull/survival (Volume 01), engineered
features (Volume 03) and traditional ML (Volume 02). Never label a surviving
asset as failed merely because observation ended.

## 2. Dataset and leakage control

Synthetic fleet: 120 assets × 180 days × four channels (temperature °C,
pressure bar, vibration mm/s, load fraction). Latent wear and a stochastic
hazard produce failures; simulated repair resets wear. The generated
values are not real thresholds. Input tensor X has shape [N,24,4] with
24 days of history through decision day t. Target y=1 if any failure occurs
in days t+1 through t+5, else 0. Exclude a failure already observed today;
only include complete follow-up. Mask missing channels and use valid operating
state when adapting to real assets. Do not insert future repair fields.

| Fold | Asset IDs | Decision days | Purpose |
|---|---|---|---|
| Train | 0–59 | 23–51 | Fit scaler and models |
| Tune | 60–79 | 80–93 | Pick neural checkpoint |
| Policy | 80–99 | 122–135 | Select threshold/cost |
| Test | 100–119 | 164–174 | Final untouched evaluation |

Every group's first input window follows prior group's last label day.
Disjoint assets and times make this a transfer stress test. The windows
within a fold overlap; uncertainty intervals should cluster/bootstrap
at the asset or event level. The scaler uses training history only and
float64 accumulation before converting to float32 tensors. No random
row splitting of a fleet.

## 3. Model foundations and alternatives

A logistic baseline learns z=b+w·x, sigmoid(z)=1/(1+exp(-z)).
With z=1, p=.731. Summary features (last, mean, SD, trend) fed to
logistic/XGBoost preserve important engineering context cheaply.
Deep learning learns transformations jointly with labels; more parameters
demand more training signal and careful regularization.

**LSTM.** For time step t, input x_t (normalized channels), previous hidden
h_(t−1) and cell c_(t−1), sigmoid gates f,i,o and tanh candidate g:

    f_t=σ(W_f[x_t,h_(t−1)]+b_f)
    i_t=σ(W_i[x_t,h_(t−1)]+b_i)
    g_t=tanh(W_g[x_t,h_(t−1)]+b_g)
    c_t=f_t*c_(t−1)+i_t*g_t
    o_t=σ(W_o[x_t,h_(t−1)]+b_o)
    h_t=o_t*tanh(c_t)

Weights W,b are learned; gates and states are dimensionless; * is
elementwise multiplication. If prior cell=.8, forget=.9, input=.2 and
candidate=.5, new cell=.82; output=.7 gives hidden≈.473. Cell state can
carry long-term wear, but recurrence consumes steps serially, has memory
requirements, may forget or overfit. Recurrent state must reset at asset
changes or gaps; this lab reinitializes for each independent window.

**GRU.** Reset and update gates replace the separate cell. With convention
h_t=(1−z)*candidate+z*h_(t−1), z=.8, old=.5 and candidate=.1, new=.42.
Some libraries reverse the update-gate notation; read the implementation.
GRUs typically have fewer recurrent parameters; compare speed and metrics,
not just architecture names.

**1D CNN.** Learned kernel slides over temporal data. For one channel,
y_t=Σ_j w_j x_(t−j)+b. Kernel [1,−1] on consecutive samples 6,4 gives
a difference 2 with suitable lag ordering. Convolution is translation
equivariant; channel mixing uses multiple kernels. Pooling summarizes
local patterns but may lose exact timing. The lab's symmetric convolution
is valid for a completed past window, not a streaming prefix output.

**Temporal convolution network (TCN).** Causal left padding, dilations
(1,2,4,8) and residual connections. One conv with kernel k=3 and
dilation d=4 sees lags 0,4,8. A stack has receptive field
R=1+(k−1)Σd=31 samples for those four blocks. No future inputs enter
previous activations. TCNs parallelize better across time during training,
but receptive field/context and padding need design. The test changes
future inputs and verifies unchanged earlier output.

**Other alternatives.** Long-context transformer/TFT for structured
forecasting, state-space models for long streams, physics-aware features,
HMMs for health modes, survival/AFT models for time-to-event. Model
choice depends on data volume, latency, label coverage and physical meaning.

## 4. Training walkthrough

PyTorch input is [batch,time,channels]; Conv1d receives [batch,channels,time]
after transpose. Final hidden state or pooled representation feeds a single
logit. BCEWithLogitsLoss combines sigmoid and stable cross-entropy.
For binary outcome y=1, p=.8, loss −ln(.8)=.223; for p=.2 loss=1.609.
Optimizer Adam updates weights from gradients, batch=64, maximum 10
epochs; gradient clipping bounds exploding gradients. Save in-memory
best checkpoint determined by tune AP only. No weight artifacts committed.

TensorFlow/Keras counterpart uses a 24-unit LSTM, Dense(1), BCE from logits
and explicit shuffled minibatches. Same folds and horizon, but library
initialization/optimization differ; this is a teaching comparison, not
a claim that one framework is universally faster. Test AP, ROC-AUC,
raw Brier and intervention precision/recall. Probability calibration is
a separate future fold; scores are **not** automatically calibrated.
Report class prevalence and monitor lagging outcomes. Do not select the
winning architecture after repeatedly inspecting the same test data.

~~~
model.train() -> forward -> loss -> backward -> optimizer.step()
model.eval()  -> no_grad -> raw logits -> sigmoid -> review threshold
~~~

In real applications store training-data snapshot, feature and model
version and cutoff; alert thresholds may have separate owner approval.
Suppose a maintenance inspection costs $250, failure loss $8,000 and
assumed effectiveness .6. Break-even p=250/(8000×.6)=.0521.
The policy chooses threshold on validation; multiple overlapping windows
may refer to one event, so row-level scenario value is **not fleet ROI**.
Deduplicate and evaluate unique failure events, false work orders and
lead time; use an approved learning pilot before claiming savings.

## 5. Healthy-only anomaly detection

A normal-only model estimates a representation of acceptable operating
conditions. For encoder e, decoder d and standardized window X, score
s=mean((X−d(e(X)))²). If a three-value original [1,0,1] reconstructs
as [.8,.1,.9], MSE=(.04+.01+.01)/3=.02. A bottleneck forces compression,
but an expressive model can also reconstruct anomalies. Train without
fault labels and compare linear PCA reconstruction, Isolation Forest
(short random partition paths), dense AE (8 latent values) and LSTM AE
(16 hidden values repeated into decoder). Anomaly examples have a
cross-channel localized shift, 500 pure healthy training windows,
180 threshold-validation and 240 test windows. These are different
simulated assets; noise increases across cohorts.

Choose threshold as 95th percentile of **healthy** validation scores.
A score above it is review-worthy. 5% false-alarm target assumes stable,
representative normal distribution. Evaluate test FPR, recall, AP and
ROC-AUC. Anomaly score is not p(failure) and Brier is not applicable.
A score of .7 in a normalized embedding is not “70% risk.” In a fleet
with 1000 normal windows per day, 5% false alarms = 50 daily flags;
capacity and alert grouping matter. Validate by operating regime;
known faulty assets must not enter healthy training. Drift in noise
can severely inflate FPR even with near-perfect ranking.

**VAE / physics-informed extensions:** VAE learns a distribution over
latent z; reconstruction loss plus KL divergence from a prior balances
fidelity and regularity. For a unit Gaussian posterior equal to prior,
KL=0; nonzero mean/variance deviations add penalty. Validate anomaly
scoring because likelihood may rank unusual inputs unexpectedly.
PINN adds weighted physical residual to data loss: if standardized
data MSE=.04 and normalized balance residual squared=.09 with λ=.5,
total=.085. Normalize residual units, choose weights on validation, and
avoid imposing incorrect physics. These are reference extensions, not
tested VAE/PINN experiments in this batch.

## 6. Deployment decisions

- CPU batch: daily 24-day windows can use engineered features + boosted
  trees or compact LSTM, a scheduled job and human CMMS review.
- Edge: high-rate waveforms may favor 1D CNN/TCN with bounded batch,
  state and quantization validated on the hardware target; keep safety
  controller independent. Avoid raw cloud video/signal transfer when
  on-device features suffice.
- GPU: large fleets/batches, complex multimodal models or model training.
  Use measured throughput/latency and cost; prefer CPU if sufficient.
- Export only trusted model artifacts, normalization and schema as an
  atomic version from registry. Benchmark Torch/ONNX/ORT, TensorFlow/LiteRT
  or TensorRT on representative inputs with tolerances and fallback.
  Deployment conversions are covered further in Volume 11; this is not a
  claim that the models were exported or run on embedded hardware.

Monitor missing channels, distribution by speed/load, label availability,
alert frequency and thresholds, precision and event lead time. If normalizer
or model schema mismatches, suppress automated recommendation and use
validated rules/manual plan. Roll back the bundle and record incident.
Do not use language models to process numerical sequences simply because
they accept tokens; they may summarize verified results.

## 7. Exercises and troubleshooting

1. Input of shape (16,24,4) becomes (16,4,24) for Conv1d.
2. Kernel=3, dilation=4 spans 9 samples from current to oldest lag.
3. A negative label needs five verified follow-up days. A censored last
   window cannot be assumed negative.
4. If a GRU beats an LSTM in AP but its work-order policy has inferior
   capacity/cost, compare calibrated policy and uncertainty, not just AP.
5. If PCA anomaly AP≈1 but FPR grows under new noise, investigate sensor
   changes and representative healthy validation; don't tune on final test.
6. If training loss rises, inspect scaling, label imbalance and learning
   rate; if shape fails, check batch/time/channel and dtype. A model can
   accurately learn synthetic wear without generalizing to real machinery.

References: [PyTorch LSTM](https://pytorch.org/docs/stable/generated/torch.nn.LSTM.html),
[Keras recurrent layers](https://keras.io/api/layers/recurrent_layers/),
[scikit-learn anomaly detection](https://scikit-learn.org/stable/modules/outlier_detection.html).
Consider NASA C-MAPSS, UCI hydraulic system data and CWRU bearing data with
their terms, documented failure semantics and proper grouped validation.
