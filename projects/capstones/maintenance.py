"""Fleet sensor history → causal features → XGBoost/LSTM → maintenance queue.

Independent assets in disjoint simulated time blocks. Future label (7-day
failure) is sampled from latent risk after the observed window. No real events,
broker, repair actuation or causal claim that an inspection prevents failure.
"""
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory
import torch
from torch import nn
from xgboost import XGBClassifier
from projects.signal_iot.spectral import features, SAMPLE_RATE
from projects.capstones.common import metric, choose_threshold, write_reviews, emit, TelemetryInbox


def generate(seed,n,shift,inbox=None):
    rng=np.random.default_rng(seed)
    x=[];seq=[];y=[]
    time=np.arange(256)/SAMPLE_RATE
    for i in range(n):
        degradation=rng.normal(0,1)
        # Sensor cycle prior to the prediction boundary; not future observations.
        pressure=140-5*degradation+np.linspace(0,-4*degradation,12)+rng.normal(0,4,12)
        temp=65+3*degradation+np.linspace(0,2*degradation,12)+rng.normal(0,3,12)
        vibration=(1+.15*degradation)*np.sin(2*np.pi*32*time)+(.3+.12*degradation)*np.sin(2*np.pi*300*time)+rng.normal(0,.28+shift,256)
        if inbox is not None:
            payload={"pressure_bar":pressure.tolist(),"temperature_c":temp.tolist(),"vibration_mps2":vibration.tolist()}
            identity=f"holdout-{i}"
            inbox.append("fleet-demo",identity,100,100,payload)
            assert inbox.append("fleet-demo",identity,100,100,payload)=="duplicate"
            packet=inbox.as_of("fleet-demo",identity,100,100)
            pressure,temp,vibration=(np.array(packet[k],dtype=float) for k in ("pressure_bar","temperature_c","vibration_mps2"))
        if not np.isfinite(pressure).all() or np.any(pressure<=0):
            raise ValueError("invalid pressure")
        # FFT band power and wavelet detail actually reused from Volume 03.
        spec=features(vibration)
        x.append([pressure.mean(),pressure[-1]-pressure[0],temp.mean(),*spec])
        seq.append(np.column_stack(((pressure-140)/10,(temp-65)/7)))
        p=1/(1+np.exp(-(-1.4+1.25*degradation+shift)))
        y.append(rng.binomial(1,p))
    return np.array(x),np.array(seq,dtype=np.float32),np.array(y)


def run():
    torch.set_num_threads(1); torch.manual_seed(1401)
    train,s_train,y_train=generate(1401,300,0)
    val,s_val,y_val=generate(1402,100,.05)
    with TemporaryDirectory() as tmp:
        test,s_test,y_test=generate(1403,150,.12,TelemetryInbox(Path(tmp)/"inbox.db","fleet-demo"))
    xgb=XGBClassifier(n_estimators=45,max_depth=3,learning_rate=.10,n_jobs=1,random_state=1401)
    xgb.fit(train,y_train)
    class SequenceNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.lstm=nn.LSTM(2,12,batch_first=True)
            self.output=nn.Linear(12,1)
        def forward(self,x):
            h,_=self.lstm(x)
            return self.output(h[:,-1]).squeeze(-1)
    net=SequenceNet()
    opt=torch.optim.Adam(net.parameters(),lr=.025)
    xs=torch.from_numpy(s_train); ys=torch.tensor(y_train,dtype=torch.float32)
    for _ in range(35):
        opt.zero_grad(); loss=nn.functional.binary_cross_entropy_with_logits(net(xs),ys)
        loss.backward(); opt.step()
    def probs(s):
        with torch.no_grad():
            return torch.sigmoid(net(torch.from_numpy(s))).numpy()
    candidates={"prior":(np.full(len(val),y_train.mean()),np.full(len(test),y_train.mean())),
                "xgboost":(xgb.predict_proba(val)[:,1],xgb.predict_proba(test)[:,1]),
                "lstm":(probs(s_val),probs(s_test))}
    validation={}; holdout={}
    for name,(pv,pt) in candidates.items():
        t=choose_threshold(y_val,pv,50,500)
        validation[name]=metric(y_val,pv,t,50,500)
        holdout[name]=metric(y_test,pt,t,50,500)
    winner=min(validation,key=lambda n:validation[n]["error_cost_usd"])
    threshold=holdout[winner]["threshold"]
    ledger=write_reviews("fleet-demo","maintenance-review",
                         [(i,{"failure_probability":float(p),"horizon_days":7})
                          for i,p in enumerate(candidates[winner][1]) if p>=threshold],winner)
    return {"sizes":[300,100,150],"durable_test_windows":150,"deduplicated_window_replays":150,"seeds":[1401,1402,1403],"validation":validation,
            "holdout":holdout,"policy_selected_on_validation":winner,"ledger":ledger,
            "note":"LSTM pressure/temp sequences; XGB adds spectral features. Not an architecture-only comparison."}


if __name__=="__main__": emit(run)
