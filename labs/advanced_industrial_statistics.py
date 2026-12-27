"""Industrial statistical methods beyond the introductory quality lab.

The examples are deliberately small, synthetic, CPU-only and inspectable.
Run: python -m labs.advanced_industrial_statistics
"""
from __future__ import annotations

import json
import numpy as np
from scipy import stats, optimize


def crossed_gauge_rr(readings):
    """Balanced crossed random-effects ANOVA gauge R&R.

    readings[part, operator, repeat] must be a full rectangular design.
    The method-of-moments estimator clips negative estimated components
    to zero; report clipping rather than pretending it proves no variation.
    """
    x = np.asarray(readings, dtype=float)
    if x.ndim != 3 or min(x.shape) < 2 or not np.isfinite(x).all():
        raise ValueError("Need >=2 parts, operators and repeats, all finite")
    p, o, r = x.shape
    grand = x.mean()
    part_mean = x.mean(axis=(1, 2))
    operator_mean = x.mean(axis=(0, 2))
    cell_mean = x.mean(axis=2)
    # Compare mean squares computed at the correct level of replication.
    ms_part = o*r * np.sum((part_mean-grand)**2) / (p-1)
    ms_operator = p*r * np.sum((operator_mean-grand)**2) / (o-1)
    interaction = cell_mean - part_mean[:, None] - operator_mean[None, :] + grand
    ms_interaction = r * np.sum(interaction**2) / ((p-1)*(o-1))
    ms_repeat = np.sum((x-cell_mean[:, :, None])**2) / (p*o*(r-1))
    raw = {"repeatability": ms_repeat,
           "part_operator_interaction": (ms_interaction-ms_repeat)/r,
           "operator": (ms_operator-ms_interaction)/(p*r),
           "part": (ms_part-ms_interaction)/(o*r)}
    variance = {key: max(0., float(value)) for key, value in raw.items()}
    gauge = sum(variance[k] for k in ("repeatability", "part_operator_interaction", "operator"))
    total = gauge + variance["part"]
    if total <= 0:
        raise ValueError("No observed variation; check measurement system")
    return {"variance_components_mm2": variance,
            "clipped_components": [k for k, v in raw.items() if v < 0],
            "gauge_percent_study_variation": float(100*np.sqrt(gauge/total))}


def blocked_factorial(seed=42, blocks=8):
    """Fit a 2^2 factorial experiment blocked by independently sampled shifts.

    A/B are coded -1/+1, not actual safe machine settings.
    All four conditions occur once per shift, in randomized order.
    OLS assumes residual independence given blocks, common variance and
    normally distributed residuals for the small-sample t intervals.
    """
    if blocks < 3:
        raise ValueError("Require at least three complete experimental blocks")
    rng = np.random.default_rng(seed)
    rows, outcomes = [], []
    for b in range(blocks):
        shift_effect = rng.normal(0, .7)
        conditions = np.array([[-1, -1], [-1, 1], [1, -1], [1, 1]])
        for a, c in rng.permutation(conditions):
            # Reference shift is absorbed into intercept; omit its dummy
            # to avoid exact multicollinearity (the dummy variable trap).
            dummies = [int(b == k) for k in range(1, blocks)]
            rows.append([1, a, c, a*c, *dummies])
            outcomes.append(10 + .5*a - .4*c + .6*a*c + shift_effect + rng.normal(0, .35))
    x, y = np.asarray(rows), np.asarray(outcomes)
    beta, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    if rank != x.shape[1]:
        raise ValueError("Design is not identifiable")
    degrees = len(y)-rank
    sigma2 = np.sum((y-x@beta)**2)/degrees
    covariance = sigma2*np.linalg.inv(x.T@x)
    critical = stats.t.ppf(.975, degrees)
    result = {}
    for i, name in enumerate(("A", "B", "A_times_B"), 1):
        # Switching from -1 to +1 doubles the fitted coefficient.
        effect = 2*beta[i]
        margin = 2*critical*np.sqrt(covariance[i, i])
        result[name] = {"effect": float(effect), "ci95": [float(effect-margin), float(effect+margin)]}
    return result


def beta_binomial_update(defects, inspected, alpha=1., beta=1.):
    """Posterior for one stationary, independently sampled defect probability.

    Beta(alpha,beta) prior + x defective parts out of n inspected ->
    Beta(alpha+x, beta+n-x). A credible interval is conditional on the model
    and prior; it is not a frequentist confidence interval.
    """
    if (not isinstance(defects, (int, np.integer)) or not isinstance(inspected, (int, np.integer))
            or not 0 <= defects <= inspected or not np.isfinite([alpha, beta]).all()
            or min(alpha, beta) <= 0):
        raise ValueError("Expected valid integer counts and positive prior shapes")
    posterior = stats.beta(alpha+defects, beta+inspected-defects)
    return {"posterior_mean": float(posterior.mean()),
            "credible_interval_95": list(map(float, posterior.ppf([.025, .975]))),
            "probability_above_2pct": float(posterior.sf(.02))}


def fit_censored_weibull(hours, event):
    """Maximum likelihood with right-censored observation times.

    A failed asset contributes log density f(t); an asset still running at
    study end contributes log survival S(t). Optimize log(shape), log(scale)
    so parameters are positive; rescale hours for numerical stability.
    Independent censoring and a single Weibull population are assumptions.
    """
    t, d = np.asarray(hours, dtype=float), np.asarray(event)
    if (t.ndim != 1 or d.shape != t.shape or len(t) < 3 or not np.isfinite(t).all()
            or np.any(t <= 0) or not np.isin(d, [0, 1]).all() or d.sum() < 2):
        raise ValueError("Need positive follow-up times and at least two failures")
    unit = np.median(t)
    z = t/unit
    log_z = np.log(z)

    def nll(params):
        log_k, log_l = params
        k = np.exp(log_k)
        log_ratio = log_z-log_l
        cumulative_hazard = np.exp(np.clip(k*log_ratio, -700, 650))
        # f(t)=h(t)*S(t), h(t)=k/l*(t/l)**(k-1).
        log_hazard = log_k-log_l+(k-1)*log_ratio
        return float(np.sum(cumulative_hazard-d*log_hazard))

    result = optimize.minimize(nll, [0., 0.], method="L-BFGS-B",
                               bounds=[(-4, 4), (-8, 8)])
    if not result.success or not np.isfinite(result.fun):
        raise RuntimeError("Weibull fit failed; inspect failures and censoring")
    k, scale = np.exp(result.x)
    return {"shape": float(k), "scale_hours": float(scale*unit),
            "events": int(d.sum()), "censored": int(len(d)-d.sum())}


def regression_energy(seed=42):
    """kWh/shift regression with a later held-out operating period.

    Estimate energy given production and ambient temperature; comparison
    under matched conditions is not itself proof that an intervention saved energy.
    """
    rng = np.random.default_rng(seed)
    n = 300
    units = rng.integers(50, 180, n)
    temp = rng.uniform(12, 32, n)
    energy = 80 + 2.5*units + 3*temp + rng.normal(0, 15, n)
    x = np.column_stack([np.ones(n), units, temp])
    fit = np.linalg.lstsq(x[:220], energy[:220], rcond=None)[0]
    predicted = x[220:]@fit
    baseline = np.repeat(energy[:220].mean(), n-220)
    return {"coefficients_intercept_units_temperature": list(map(float, fit)),
            "holdout_mae_kwh": float(np.mean(abs(energy[220:]-predicted))),
            "baseline_mae_kwh": float(np.mean(abs(energy[220:]-baseline)))}


def run():
    rng = np.random.default_rng(42)
    readings = (20 + rng.normal(0, .07, (12, 1, 1))
                + rng.normal(0, .012, (1, 3, 1))
                + rng.normal(0, .005, (12, 3, 1))
                + rng.normal(0, .006, (12, 3, 3)))
    lifetime = 5000*rng.weibull(2, 600)
    cutoff = rng.uniform(2600, 7000, 600)
    return {"gauge_rr": crossed_gauge_rr(readings),
            "blocked_doe": blocked_factorial(),
            "bayesian_defect_rate": beta_binomial_update(7, 400, 1, 49),
            "censored_reliability": fit_censored_weibull(np.minimum(lifetime, cutoff),
                                                         lifetime <= cutoff),
            "energy_regression": regression_energy()}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
