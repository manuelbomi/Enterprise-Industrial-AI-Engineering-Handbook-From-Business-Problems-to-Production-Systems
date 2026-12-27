"""Fast tests for numeric formulas, input validation and teaching invariants."""
import numpy as np
import pytest
from labs.industrial_statistics import (
    capability, individuals_chart, out_of_control_indices,
    welch_mean_difference, introductory_gauge_study,
    weibull_failure_prob_by_hours, weibull_next_hours_probability,
    annual_scrap_value, randomized_process_trial,
)


def test_capability_uses_correct_units_and_centering():
    x = np.array([19.9, 20.0, 20.1, 20.0, 20.0])
    r = capability(x, 19.8, 20.2)
    sigma = np.std(x, ddof=1)
    assert r.cp == pytest.approx(.4 / (6 * sigma))
    assert r.cpk == pytest.approx(.2 / (3 * sigma))
    with pytest.raises(ValueError): capability([20, 20], 19.8, 20.2)
    with pytest.raises(ValueError): capability([20, float('nan')], 19.8, 20.2)


def test_xmr_three_sigma_and_signals():
    chart = individuals_chart([9, 10, 9, 10, 9, 10])
    assert chart.center == pytest.approx(9.5)
    assert chart.baseline_sigma_mr == pytest.approx(1 / 1.128)
    assert out_of_control_indices([9.6, 20, -5], chart).tolist() == [1, 2]
    with pytest.raises(ValueError): individuals_chart([10, 10, 10])


def test_welch_interval_contains_observed_effect():
    a = np.array([5., 6., 5., 6., 5.])
    b = np.array([4., 4., 3., 5., 4.])
    result = welch_mean_difference(a, b)
    assert result.change_after_minus_before == pytest.approx(b.mean() - a.mean())
    assert result.ci_95[0] < result.change_after_minus_before < result.ci_95[1]
    assert 0 <= result.p_value <= 1
    assert randomized_process_trial().mean_after < randomized_process_trial().mean_before
    with pytest.raises(ValueError): welch_mean_difference([2, 2], [3, 3])


def test_gauge_study_observes_operator_bias():
    rng = np.random.default_rng(1)
    parts = np.linspace(10, 12, 5)[:, None, None]
    operators = np.array([0., .4])[None, :, None]
    readings = parts + operators + rng.normal(0, .001, (5, 2, 3))
    study = introductory_gauge_study(readings)
    assert study.repeatability_sd < .01
    assert study.operator_mean_range == pytest.approx(.4, abs=.01)
    with pytest.raises(ValueError): introductory_gauge_study(np.zeros((2, 1, 3)))


def test_weibull_conditional_probability_not_cumulative():
    assert weibull_failure_prob_by_hours(0, 2, 1000) == pytest.approx(0)
    assert weibull_failure_prob_by_hours(1000, 2, 1000) == pytest.approx(1 - np.exp(-1))
    # At beta=1 hazard is memoryless; the next 100 h chance does not depend on age.
    for current in (0, 500, 1500):
        assert weibull_next_hours_probability(current, 100, 1, 1000) == pytest.approx(1 - np.exp(-.1))
    with pytest.raises(ValueError): weibull_next_hours_probability(-10, 100, 2, 1000)


def test_scenario_roi_not_confused_with_real_savings():
    report = annual_scrap_value(500000, .04, .30, 150, 250000)
    assert report['avoided_scrap_units'] == pytest.approx(6000)
    assert report['gross_value'] == pytest.approx(900000)
    assert report['net_value'] == pytest.approx(650000)
    assert report['roi_fraction'] == pytest.approx(2.6)
    with pytest.raises(ValueError): annual_scrap_value(100, 1.2, .1, 40, 10)
