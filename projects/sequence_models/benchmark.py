"""Compare feature ML, LSTM, GRU, 1D CNN and causal TCN on one fleet task.

Run: python -m projects.sequence_models.benchmark
Local CPU, synthetic data only; no downloaded model weights.
"""
import json
import time
import copy
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from xgboost import XGBClassifier
from projects.sequence_models.data import generate, windows, normalize, tabular_summary
from projects.structured_ml.common import select_policy, decision_value


class Recurrent(nn.Module):
    """LSTM has cell+hidden state; GRU has a single gated hidden state."""
    def __init__(self, channels=4, kind="lstm"):
        super().__init__()
        cls = nn.LSTM if kind == "lstm" else nn.GRU
        self.recurrent = cls(channels, 24, batch_first=True)
        self.head = nn.Linear(24, 1)

    def forward(self, x):
        history, _ = self.recurrent(x)    # [batch,time,hidden]
        return self.head(history[:, -1]).squeeze(-1)   # raw logits


class Conv1D(nn.Module):
    """Local patterns with average pooling; no causal claim for symmetric padding."""
    def __init__(self, channels=4):
        super().__init__()
        self.net = nn.Sequential(nn.Conv1d(channels, 24, 5, padding=2), nn.ReLU(),
                                 nn.Conv1d(24,24,3,padding=1), nn.ReLU(),
                                 nn.AdaptiveAvgPool1d(1))
        self.head = nn.Linear(24,1)

    def forward(self, x):
        return self.head(self.net(x.transpose(1,2)).squeeze(-1)).squeeze(-1)


class CausalBlock(nn.Module):
    """Left padding only: changing future samples cannot alter earlier outputs."""
    def __init__(self, hidden, dilation):
        super().__init__()
        self.padding = 2*dilation
        self.conv = nn.Conv1d(hidden,hidden,3,dilation=dilation)

    def forward(self, x):
        padded = nn.functional.pad(x, (self.padding,0))
        return torch.relu(x+self.conv(padded))   # residual connection


class TCN(nn.Module):
    def __init__(self, channels=4):
        super().__init__()
        self.embed = nn.Conv1d(channels,24,1)
        self.blocks = nn.Sequential(*(CausalBlock(24,d) for d in (1,2,4,8)))
        self.head = nn.Linear(24,1)

    def forward(self,x):
        z = self.blocks(self.embed(x.transpose(1,2)))
        return self.head(z[:,:,-1]).squeeze(-1)


def scores(model, x):
    model.eval()
    with torch.no_grad():
        return torch.sigmoid(model(torch.as_tensor(x,dtype=torch.float32))).numpy()


def fit_network(model, train_x, train_y, tune_x, tune_y, seed=42, epochs=10):
    """Use only tune fold for early model selection. Never touch policy/test."""
    loader = DataLoader(TensorDataset(torch.tensor(train_x,dtype=torch.float32),
                                      torch.tensor(train_y,dtype=torch.float32)),
                        batch_size=64, shuffle=True,
                        generator=torch.Generator().manual_seed(seed))
    optimizer = torch.optim.Adam(model.parameters(),lr=.003)
    criterion = nn.BCEWithLogitsLoss()
    best_ap, best_state, best_epoch = -1., None, 0
    for epoch in range(epochs):
        model.train()
        for x,y in loader:
            optimizer.zero_grad()
            loss = criterion(model(x),y)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            optimizer.step()
        ap = average_precision_score(tune_y,scores(model,tune_x))
        if ap > best_ap:
            best_ap, best_state, best_epoch = ap, copy.deepcopy(model.state_dict()), epoch+1
    model.load_state_dict(best_state)
    return best_epoch


def evaluate(name, policy_y, policy_p, test_y, test_p, fit_seconds, best_epoch=None):
    # Daily opportunity proxy; overlapping five-day labels are NOT distinct
    # failures. Verify event/work-order economics before operational use.
    threshold = select_policy(policy_y,policy_p,250,8000,.6)
    alert = test_p >= threshold
    tp = (alert & (test_y == 1)).sum()
    row = {"model":name,"AP":float(average_precision_score(test_y,test_p)),
           "ROC_AUC":float(roc_auc_score(test_y,test_p)),
           "raw_Brier":float(brier_score_loss(test_y,test_p)),
           "precision":float(tp/max(1,alert.sum())),"recall":float(tp/test_y.sum()),
           "threshold":threshold,"alerts":int(alert.sum()),
           "scenario_row_value":decision_value(test_y,test_p,threshold,250,8000,.6),
           "fit_seconds":fit_seconds}
    if best_epoch is not None:
        row["best_epoch"] = best_epoch
    return row


def run():
    torch.set_num_threads(2)
    torch.manual_seed(42)
    folds = windows(*generate())
    xs, _, _ = normalize(folds)
    ys = [f[1] for f in folds]
    if any(len(np.unique(y)) != 2 for y in ys):
        raise ValueError("Need both classes in each fold")
    train_x,tune_x,policy_x,test_x = xs
    train_y,tune_y,policy_y,test_y = ys
    prior = train_y.mean()
    results = [evaluate("training_prior",policy_y,np.full(len(policy_y),prior),
                        test_y,np.full(len(test_y),prior),0.)]
    # Feature baselines see the same time windows; no extra future samples.
    for name, model in [("summary_logistic",LogisticRegression(max_iter=1000)),
                        ("summary_XGBoost",XGBClassifier(n_estimators=100,max_depth=3,
                                                         learning_rate=.05,n_jobs=2,random_state=42))]:
        start = time.perf_counter()
        model.fit(tabular_summary(train_x),train_y)
        seconds = time.perf_counter()-start
        results.append(evaluate(name,policy_y,model.predict_proba(tabular_summary(policy_x))[:,1],
                                test_y,model.predict_proba(tabular_summary(test_x))[:,1],seconds))
    for name,make_model in [("LSTM",lambda:Recurrent(kind="lstm")),
                            ("GRU",lambda:Recurrent(kind="gru")),("1D_CNN",Conv1D),("TCN",TCN)]:
        torch.manual_seed(42)
        model = make_model()
        start = time.perf_counter()
        epoch = fit_network(model,train_x,train_y,tune_x,tune_y)
        seconds = time.perf_counter()-start
        results.append(evaluate(name,policy_y,scores(model,policy_x),test_y,scores(model,test_x),seconds,epoch))
    return {"synthetic":True,"window_days":24,"horizon_days":5,"fold_sizes":[len(y) for y in ys],
            "prevalence":[float(y.mean()) for y in ys],"models":results}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
