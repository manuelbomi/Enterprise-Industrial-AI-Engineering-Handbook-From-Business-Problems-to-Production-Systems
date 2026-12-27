import numpy as np
import pytest
from projects.signal_iot.spectral import features, filter_chunks, order_peak, SAMPLE_RATE
from projects.signal_iot.event_windows import EventWindows, Reading, run


def test_spectral_units_and_frequency():
    t = np.arange(2048)/SAMPLE_RATE
    x = 2*np.sin(2*np.pi*40*t)+10   # remove DC; AC RMS = A/sqrt(2)
    f = features(x)
    assert f[0] == pytest.approx(np.sqrt(2))
    assert f[3] == pytest.approx(40)
    assert f[4] == pytest.approx(2, rel=.01)
    with pytest.raises(ValueError):
        features(np.zeros(2048))


def test_filter_state_matches_single_packet():
    x = np.random.default_rng(42).normal(size=1024)
    np.testing.assert_allclose(filter_chunks([x[:201], x[201:]]), filter_chunks([x]))


def test_order_tracking_rpm_ramp():
    t = np.arange(4096)/SAMPLE_RATE
    rpm = 1200+600*t
    x = np.sin(2*np.pi*3*(20*t+5*t*t))
    assert order_peak(x, rpm) == pytest.approx(3, abs=.05)


def test_watermark_duplicate_and_invalid():
    r = run()
    assert r["duplicate"] == r["late"] == r["invalid"] == 1
    assert r["emitted"][0]["sample_count"] == 2
    assert r["emitted"][0]["sample_rms_m_s2"] == pytest.approx(np.sqrt(12.5))
    w = EventWindows()
    assert w.push(Reading("bad", "asset", 100000, float("nan"))) == []
    assert w.max_time is None


def test_hydraulic_balance_and_rolling_causality():
    from projects.signal_iot.physics import hydraulic_residual,rolling_rms,kalman_pressure
    assert hydraulic_residual(200,60,25)["apparent_efficiency"]==pytest.approx(.8)
    assert hydraulic_residual(300,60,20)["inconsistent_steady_state"]
    assert rolling_rms([3,4],2)[1]==pytest.approx(np.sqrt(12.5))
    a=np.arange(20,dtype=float)
    b=a.copy(); b[10:]+=1000
    np.testing.assert_allclose(kalman_pressure(a)[:10],kalman_pressure(b)[:10])
    np.testing.assert_allclose(rolling_rms(a,3)[:10],rolling_rms(b,3)[:10])
