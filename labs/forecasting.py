"""Intermittent demand and seasonal baselines; forecasts are rates, not orders."""
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing

def intermittent(y,alpha=.2,beta=.2,h=6,method='croston'):
    y=np.asarray(y,dtype=float)
    if np.any(y<0): raise ValueError('Demand must be nonnegative')
    if not 0<alpha<=1 or not 0<beta<=1: raise ValueError('Invalid smoothing')
    nz=np.flatnonzero(y>0)
    if not len(nz): return np.zeros(h)
    first=nz[0]; z=y[first]; interval=first+1.; p=1/interval; last=first
    for t in range(first+1,len(y)):
        p=(1-beta)*p+beta*(y[t]>0)
        if y[t]>0:
            z=(1-alpha)*z+alpha*y[t]; interval=(1-alpha)*interval+alpha*(t-last); last=t
    rate={'croston':z/interval,'sba':(1-alpha/2)*z/interval,'tsb':p*z}[method]
    return np.full(h,rate)

def run():
    y=[0,0,12,0,0,8,0,0,0,15,0,0]
    for m in ['croston','sba','tsb']: print(m,intermittent(y,method=m))
    rng=np.random.default_rng(42); t=np.arange(72); y=100+.5*t+20*np.sin(2*np.pi*t/12)+rng.normal(0,4,len(t))
    fit=ExponentialSmoothing(y[:-12],trend='add',seasonal='add',seasonal_periods=12).fit()
    print('Holt-Winters MAE',np.abs(fit.forecast(12)-y[-12:]).mean())
if __name__=='__main__': run()
