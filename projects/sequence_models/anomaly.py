"""Healthy-only reconstruction versus Isolation Forest / PCA.

Anomaly score measures deviation from known normal, not failure probability.
Use synthetic independent asset windows with chronological cohort shifts.
"""
import json
import time
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score


def generate(seed=42):
    rng = np.random.default_rng(seed)
    t = np.arange(32)/32
    sets = []
    # Each window stands for a different simulated asset. Train only healthy.
    for rows, prevalence, noise in [(500,0,.06),(180,.25,.07),(240,.30,.08)]:
        x,y = [],[]
        for _ in range(rows):
            phase = rng.uniform(0,2*np.pi)
            wave = np.sin(2*np.pi*t + phase)
            data = np.stack([wave,.7*wave+.2*np.cos(2*np.pi*t+phase),
                             .4*wave],axis=1)
            data += rng.normal(0,noise,data.shape)
            bad = rng.random() < prevalence
            if bad:
                # A novel localized cross-channel mismatch, random location.
                start = rng.integers(0,27)
                data[start:start+5,1] += rng.uniform(.35,1.2)
            x.append(data)
            y.append(int(bad))
        sets.append((np.asarray(x,dtype=np.float32),np.asarray(y)))
    return sets


class DenseAE(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Flatten(),nn.Linear(96,32),nn.ReLU(),nn.Linear(32,8))
        self.decoder = nn.Sequential(nn.Linear(8,32),nn.ReLU(),nn.Linear(32,96))

    def forward(self,x):
        return self.decoder(self.encoder(x)).reshape(-1,32,3)


class LSTMAE(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.LSTM(3,16,batch_first=True)
        self.decoder = nn.LSTM(16,16,batch_first=True)
        self.output = nn.Linear(16,3)

    def forward(self,x):
        _,(h,_) = self.encoder(x)
        # Repeat only encoded state, not original inputs; force compression.
        code = h[-1].unsqueeze(1).repeat(1,x.shape[1],1)
        z,_ = self.decoder(code)
        return self.output(z)


def reconstruction_scores(model,x):
    model.eval()
    with torch.no_grad():
        data = torch.tensor(x,dtype=torch.float32)
        return ((model(data)-data)**2).mean(dim=(1,2)).numpy()


def fit_ae(model,x):
    loader = DataLoader(TensorDataset(torch.tensor(x)),batch_size=64,shuffle=True,
                        generator=torch.Generator().manual_seed(42))
    optimizer = torch.optim.Adam(model.parameters(),lr=.004)
    for _ in range(20):
        model.train()
        for (batch,) in loader:
            optimizer.zero_grad()
            loss = nn.functional.mse_loss(model(batch),batch)
            loss.backward()
            optimizer.step()


def evaluate(name,val_scores,val_y,test_scores,test_y,fit_seconds):
    # A 95th percentile of healthy validation scores targets ~5% false
    # alarms under exchangeability; domain shifts may violate this target.
    threshold = float(np.quantile(val_scores[val_y==0],.95))
    alert = test_scores > threshold
    return {"model":name,"AP":float(average_precision_score(test_y,test_scores)),
            "ROC_AUC":float(roc_auc_score(test_y,test_scores)),
            "healthy_threshold":threshold,"test_FPR":float(alert[test_y==0].mean()),
            "test_recall":float(alert[test_y==1].mean()),"fit_seconds":fit_seconds}


def run():
    torch.set_num_threads(2)
    (train,train_y),(val,val_y),(test,test_y) = generate()
    assert not train_y.any()
    mean,scale = train.mean((0,1)),train.std((0,1))
    train,val,test = [(x-mean)/scale for x in (train,val,test)]
    flat = lambda x:x.reshape(len(x),-1)
    results = []
    start = time.perf_counter()
    pca = PCA(n_components=8).fit(flat(train))
    sec = time.perf_counter()-start
    score = lambda x:np.mean((flat(x)-pca.inverse_transform(pca.transform(flat(x))))**2,axis=1)
    results.append(evaluate("PCA",score(val),val_y,score(test),test_y,sec))
    start = time.perf_counter()
    forest = IsolationForest(n_estimators=100,random_state=42,n_jobs=2).fit(flat(train))
    sec = time.perf_counter()-start
    score = lambda x:-forest.score_samples(flat(x))
    results.append(evaluate("IsolationForest",score(val),val_y,score(test),test_y,sec))
    for name,cls in [("dense_AE",DenseAE),("LSTM_AE",LSTMAE)]:
        torch.manual_seed(42)
        model = cls()
        start = time.perf_counter()
        fit_ae(model,train)
        sec=time.perf_counter()-start
        results.append(evaluate(name,reconstruction_scores(model,val),val_y,
                                reconstruction_scores(model,test),test_y,sec))
    return {"synthetic":True,"fold_sizes":[len(train),len(val),len(test)],
            "test_prevalence":float(test_y.mean()),"models":results}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
