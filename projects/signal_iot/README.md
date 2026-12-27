# Volume 03 — Industrial signals, telematics and condition monitoring

A maintenance lead says, “The motor is vibrating more than usual. Is it
actually deteriorating, or did speed, load or mounting change?” Before
training a neural network, establish what the sensor measures and what action
follows. A fault-screening signal may justify inspection; it is not a certified
fault diagnosis, future failure probability, or machine-control signal.

![Signal processing architecture](architecture.svg)

## Run the labs

From repository root, install the core requirements (includes PyWavelets):

~~~bash
python -m pip install -r requirements.txt
python -m projects.signal_iot.spectral
python -m projects.signal_iot.physics
python -m projects.signal_iot.event_windows
python -m pytest -q tests/test_signal_iot.py
~~~

These use artificial signals, independent simulated fleet cohorts and a
local event-time simulation. No equipment connection, Kafka broker, vendor
CAN database or cloud account is required. See the [measured report](../../reports/volume-03-05-validation.md).

## 1. Establish a measurement contract

A condition-monitoring application has several clocks and units:

| Field | Example | Why it exists |
|---|---|---|
| asset_id, sensor_id, mount axis | synthetic pump, accelerometer X | Identify the physical source |
| event_id, sequence_number | gateway-issued stable ID | Deduplication, missing-packet detection |
| timestamp_ms, sample_rate_hz | UTC epoch ms, 2048 Hz | Correct time/order and spectrum |
| acceleration_m_s2 | SI acceleration | Never mix acceleration with vibration velocity |
| rpm, load, operating_state | 1800 RPM, 0.7 fraction, loaded | Interpret operating regimes |
| firmware/calibration/contract version | version strings | Trace unit scaling and device change |
| pressure_bar, flow_lpm | differential pressure and synchronized flow | Hydraulic energy balance |

CAN is a transport bus; SAE J1939 defines conventions including parameter
groups and signal interpretations. Decode using an approved signal
dictionary/DBC (byte order, scaling, offsets, validity, address) at the
gateway. Do not guess manufacturer-specific identifiers or send commands.
MQTT is useful for gateway publication using authenticated TLS; Kafka is
durable event transport and replay; a historian may be better for an existing
plant. Measure clock skew, sample counts, clipping, saturation, missingness,
anti-alias filtering, noise floor, and sensor attachment. Preserve raw data
for governed investigations where feasible.

## 2. Sample rate, window duration and FFT

Sampling frequency f_s is samples/s (Hz), N is samples and T=N/f_s seconds.
Nyquist frequency is f_s/2; resolution of the DFT grid is f_s/N Hz.
At 2048 samples/s and N=1024, T=.5 s, Nyquist=1024 Hz and bin spacing=2 Hz.
Aliasing means a signal above Nyquist folds into the observed band; digital
processing after sampling cannot undo it. Use a suitable analog anti-alias
filter and sample sufficiently fast. Longer time windows give finer grid
resolution but may violate stationarity; zero-padding interpolates bins,
not true resolving power.

The discrete Fourier transform is:

    X[k] = Σ_(n=0..N-1) x[n] exp(-j 2πkn/N)
    f[k] = k f_s/N

x[n] is acceleration in m/s², k is dimensionless frequency-bin index and
j²=-1. The FFT computes the DFT efficiently, reducing work from quadratic
to roughly N log N. For a 40 Hz sine at 2048 Hz and N=1024, energy peaks
near k=20. The code removes DC, uses Hann tapering, and computes a one-sided
periodogram power spectral density (PSD, (m/s²)²/Hz). Window normalization
matters; sum PSD × bin width for band power in (m/s²)². Do not report
power as amplitude. Welch averaging reduces estimate variance at the cost
of shorter segment resolution.

![Generated waveform and spectrum](spectral-example.svg)

*Original synthetic diagnostic plot; source in the vision visualization utility.*

## 3. Condition features

| Feature | Formula or interpretation | Example |
|---|---|---|
| AC RMS | sqrt(mean((x−mean(x))²)) | sine amplitude 2 m/s² → sqrt(2) m/s² |
| Crest factor | max absolute AC amplitude / AC RMS | sine → sqrt(2), dimensionless |
| Excess kurtosis | E[(x−μ)^4]/σ^4−3 | Gaussian reference ≈0; impulses often raise it |
| Band power | sum PSD × Δf within band | harmonic power 2 (m/s²)² for amplitude 2 |
| Wavelet detail energy | mean squared detail coefficient | localized high-frequency transient |
| Trailing RMS | same RMS on last W samples (raw in physics lab) | [3,4] → sqrt(12.5)=3.536 |

A high kurtosis can also be caused by sensor clipping/impacts; a large RMS
may be entirely normal at higher load. Bands in the lab are pedagogical,
not certified bearing fault frequencies. Real bearing families depend on
shaft speed and geometry; orders are often more stable than Hz under RPM
changes. Avoid comparing velocity and acceleration RMS; integrate or
differentiate only with appropriate filtering and units.

**Filtering and order tracking:** the low-pass Butterworth second-order
sections retain internal state across packets. If b is the normalized
digital numerator and a denominator, a filter implements weighted past
inputs and past outputs; causal processing uses no future x. Zero-phase
offline filtering uses future samples. For rotating shafts, angle in
revolutions r(t)=integral(RPM/60 dt). Resample by constant increments in
r, then spectral peaks are cycles/revolution (orders). At 1800 RPM,
one order is 30 Hz; order 3 is 90 Hz. During a speed ramp the Hz peak
moves, but order 3 stays approximately 3. The code uses a verified
synthetic ramp; real tachometer gaps, spin reversal and interpolation
require quality checks.

**Wavelets:** a wavelet decomposition separates scales using low/high-pass
filter banks. Detail coefficients localize impacts in time better than one
stationary FFT. In the lab, db4 level 3 produces multiple approximation/detail
arrays; detail energy is a feature, not a calibrated fault magnitude.
STFT (time-frequency tiles), continuous wavelets and envelope demodulation
are alternatives for transient or bearing resonant signals. Validate
frequency bands and boundary effects with known signals.

## 4. Hydraulic physics and Kalman estimation

Hydraulic power = differential pressure (bar) × flow (L/min) / 600 kW.
Derivation: 1 bar=100,000 Pa; 1 L/min=0.001/60 m³/s; Pa×m³/s=W.
For 200 bar × 60 L/min, output is 20 kW. With measured shaft input 25 kW,
apparent efficiency=.8 and residual=5 kW. Above-unity efficiency under the
steady-state assumptions is a data/physics inconsistency, not free energy.
Transients, energy storage, temperature and sensor time alignment matter.

A scalar Kalman filter models pressure x_t as previous pressure plus random
process noise of variance Q (bar²). Predicted variance P⁻=P+Q; gain
K=P⁻/(P⁻+R), where R is measurement variance in bar². Correct estimate
x=x⁻+K(z−x⁻); z observed pressure (bar). For x⁻=200 bar, P⁻=10 bar²,
R=10 bar² and z=204 bar, K=.5 and corrected x=202 bar. The causal filter
is deliberately simple; EKF/UKF for nonlinear dynamics and multi-sensor
covariances belong to robotics/fusion. A model with bad assumptions can
lag a real shock. Never replace independent pressure protection.

## 5. From engineering features to a model

[spectral.py](spectral.py) generates 60 assets × 20 windows, each 1024
samples at 2048 Hz. Impulsive ringing at an illustrative resonance plus
normal shaft rotation and load-independent noise generates labeled
**current conditions**. Hold out disjoint asset groups and later days; the
training/validation/test windows are only 360/60/60. No leakage via random
overlapping windows. Compare RMS-only logistic, multifeature logistic and
Random Forest. Score AP, ROC-AUC, raw Brier, precision/recall and a policy
chosen on validation. Small test counts and simulated disturbance make
uncertainty large. Calibrate independently and evaluate event-level
performance before deploying.

For a future five/seven-day failure risk, get verified maintenance events,
construct labels only after adequate follow-up and purge overlapping
horizons ([Volume 04](../sequence_models/README.md)). For unlabeled faults,
use healthy-only anomaly detection; for RUL, account for censoring and
repair history. Never treat these as the same target.

Example inspection cost $20 and avoidable loss $200 with 50% effectiveness:
break-even probability 20/(200×.5)=.20. For calibrated risk .35, scenario
net benefit=.35×100−20=$15. This assumes one decision per window and
verified efficacy; recurring alerts must be deduplicated. Calculate
actual benefit from technician work orders, downtime and the pilot
counterfactual. Compare sensors/FFT with a commercial condition-monitoring
vendor on same assets and intervention costs.

## 6. Streaming data engineering and deployment

[telemetry.schema.json](telemetry.schema.json) defines a small normalized
single-sensor event contract. [event_windows.py](event_windows.py) is a local,
single-partition teaching simulator. Timestamps define tumbling windows
[start, end); watermark=max observed event time minus 200 ms. If the window
end is <= watermark, emit it and discard state; an event arriving to an
already finalized window is late. Deduplicate event IDs inside a window,
reject invalid schema before advancing watermark, and retain count/RMS.
Example events at 1100 and 1600 ms with values 3 and 4, then 2200 ms:
watermark=2000, finalize [1000,2000) with RMS 3.536. Late replays cannot
change the finalized output. This RMS weights **samples**, not elapsed
time; FFT requires uniform synchronized samples or deliberate resampling.

Production patterns:

- Edge: run calibrated filtering, spectral summaries and validity checks
  on an industrial PC. Buffer encrypted packets during outages. Separate
  high-rate raw traces from low-rate features to reduce uplink expense.
- Cloud/plant stream: topic key asset/sensor; schema registry, TLS/SASL or
  device certificates and per-topic authorization. Flink event-time
  watermarks, keyed state and checkpoints; late side output and
  idempotent feature-table upsert by asset, window start and schema version.
  Multi-partition watermark follows slowest active source. An idle partition
  needs explicit idleness policy; a device with clock far in future must
  be quarantined upstream.
- Model: batch daily risk score or online feature inference with a bounded
  latency budget, model/hash and schema compatibility. Log missing/late
  counts, stale windows, sensor drift, calibration, alert workload,
  work order outcomes and delayed model labels. Manual maintenance plan
  and independent protective controls are the fallback.
- Use a CMMS review queue rather than direct equipment control.
  Maintenance owns interventions; OT security approves network
  segregation; data engineering owns contracts and replay; ML owns model
  validation. Keep retention/cost policies and rollback to prior feature
  and model bundle.

**Integration reference, not a tested Flink cluster** (PyFlink Table SQL
style; create Kafka connector/table and credentials in your isolated
environment):

~~~sql
-- events has TIMESTAMP_LTZ(3) event_time derived from timestamp_ms,
-- and WATERMARK FOR event_time AS event_time - INTERVAL '200' MILLISECOND.
-- Filter contract validity and deduplicate before aggregating.
SELECT asset_id, window_start, window_end, COUNT(*) AS sample_count,
       SQRT(AVG(acceleration_m_s2 * acceleration_m_s2)) AS sample_rms
FROM TABLE(TUMBLE(TABLE events, DESCRIPTOR(event_time), INTERVAL '1' SECOND))
GROUP BY asset_id, window_start, window_end;
~~~

This SQL is not a stateful FFT or full end-to-end exactly-once design.
Test broker replay, checkpoints, sink idempotency, late updates and
failure recovery with representative workloads in Volume 10/capstone.

## 7. Troubleshooting and exercises

| Symptom | Check | Response |
|---|---|---|
| FFT peak shifts with RPM | tachometer, order spectrum | stratify speed or use orders |
| Chunked filter disagrees with offline | filter state, sample rate | carry state; reset only at known gap |
| All zeros / constant waveform | cable, clipping, sensor saturation | withhold score |
| Cloud feature counts drop | network loss, watermark, source idleness | flag partial windows, replay |
| Apparent efficiency >1 | units, lag, power boundary, transient | do not clip; investigate |
| High false alerts at higher load | normal operating regimes | conditional normal model |

Exercises and answers:
1. 4096 samples at 2048 Hz gives two seconds, .5 Hz grid; a 1100 Hz input
   would alias near 948 Hz without anti-alias protection.
2. Changing 30 Hz shaft speed to 45 Hz changes order-3 component from
   90 to 135 Hz; angular analysis should keep the peak at order 3.
3. A duplicate arriving before finalization preserves sample count; after
   finalization it is classified late, so replay requires a versioned backfill.
4. If inspection cost becomes $100 with loss×effectiveness=$100,
   only risk 1 breaks even; no-action may be appropriate.
5. Increase noise in the held-out cohort and examine score/threshold
   stability on a new test seed, not the same test used for tuning.

References: [SciPy signal processing](https://docs.scipy.org/doc/scipy/reference/signal.html),
[PyWavelets](https://pywavelets.readthedocs.io/en/latest/),
[Flink event-time windows](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/windows/),
[Kafka documentation](https://kafka.apache.org/documentation/). For public
research datasets, review CWRU bearing and UCI hydraulic condition
monitoring terms and define asset-aware splits before importing data.
