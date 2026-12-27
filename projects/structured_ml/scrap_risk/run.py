"""Screen a part for inspection; never command a machine from a model score."""
import numpy as np
import pandas as pd
from scipy.special import expit
from xgboost import XGBClassifier
from projects.structured_ml.common import binary_experiment, print_report

FEATURES = ["heat_input_kj_mm", "thickness_mm", "humidity_pct", "tool_hours", "gas_flow_lpm"]


def generate(n=6500, seed=42):
    rng = np.random.default_rng(seed)
    current = rng.uniform(150, 350, n)
    voltage = rng.uniform(20, 35, n)
    speed = rng.uniform(200, 600, n)
    # These artificial values are NOT recommended welding parameters.
    # W = J/s; multiply by 60 s/min and divide by mm/min and 1000 J/kJ.
    heat = .8 * voltage * current * 60 / (1000 * speed)
    frame = pd.DataFrame({
        "production_day": rng.integers(0, 720, n),
        "heat_input_kj_mm": heat,
        "thickness_mm": rng.uniform(3, 12, n),
        "humidity_pct": rng.uniform(20, 90, n),
        "tool_hours": rng.uniform(0, 9000, n),
        "gas_flow_lpm": rng.uniform(10, 25, n),
    })
    # A deliberately nonlinear interaction between heat and thickness;
    # a linear logistic model without engineered interaction may miss it.
    mismatch = abs(heat - (.3 + .09 * frame.thickness_mm))
    z = (-4.2 + 3.0 * mismatch + .08 * abs(frame.gas_flow_lpm - 18)
         + .00018 * frame.tool_hours + .013 * frame.humidity_pct)
    frame["scrap"] = rng.binomial(1, expit(z))
    return frame


def run():
    model = XGBClassifier(n_estimators=140, max_depth=3, learning_rate=.05,
                          min_child_weight=5, random_state=42, n_jobs=2)
    return binary_experiment(generate(), "production_day", FEATURES, "scrap",
                             model, gap=7, action_cost=12, loss=150, effectiveness=.5,
                             name="scrap_risk")


if __name__ == "__main__":
    print_report(run())
