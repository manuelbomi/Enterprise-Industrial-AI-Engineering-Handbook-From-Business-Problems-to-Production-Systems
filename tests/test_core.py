import numpy as np
from labs.forecasting import intermittent
from labs.optimization import solve, expedite
from labs.statistics_signals import fft_features

def test_intermittent():
    y=[0,0,12,0,0,8,0,0,0,15,0,0]
    assert np.allclose(intermittent(y),3.7375)
    assert np.allclose(intermittent(y,method='sba'),3.36375)
    assert intermittent(y+[0]*12,method='tsb')[0]<intermittent(y,method='tsb')[0]
    assert np.all(intermittent([0,0])==0)
def test_optimization():
    x,v=solve(); assert tuple(x)==(15,30); assert abs(v-285000)<1e-5; assert expedite(.8,25000,.6,3000)==9000
def test_fft():
    t=np.arange(1000)/1000; assert fft_features(np.sin(2*np.pi*30*t),1000)['dominant_hz']==30
