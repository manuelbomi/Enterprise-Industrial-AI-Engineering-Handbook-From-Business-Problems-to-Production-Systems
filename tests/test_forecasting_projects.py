"""Time boundaries, probabilistic metrics and inventory-conservation checks."""
import numpy as np
import pytest
from projects.forecasting.data import generate, validate, asof_series, VALIDATION_ORIGINS, TEST_ORIGINS, HORIZON
from projects.forecasting.point import forecast, intermittent, demand_profile
from projects.forecasting.evaluation import naive_scale, summary, choose_on_validation
from projects.forecasting.global_ml import design, bottom_up, score
from projects.forecasting.probabilistic import forecast_paths, pinball, empirical_crps, hurdle_paths
from projects.forecasting.inventory import simulate_demands, targets_for


@pytest.fixture(scope="module")
def panel():
    return generate()


def test_contract_and_temporal_boundaries(panel):
    assert len(panel)==1440 and panel.sku.nunique()==15
    assert max(VALIDATION_ORIGINS)+HORIZON<=min(TEST_ORIGINS)
    assert all(b-a>=HORIZON for a,b in zip(TEST_ORIGINS,TEST_ORIGINS[1:]))
    for bad in [panel.iloc[1:], panel.assign(demand_units=-1),
                panel.assign(promotion_planned=2)]:
        with pytest.raises(ValueError):
            validate(bad)
    assert len(asof_series(panel,"dense-01",72))==72


def test_point_methods_and_obsolescence():
    y=[0,0,12,0,0,8,0,0,0,15,0,0]
    assert intermittent(y,6,"Croston")[0]==pytest.approx(3.7375)
    assert intermittent(y,6,"SBA")[0]==pytest.approx(3.36375)
    assert intermittent(y+[0]*12,6,"Croston")[0]==pytest.approx(intermittent(y,6,"Croston")[0])
    assert intermittent(y+[0]*12,6,"TSB")[0]<intermittent(y,6,"TSB")[0]
    assert np.all(intermittent([0]*24,6,"TSB")==0)
    assert demand_profile([0]*10)["ADI"] is None
    assert np.array_equal(forecast(np.arange(24),6,"seasonal_naive"),np.arange(12,18))
    with pytest.raises(ValueError):
        forecast([1,np.nan],6,"naive")


def test_zero_denominators():
    records=[{"actual":0,"forecast":1,"mase_scale":None}]
    assert summary(records)["WAPE"] is None
    assert summary(records)["MASE"] is None
    assert naive_scale([4]*20,1) is None
    assert summary(records)["bias_units"]==1


def test_no_future_labels_in_global_design(panel):
    altered=panel.copy()
    altered.loc[altered.period>=72,"demand_units"]=9999
    a,b,targets=design(panel,72); a2,b2,t2=design(altered,72)
    assert targets.max()==71
    assert np.array_equal(a,a2) and np.array_equal(b,b2) and np.array_equal(targets,t2)


def test_bottom_up(panel):
    rows,_=score(panel,[72])
    family,total=bottom_up(rows)
    assert len(total)==12 and len(family)==60
    assert np.allclose(total.forecast.to_numpy(),
                       family.groupby(["method","origin","step"]).forecast.sum().to_numpy())


def test_residual_and_hurdle_paths_are_asof(panel):
    altered=panel.copy()
    altered.loc[altered.period>=72,"demand_units"]=9999
    for sku in ["dense-01","seasonal-01","declining-01","lumpy-01"]:
        paths=forecast_paths(panel,sku,72,6,n_paths=200)
        assert paths.shape==(200,6) and (paths>=0).all()
        assert np.array_equal(paths,forecast_paths(altered,sku,72,6,n_paths=200))
    assert np.all(hurdle_paths([0]*24,6,10,np.random.default_rng(1))==0)


def test_distribution_scores_and_joint_quantiles():
    assert pinball(10,7,.9)==pytest.approx(2.7)
    assert pinball(7,10,.9)==pytest.approx(.3)
    assert empirical_crps([0,2],1)==pytest.approx(.5)
    paths=np.array([[10,0],[0,10]])
    assert np.quantile(paths.sum(axis=1),.9)==10
    assert np.quantile(paths,.9,axis=0).sum()==18


def test_inventory_timing_and_conservation():
    result=simulate_demands([2,2,2,2],[4,4,4,4],lead=2,initial_on_hand=0)
    r=result["trace"]
    assert r[0]["order"]==4 and r[0]["sold"]==0 and r[1]["arrivals"]==0
    assert r[2]["arrivals"]==4 and r[2]["sold"]==2
    for i,row in enumerate(r):
        prev=r[i-1]["on_hand"] if i else 0
        assert prev+row["arrivals"]-row["sold"]==row["on_hand"]
        assert row["sold"]+row["lost"]==row["demand"]
    assert result["ordered_units"]==result["sold"]+result["ending_inventory"]+result["ending_pipeline"]


def test_inventory_order_targets_ignore_current_and_future(panel):
    a=targets_for(panel,"seasonal-01",72,73,2)
    x=panel.copy(); x.loc[x.period>=72,"demand_units"]=999
    assert a==targets_for(x,"seasonal-01",72,73,2)
