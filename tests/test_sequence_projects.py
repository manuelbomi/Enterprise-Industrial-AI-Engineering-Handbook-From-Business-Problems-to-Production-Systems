import numpy as np
import pytest
torch = pytest.importorskip("torch", reason="Install optional sequence/vision dependencies")
from projects.sequence_models.data import generate, windows, normalize, WINDOW, HORIZON
from projects.sequence_models.benchmark import Recurrent, Conv1D, TCN, CausalBlock
from projects.sequence_models.anomaly import DenseAE, LSTMAE, generate as anomaly_data


def test_disjoint_folds_horizon_and_normalization():
    values,events=generate()
    folds=windows(values,events)
    for a,b in zip(folds,folds[1:]):
        assert set(a[2]).isdisjoint(b[2])
        assert a[3].max()+HORIZON < b[3].min()-WINDOW+1
    for x,y,asset,day in folds:
        assert x.shape[1:] == (WINDOW,4)
        assert not events[asset,day].any()
        for i in range(0,len(x),97):
            assert y[i] == events[asset[i],day[i]+1:day[i]+1+HORIZON].any()
            np.testing.assert_array_equal(x[i],values[asset[i],day[i]-WINDOW+1:day[i]+1])
    xs,_,_=normalize(folds)
    np.testing.assert_allclose(xs[0].mean((0,1)),0,atol=1e-4)


def test_models_and_causality():
    x=torch.zeros(3,24,4)
    for model in (Recurrent(),Recurrent(kind="gru"),Conv1D(),TCN()):
        assert model(x).shape==(3,)
    block=CausalBlock(4,2)
    first=torch.randn(2,4,24)
    second=first.clone()
    second[:,:,12:]+=100
    torch.testing.assert_close(block(first)[:,:,:12],block(second)[:,:,:12])


def test_autoencoder_shapes_and_healthy_only():
    (x,y),*_=anomaly_data()
    assert not y.any()
    for model in (DenseAE(),LSTMAE()):
        assert model(torch.tensor(x[:4])).shape==(4,32,3)
