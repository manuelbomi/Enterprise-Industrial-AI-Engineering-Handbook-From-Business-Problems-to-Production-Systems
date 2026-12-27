"""Estimate used industrial equipment resale price in USD at appraisal time."""
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from projects.structured_ml.common import regression_experiment, print_report

FEATURES = ["age_years", "engine_hours", "original_price_usd", "condition_score",
            "service_compliance", "market_index"]


def generate(n=6500, seed=42):
    rng = np.random.default_rng(seed)
    age = rng.uniform(1, 15, n)
    day = rng.integers(0, 720, n)
    frame = pd.DataFrame({
        "appraisal_day": day, "age_years": age,
        "engine_hours": np.maximum(100, age * rng.uniform(300, 1200, n)),
        "original_price_usd": rng.uniform(40000, 250000, n),
        "condition_score": rng.uniform(2, 10, n),
        "service_compliance": rng.uniform(.5, 1, n),
        "market_index": 1 + .12 * np.sin(day / 60) + rng.normal(0, .04, n),
    })
    # A nonlinear depreciation mechanism creates a target for teaching.
    # Actual sale price is known only after sale and would leak at appraisal.
    price = (frame.original_price_usd * np.exp(-.075 * age - .000025 * frame.engine_hours)
             * (.4 + .06 * frame.condition_score) * frame.service_compliance * frame.market_index)
    frame["sale_price_usd"] = np.maximum(0, price + rng.normal(0, 3500, n))
    return frame


def run():
    model = LGBMRegressor(n_estimators=180, learning_rate=.05, num_leaves=24,
                         min_child_samples=25, random_state=42, n_jobs=2, verbosity=-1)
    return regression_experiment(generate(), "appraisal_day", FEATURES, "sale_price_usd",
                                 model, name="resale_value", gap=45)


if __name__ == "__main__":
    print_report(run())
