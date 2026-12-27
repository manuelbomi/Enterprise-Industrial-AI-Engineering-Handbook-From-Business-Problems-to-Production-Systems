"""Whole-image defect screening: TorchVision MobileNetV3 vs visual features.

Build from scratch (weights=None); no pretrained downloads. Classifier gives
one image score, not localization or dimensional measurements.
"""
import copy
import json
import time
import numpy as np
import torch
from torch import nn
from torchvision.models import mobilenet_v3_small
from torch.utils.data import DataLoader,TensorDataset
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score,roc_auc_score,brier_score_loss
from projects.industrial_vision.data import generate
from projects.industrial_vision.segmentation import fixture_residual,normalize_image
from projects.structured_ml.common import select_policy,decision_value


def visual_features(x):
    residual=fixture_residual(x).reshape(len(x),-1)
    return np.stack([residual.mean(1),residual.max(1),np.quantile(residual,.99,axis=1)],axis=1)


def run():
    torch.set_num_threads(2)
    torch.manual_seed(42)
    (train,_,yt),(val,_,yv),(test,_,ye)=generate()
    # Different later batch for reporting; no parameter selection on it.
    test,_,ye=generate(seed=2026)[2]
    results=[]
    def add(name,pv,pe,seconds):
        threshold=select_policy(yv,pv,8,100,.5)
        alert=pe>=threshold
        tp=np.sum(alert & (ye==1))
        results.append({"model":name,"AP":float(average_precision_score(ye,pe)),
                        "ROC_AUC":float(roc_auc_score(ye,pe)),"raw_Brier":float(brier_score_loss(ye,pe)),
                        "precision":float(tp/max(1,alert.sum())),"recall":float(tp/ye.sum()),
                        "test_FPR":float(alert[ye==0].mean()),"threshold":threshold,
                        "scenario_value":decision_value(ye,pe,threshold,8,100,.5),"fit_seconds":seconds})
    start=time.perf_counter()
    linear=make_pipeline(StandardScaler(),LogisticRegression()).fit(visual_features(train),yt)
    sec=time.perf_counter()-start
    add("visual_features_logistic",linear.predict_proba(visual_features(val))[:,1],
        linear.predict_proba(visual_features(test))[:,1],sec)
    # MobileNet expects RGB; repeat grayscale channel. In actual transfer
    # learning use transforms associated with the approved pretrained weights.
    to_rgb=lambda x:np.repeat(normalize_image(x),3,axis=1)
    train,val,test=map(to_rgb,(train,val,test))
    model=mobilenet_v3_small(weights=None,num_classes=1)
    loader=DataLoader(TensorDataset(torch.tensor(train),torch.tensor(yt,dtype=torch.float32)),
                      batch_size=24,shuffle=True,generator=torch.Generator().manual_seed(42))
    optimizer=torch.optim.Adam(model.parameters(),lr=.002)
    criterion=nn.BCEWithLogitsLoss()
    def prob(x):
        model.eval()
        with torch.no_grad():
            return torch.sigmoid(model(torch.tensor(x))).numpy().ravel()
    best_ap,best=-1.,None
    start=time.perf_counter()
    for _ in range(6):
        model.train()
        for x,y in loader:
            optimizer.zero_grad()
            loss=criterion(model(x).ravel(),y)
            loss.backward()
            optimizer.step()
        ap=average_precision_score(yv,prob(val))
        if ap>best_ap:
            best_ap,best=ap,copy.deepcopy(model.state_dict())
    model.load_state_dict(best)
    sec=time.perf_counter()-start
    add("MobileNetV3_small_scratch",prob(val),prob(test),sec)
    return {"synthetic":True,"test_seed":2026,"fold_sizes":[len(yt),len(yv),len(ye)],
            "test_prevalence":float(ye.mean()),"models":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
