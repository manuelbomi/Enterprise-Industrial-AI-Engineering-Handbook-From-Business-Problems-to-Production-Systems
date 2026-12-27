import numpy as np
import pandas as pd
import pytest
from labs.structured_study import choose_threshold, split_rows, study
from sklearn.linear_model import LogisticRegression

def test_policy_uses_cost_and_allows_no_alerts():
    assert choose_threshold([0, 1], [.1, .9], 50, 500) == .9
    assert choose_threshold([0, 0], [.2, 1.], 50, 500) > 1
    with pytest.raises(ValueError):
        choose_threshold([0], [float("nan")], 50, 500)

def test_split_disjoint_and_complete():
    y = np.tile([0, 1], 100)
    a, b, c = split_rows(None, y, True)
    assert len(set(a) | set(b) | set(c)) == len(y)
    assert not (set(a) & set(b) or set(a) & set(c) or set(b) & set(c))

def test_study_smoke():
    rng = np.random.default_rng(42)
    X = pd.DataFrame({"signal": rng.normal(size=200)})
    y = (X.signal > 0).astype(int)
    result = study("smoke", X, y, LogisticRegression(), True, {})
    assert len(result["results"]) == 3
    assert result["results"][2]["ROC_AUC"] > .9
