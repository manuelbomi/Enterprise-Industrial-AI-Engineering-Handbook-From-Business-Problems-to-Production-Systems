"""SPC, experimental design, signal features and a physics residual."""
import numpy as np
from scipy import stats, signal

def fft_features(x,fs):
    x=np.asarray(x); f,p=signal.periodogram(x,fs=fs,window='hann')
    return {'rms':float(np.sqrt(np.mean(x*x))), 'dominant_hz':float(f[np.argmax(p)]), 'kurtosis':float(stats.kurtosis(x)), 'band_50_70':float(p[(f>=50)&(f<=70)].sum()/max(p.sum(),1e-12))}

def run():
    rng=np.random.default_rng(42)
    baseline=rng.normal(20,.05,100); recent=rng.normal(20.08,.05,40)
    center=baseline.mean(); sigma=baseline.std(ddof=1)
    print('Illustrative individual limits',center-3*sigma,center+3*sigma)
    print('Welch test',stats.ttest_ind(baseline,recent,equal_var=False))
    print('Cpk',min(20.2-center,center-19.8)/(3*sigma))
    t=np.arange(2000)/1000; print(fft_features(np.sin(2*np.pi*30*t)+.6*np.sin(2*np.pi*60*t),1000))
    print('Hydraulic output kW',200*60/600,'efficiency',20/25)
if __name__=='__main__': run()
