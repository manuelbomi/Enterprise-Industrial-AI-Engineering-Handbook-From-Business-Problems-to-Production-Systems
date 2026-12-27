"""Industrial statistics you can audit with a calculator.

All data generated here are synthetic. No third-party service or real plant data is used.
Run from repository root: python -m labs.industrial_statistics

The functions intentionally separate statistical calculations from business decisions.
A control-chart signal is a request to investigate, NOT an instruction to stop
or control physical equipment. Limits in this module are statistical, not safety.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy import stats


@dataclass(frozen=True)
class Capability:
    """Specification-relative process spread and centering.

    cp and cpk use a *provided* standard-deviation estimate. For official
    capability reports, decide whether this represents short-term within-
    subgroup variability or long-term overall variability; those differ.
    """
    cp: float
    cpk: float
    mean: float
    sigma: float


def capability(values, lower_spec: float, upper_spec: float) -> Capability:
    """Compute illustrative Cp and Cpk for a stable approximately normal process.

    Cp = (USL - LSL)/(6 sigma)
    Cpk = min(USL - mean, mean - LSL)/(3 sigma)

    Inputs must be real, finite measurements in one consistent unit. These
    formulas are misleading when the process is unstable or multimodal.
    """
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or values.size < 2 or not np.all(np.isfinite(values)):
        raise ValueError("Supply at least two finite measurements in one dimension")
    if not np.isfinite([lower_spec, upper_spec]).all() or lower_spec >= upper_spec:
        raise ValueError("Specification limits must be finite and ordered")
    mean = float(np.mean(values))
    sigma = float(np.std(values, ddof=1))  # sample standard deviation (n-1)
    if sigma <= 0:
        raise ValueError("Zero estimated spread makes capability undefined")
    return Capability(
        cp=(upper_spec - lower_spec) / (6 * sigma),
        cpk=min(upper_spec - mean, mean - lower_spec) / (3 * sigma),
        mean=mean,
        sigma=sigma,
    )


@dataclass(frozen=True)
class IndividualsChart:
    """A training-only individuals-chart calculation from a stable baseline."""
    center: float
    lower_control_limit: float
    upper_control_limit: float
    baseline_sigma_mr: float


def individuals_chart(baseline) -> IndividualsChart:
    """Build XmR individuals limits using adjacent moving ranges.

    MR_i = |x_i - x_(i-1)|, sigma_hat = MRbar / d2 (d2=1.128 for n=2).
    UCL/LCL = baseline mean +/- 3 sigma_hat.

    Consecutive points must represent a comparable, time-ordered process.
    If the baseline is shifting, this chart is not a reliable reference.
    """
    x = np.asarray(baseline, dtype=float)
    if x.ndim != 1 or x.size < 3 or not np.isfinite(x).all():
        raise ValueError("Need at least three ordered finite baseline samples")
    moving_ranges = np.abs(np.diff(x))
    sigma = float(moving_ranges.mean() / 1.128)
    if sigma == 0:
        raise ValueError("Zero moving ranges: investigate measurement resolution")
    center = float(x.mean())
    return IndividualsChart(center, center - 3 * sigma, center + 3 * sigma, sigma)


def out_of_control_indices(observations, chart: IndividualsChart) -> np.ndarray:
    """Return point positions outside illustrative 3-sigma control limits.

    These are investigation signals. This minimal example omits run/trend
    rules and should not replace a validated industrial SPC implementation.
    """
    x = np.asarray(observations, dtype=float)
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("Observations must be a finite 1-D sequence")
    return np.flatnonzero((x < chart.lower_control_limit) |
                          (x > chart.upper_control_limit))


@dataclass(frozen=True)
class WelchResult:
    mean_before: float
    mean_after: float
    change_after_minus_before: float
    p_value: float
    ci_95: tuple[float, float]
    degrees_of_freedom: float


def welch_mean_difference(before, after) -> WelchResult:
    """Test a mean difference without assuming equal group variances.

    A confidence interval is in original engineering units. A tiny p-value
    alone does NOT establish economic importance, causality, or process safety.
    For autocorrelated production observations, use blocked/cluster-aware
    study design instead of pretending each sensor sample is independent.
    """
    a, b = np.asarray(before, dtype=float), np.asarray(after, dtype=float)
    if any(x.ndim != 1 or x.size < 2 or not np.isfinite(x).all()
           for x in (a, b)):
        raise ValueError("Each group needs at least two finite observations")
    n_a, n_b = len(a), len(b)
    var_a, var_b = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    se_squared = var_a / n_a + var_b / n_b
    if se_squared == 0:
        raise ValueError("No variability in either sample; inferential test undefined")
    # Satterthwaite approximation allows the two standard deviations to differ.
    df = se_squared ** 2 / (
        (var_a / n_a) ** 2 / (n_a - 1) + (var_b / n_b) ** 2 / (n_b - 1)
    )
    change = float(b.mean() - a.mean())
    half_width = float(stats.t.ppf(0.975, df) * np.sqrt(se_squared))
    t_stat = change / np.sqrt(se_squared)
    p_value = float(2 * stats.t.sf(abs(t_stat), df))
    return WelchResult(float(a.mean()), float(b.mean()), change,
                       p_value, (change - half_width, change + half_width), float(df))


@dataclass(frozen=True)
class GaugeStudy:
    """Simple balanced gauge-study components; not a full AIAG crossed Gage R&R."""
    repeatability_sd: float
    operator_mean_range: float
    part_mean_range: float


def introductory_gauge_study(readings: np.ndarray) -> GaugeStudy:
    """Summarize parts x operators x repeated measurements.

    readings[part, operator, repeat] has shape (P >= 2, O >= 2, R >= 2).
    Within-part/operator repeatability pools all group variances. The range
    of operator means is a *screening diagnostic*, NOT an independently
    estimated reproducibility variance component. For formal acceptance use
    balanced crossed random-effects ANOVA or a recognized gauge R&R method.
    """
    x = np.asarray(readings, dtype=float)
    if x.ndim != 3 or min(x.shape) < 2 or not np.isfinite(x).all():
        raise ValueError("Expected finite 3-D (parts, operators, repeats), all >= 2")
    pooled_within_variance = float(x.var(axis=2, ddof=1).mean())
    operator_means = x.mean(axis=(0, 2))
    part_means = x.mean(axis=(1, 2))
    return GaugeStudy(float(np.sqrt(pooled_within_variance)),
                      float(np.ptp(operator_means)), float(np.ptp(part_means)))


def randomized_process_trial(seed: int = 17, n_per_group: int = 80) -> WelchResult:
    """Demonstrate a randomized experiment comparing process settings.

    Both groups have similar baseline noise; treatment lowers defect-related
    continuous response by 0.35 units in this *artificial* generator.
    The treatment assignment is the source of causal identification **within
    this simulation**; a real site would require blocking and safety review.
    """
    if n_per_group < 3:
        raise ValueError("Need at least three units per randomized arm")
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, size=2 * n_per_group)
    assignment = rng.permutation(np.r_[np.zeros(n_per_group, int),
                                       np.ones(n_per_group, int)])
    response = 6.0 - 0.35 * assignment + noise
    return welch_mean_difference(response[assignment == 0],
                                 response[assignment == 1])


def weibull_failure_prob_by_hours(hours, shape: float, scale_hours: float):
    """Probability of failure *by* the given age under a Weibull lifetime model.

    F(t) = 1 - exp(-(t/eta)^beta), beta=shape, eta=scale_hours.
    This is NOT conditional probability of failure in the next 7 days for a
    still-operating machine; do not confuse the two operational questions.
    """
    t = np.asarray(hours, dtype=float)
    if not np.isfinite(t).all() or np.any(t < 0):
        raise ValueError("Operating hours must be finite and nonnegative")
    if not np.isfinite([shape, scale_hours]).all() or shape <= 0 or scale_hours <= 0:
        raise ValueError("Weibull parameters must be finite and strictly positive")
    return -np.expm1(-np.power(t / scale_hours, shape))


def weibull_next_hours_probability(current_hours: float, horizon_hours: float,
                                   shape: float, scale_hours: float) -> float:
    """P(T <= t+h | T > t) for a still-working asset.

    This conditional probability addresses the actual maintenance decision.
    Assumes a Weibull model fitted with appropriate censoring treatment and
    an asset whose operating conditions match the modeled population.
    """
    if not np.isfinite([current_hours, horizon_hours]).all() or current_hours < 0 or horizon_hours < 0:
        raise ValueError("Current age and horizon must be finite, nonnegative hours")
    # Stable expression for the ratio of two Weibull survival probabilities.
    if shape <= 0 or scale_hours <= 0:
        raise ValueError("Weibull parameters must be strictly positive")
    delta_cumulative_hazard = (((current_hours + horizon_hours) / scale_hours) ** shape
                               - (current_hours / scale_hours) ** shape)
    return float(-np.expm1(-delta_cumulative_hazard))


def annual_scrap_value(units: int, baseline_scrap_rate: float,
                       relative_reduction: float, avoidable_cost_per_scrap: float,
                       annual_program_cost: float) -> dict[str, float]:
    """Transparent scenario economics, NOT demonstrated realized savings.

    Expected avoided scrap = units * baseline_rate * relative_reduction.
    A relative 20% reduction from 5% scrap means 4% scrap, not negative 15%.
    Program costs include operating, validation and intervention expense.
    """
    vals = np.array([units, baseline_scrap_rate, relative_reduction,
                     avoidable_cost_per_scrap, annual_program_cost], dtype=float)
    if not np.isfinite(vals).all() or units < 0 or int(units) != units or any(
        v < 0 for v in vals[1:]):
        raise ValueError("Inputs must be finite and nonnegative; units is integer")
    if baseline_scrap_rate > 1 or relative_reduction > 1:
        raise ValueError("Rates must be fractions between zero and one")
    avoided_units = units * baseline_scrap_rate * relative_reduction
    gross = avoided_units * avoidable_cost_per_scrap
    net = gross - annual_program_cost
    return {"avoided_scrap_units": avoided_units, "gross_value": gross,
            "net_value": net, "roi_fraction": net / annual_program_cost
            if annual_program_cost > 0 else float("nan")}


def run() -> None:
    """Explain computed values with a reproducible example, not invented KPI claims."""
    rng = np.random.default_rng(42)
    # A stable baseline has 60 independent part measurements in millimeters.
    baseline_mm = rng.normal(loc=20.0, scale=0.05, size=60)
    chart = individuals_chart(baseline_mm)
    cap = capability(baseline_mm, lower_spec=19.8, upper_spec=20.2)
    # Two deliberately excessive dimensional observations illustrate a signal.
    future_mm = np.r_[rng.normal(20.0, 0.05, 25), 20.5, 19.5]
    print(f"Baseline: {len(baseline_mm)} synthetic parts; mean={cap.mean:.4f} mm")
    print(f"Cp={cap.cp:.2f}; Cpk={cap.cpk:.2f}; estimated sigma={cap.sigma:.4f} mm")
    print(f"XmR baseline limits: [{chart.lower_control_limit:.3f}, "
          f"{chart.upper_control_limit:.3f}] mm")
    print("Out-of-control positions (zero-indexed):",
          out_of_control_indices(future_mm, chart).tolist())
    trial = randomized_process_trial()
    print(f"Randomized synthetic trial: after-before={trial.change_after_minus_before:.3f}; "
          f"95% CI={trial.ci_95}; p={trial.p_value:.4g}")
    # Construct repeated measurements: each operator measures every part twice.
    true_parts = np.linspace(19.9, 20.1, 6)
    operator_bias = np.array([0.0, 0.04])  # second operator reads 0.04 mm higher
    repeated = (true_parts[:, None, None] + operator_bias[None, :, None]
                + rng.normal(0, 0.008, size=(6, 2, 3)))
    gauge = introductory_gauge_study(repeated)
    print(f"Gauge repeatability SD={gauge.repeatability_sd:.4f} mm; "
          f"operator mean difference={gauge.operator_mean_range:.4f} mm")
    print("Conditional Weibull 500-h failure chance at age 4000 h:",
          round(weibull_next_hours_probability(4000, 500, 2, 10000), 4))
    print("Hypothetical scrap business case:",
          annual_scrap_value(500000, 0.04, 0.30, 150, 250000))


if __name__ == "__main__":
    run()
