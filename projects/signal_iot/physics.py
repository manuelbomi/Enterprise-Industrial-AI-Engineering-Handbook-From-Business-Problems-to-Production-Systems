"""Hydraulic energy balance and causal sensor smoothing, not machine control."""
import json
import numpy as np


def hydraulic_residual(delta_pressure_bar, flow_lpm, shaft_kw):
    """Output hydraulic kW = bar*L/min/600; residual = input - output.

    Use differential pressure across the component, simultaneous calibrated
    flow and input power, not arbitrary absolute measured pressure. Signed
    flow/pressure for bidirectional operation needs a different convention.
    """
    data=np.asarray([delta_pressure_bar,flow_lpm,shaft_kw],dtype=float)
    if not np.isfinite(data).all() or min(data[:2])<0 or shaft_kw<=0:
        raise ValueError("Expected nonnegative pressure/flow and positive shaft kW")
    out=delta_pressure_bar*flow_lpm/600
    # Efficiency >1 flags inconsistency, transient energy storage or bad
    # measurements; do not clip away evidence of a bad assumption.
    return {"hydraulic_kw":out,"apparent_efficiency":out/shaft_kw,
            "loss_or_balance_residual_kw":shaft_kw-out,
            "inconsistent_steady_state":bool(out>shaft_kw)}


def kalman_pressure(readings,initial=200.,initial_variance=25.,process_var=1.,measurement_var=9.):
    """Scalar random-walk Kalman estimator; units bar and bar².

    Predict x stays unchanged while uncertainty grows by Q. Correct using
    gain K = predicted_variance/(predicted_variance + R).
    This is smoothing for diagnosis, never a safety interlock.
    """
    x=np.asarray(readings,dtype=float)
    if (x.ndim!=1 or not len(x) or not np.isfinite(x).all()
            or not np.isfinite([initial,initial_variance,process_var,measurement_var]).all()
            or min(initial_variance,process_var)<0 or measurement_var<=0):
        raise ValueError("Invalid observations or covariance")
    estimate,covariance=initial,initial_variance
    estimates=[]
    for measurement in x:
        predicted_covariance=covariance+process_var
        gain=predicted_covariance/(predicted_covariance+measurement_var)
        estimate=estimate+gain*(measurement-estimate)
        covariance=(1-gain)*predicted_covariance
        estimates.append(estimate)
    return np.asarray(estimates)


def rolling_rms(values,width):
    """Trailing-only window. First width-1 outputs are intentionally NaN.

    Never fill these with future values. Do not cross sensor/asset resets.
    """
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or not np.isfinite(x).all() or not isinstance(width,int) or not 1<=width<=len(x):
        raise ValueError("Invalid rolling window")
    out=np.full(len(x),np.nan)
    out[width-1:]=np.sqrt(np.convolve(x*x,np.ones(width)/width,mode="valid"))
    return out


def run():
    rng=np.random.default_rng(42)
    true=200+np.sin(np.arange(200)/20)*4
    noisy=true+rng.normal(0,3,len(true))
    estimated=kalman_pressure(noisy)
    return {"synthetic":True,"hydraulic":hydraulic_residual(200,60,25),
            "raw_pressure_mae_bar":float(abs(true-noisy).mean()),
            "filtered_pressure_mae_bar":float(abs(true-estimated).mean()),
            "trailing_rms_example":float(rolling_rms([3,4],2)[-1])}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
