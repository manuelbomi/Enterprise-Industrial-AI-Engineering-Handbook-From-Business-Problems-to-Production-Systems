import numpy as np
import pytest
from labs.advanced_industrial_statistics import (
    beta_binomial_update, blocked_factorial, crossed_gauge_rr,
    fit_censored_weibull, regression_energy,
)


def test_beta_update_and_invalid_counts():
    assert beta_binomial_update(2, 8)["posterior_mean"] == pytest.approx(.3)
    with pytest.raises(ValueError):
        beta_binomial_update(9, 8)


def test_crossed_gauge_known_variance_and_shape():
    x = np.arange(4.)[:, None, None] + np.zeros((4, 3, 2))
    assert crossed_gauge_rr(x)["gauge_percent_study_variation"] == 0
    with pytest.raises(ValueError):
        crossed_gauge_rr(np.ones((4, 3, 1)))


def test_factorial_detects_simulated_interaction():
    effects = blocked_factorial()
    assert effects["A"]["effect"] > 0
    assert effects["B"]["effect"] < 0
    assert effects["A_times_B"]["ci95"][0] > 0


def test_censored_weibull_recovers_synthetic_parameters():
    rng = np.random.default_rng(42)
    lifetime = 5000*rng.weibull(2, 4000)
    cutoff = rng.uniform(2500, 7000, len(lifetime))
    out = fit_censored_weibull(np.minimum(lifetime, cutoff), lifetime <= cutoff)
    assert 1.8 < out["shape"] < 2.2
    assert 4500 < out["scale_hours"] < 5500
    with pytest.raises(ValueError):
        fit_censored_weibull([10, 20, 30], [0, 0, 0])


def test_regression_improves_on_mean():
    r = regression_energy()
    assert 2 < r["coefficients_intercept_units_temperature"][1] < 3
    assert r["holdout_mae_kwh"] < r["baseline_mae_kwh"]
