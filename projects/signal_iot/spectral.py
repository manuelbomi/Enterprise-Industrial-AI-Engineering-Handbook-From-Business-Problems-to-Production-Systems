"""Signal conditioning, order tracking, wavelets and a condition classifier.

The sensor readings are artificial accelerations in m/s², not measurements.
Run: python -m projects.signal_iot.spectral
"""
from __future__ import annotations
import json
import time

import numpy as np
from scipy import signal, stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import pywt

SAMPLE_RATE = 2048  # Hz; sample period = 1/2048 seconds.


def valid_signal(values, sample_rate):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or len(x) < 32 or not np.isfinite(x).all() or not np.isfinite(sample_rate) or sample_rate <= 0:
        raise ValueError("Expected >=32 finite, uniformly sampled readings and positive Hz")
    return x


def features(values, sample_rate=SAMPLE_RATE):
    """DC-removed RMS, peak, excess kurtosis and one-sided spectral power.

    Periodogram density has units (m/s²)²/Hz. Summing bins times df gives
    power, not amplitude. Frequencies above Nyquist cannot be interpreted.
    """
    x = valid_signal(values, sample_rate)
    if sample_rate < 1200:
        raise ValueError("This application's 600 Hz upper band needs Nyquist >=600")
    x = x - x.mean()
    rms = float(np.sqrt(np.mean(x**2)))
    freq, psd = signal.periodogram(x, fs=sample_rate, window="hann", scaling="density")
    df = freq[1] - freq[0]

    def power(lo, hi):
        return float(np.sum(psd[(freq >= lo) & (freq < hi)]) * df)

    # Kurtosis at zero variance is undefined; flag such a trace in real telemetry.
    if rms <= 1e-12:
        raise ValueError("Flat sensor window: investigate sensor before scoring")
    detail = pywt.wavedec(x, "db4", level=3)
    return np.array([rms, np.max(abs(x))/rms, stats.kurtosis(x),
                     freq[np.argmax(psd)], power(10, 80), power(80, 200),
                     power(200, 600), np.mean(detail[-1]**2)])


FEATURE_NAMES = ["ac_rms", "crest_factor", "excess_kurtosis", "dominant_hz",
                 "power_10_80", "power_80_200", "power_200_600", "wavelet_detail_energy"]


def filter_chunks(chunks, sample_rate=SAMPLE_RATE):
    """Causal 4th-order 200 Hz low-pass; retain state across edge packets.

    Offline filtfilt uses future samples and is unsuitable for streaming
    decisions. A real anti-alias analog filter must precede sampling.
    """
    sos = signal.butter(4, 200, fs=sample_rate, output="sos")
    zi = np.zeros((len(sos), 2))
    pieces = []
    for chunk in chunks:
        values = np.asarray(chunk, dtype=float)
        if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
            raise ValueError("Bad signal packet")
        filtered, zi = signal.sosfilt(sos, values, zi=zi)
        pieces.append(filtered)
    if not pieces:
        raise ValueError("Require at least one packet")
    return np.concatenate(pieces)


def order_peak(values, rpm, sample_rate=SAMPLE_RATE):
    """Resample at uniform shaft angles, then FFT in cycles/revolution.

    RPM must be synchronous with the acceleration; this example assumes
    positive rotation and accurate RPM. Real systems may need a tachometer
    and anti-aliasing in the angle domain.
    """
    x = valid_signal(values, sample_rate)
    rpm = np.asarray(rpm, dtype=float)
    if x.shape != rpm.shape or not np.isfinite(rpm).all() or np.any(rpm <= 0):
        raise ValueError("RPM must be positive and aligned")
    rev = np.r_[0., np.cumsum((rpm[1:] + rpm[:-1])/(120*sample_rate))]
    # Never assume the frequency in Hz stays fixed during a ramp.
    sample_per_rev = 64
    grid = np.arange(0, rev[-1], 1/sample_per_rev)
    if len(grid) < 128:
        raise ValueError("Need at least two revolutions")
    angular_wave = np.interp(grid, rev, x)
    orders, psd = signal.periodogram(angular_wave, fs=sample_per_rev, window="hann")
    return float(orders[np.argmax(psd)])


def generate(seed=42, assets=60, days=20):
    """Repeated windows per asset; fault is a CURRENT simulated condition.

    The label is not a future failure or remaining useful life. Real bearing
    diagnosis should join technician-confirmed condition at the window time.
    Asset effects and a later noise regime test transfer, not random rows.
    """
    rng = np.random.default_rng(seed)
    t = np.arange(1024)/SAMPLE_RATE
    rows = []
    for asset in range(assets):
        rotor_hz = rng.uniform(22, 36)
        gain = rng.uniform(.8, 1.2)
        for day in range(days):
            fault = rng.random() < .3
            # Both operating conditions contain rotation and stochastic noise.
            # Fault adds intermittent high-frequency ringing, not a perfect rule.
            x = gain*np.sin(2*np.pi*rotor_hz*t + rng.uniform(0, 2*np.pi))
            x += .3*np.sin(2*np.pi*2*rotor_hz*t)
            if fault:
                for pulse in rng.integers(0, len(t)-42, size=3):
                    ring_t = np.arange(42)/SAMPLE_RATE
                    x[pulse:pulse+42] += rng.uniform(.5, 2.2)*np.exp(-ring_t*180)*np.sin(2*np.pi*330*ring_t)
            x += rng.normal(0, .25 + .005*day, len(t))
            rows.append((asset, day, int(fault), features(x)))
    return rows


def run():
    rows = generate()
    asset, day, y = [np.asarray([r[k] for r in rows]) for k in range(3)]
    X = np.stack([r[3] for r in rows])
    train = (asset < 36) & (day < 10)
    val = (asset >= 36) & (asset < 48) & (day >= 10) & (day < 15)
    test = (asset >= 48) & (day >= 15)
    # All scores get a threshold selected on validation using stated costs:
    # $20 inspection, hypothetical $200 avoidable cost × 0.5 effectiveness.
    classifiers = [("RMS_logistic", make_pipeline(StandardScaler(), LogisticRegression()), [0]),
                   ("spectral_logistic", make_pipeline(StandardScaler(), LogisticRegression()), list(range(X.shape[1]))),
                   ("spectral_forest", RandomForestClassifier(n_estimators=100, min_samples_leaf=4,
                                                              random_state=42, n_jobs=2), list(range(X.shape[1])))]
    from projects.structured_ml.common import select_policy, decision_value
    result = []
    for name, model, cols in classifiers:
        x = X[:, cols]
        start = time.perf_counter()
        model.fit(x[train], y[train])
        seconds = time.perf_counter()-start
        p_val = model.predict_proba(x[val])[:, 1]
        threshold = select_policy(y[val], p_val, 20, 200, .5)
        p = model.predict_proba(x[test])[:, 1]
        alert = p >= threshold
        tp = np.sum(alert & (y[test] == 1))
        result.append({"model": name, "AP": float(average_precision_score(y[test], p)),
                       "ROC_AUC": float(roc_auc_score(y[test], p)), "Brier": float(brier_score_loss(y[test], p)),
                       "precision": float(tp/max(1, alert.sum())), "recall": float(tp/y[test].sum()),
                       "threshold": threshold, "scenario_value": decision_value(y[test], p, threshold, 20, 200, .5),
                       "fit_seconds": seconds})
    # A separate known-order reference verifies the angular calculation.
    t = np.arange(4096)/SAMPLE_RATE
    rpm = 1200+600*t
    rev = 20*t+5*t*t
    peak = order_peak(np.sin(2*np.pi*3*rev), rpm)
    return {"synthetic": True, "generated_windows": len(rows), "split_rows": [int(m.sum()) for m in (train,val,test)],
            "test_prevalence": float(y[test].mean()), "known_expected_order": 3,
            "measured_order": peak, "models": result}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
