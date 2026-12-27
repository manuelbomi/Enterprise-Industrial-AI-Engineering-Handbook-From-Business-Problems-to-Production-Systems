"""Small healthy-only visual anomaly concepts, NOT full PatchCore/EfficientAD.

Nearest normal patches with handcrafted descriptors illustrate PatchCore's
memory idea; frozen random teacher + student illustrates feature discrepancy.
Full published systems use different backbones, training and scoring.
"""
import json
import time
import numpy as np
import torch
from torch import nn
from sklearn.neighbors import NearestNeighbors
from sklearn.metrics import average_precision_score,roc_auc_score
from projects.industrial_vision.data import generate


def patch_features(x):
    """Nonoverlapping 8x8 local descriptors; no external backbone required."""
    patches=x[:,0].reshape(len(x),8,8,8,8).transpose(0,1,3,2,4).reshape(len(x),64,8,8)
    mean=patches.mean((2,3))
    std=patches.std((2,3))
    dx=np.abs(np.diff(patches,axis=3)).mean((2,3))
    dy=np.abs(np.diff(patches,axis=2)).mean((2,3))
    return np.stack([mean,std,dx,dy],axis=-1)


class LocalNet(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.net=nn.Sequential(nn.Conv2d(1,width,3,padding=1),nn.ReLU(),
                               nn.Conv2d(width,8,3,padding=1))

    def forward(self,x):
        return self.net(x)


def teacher_student(train):
    torch.manual_seed(42)
    teacher=LocalNet(12).eval()
    teacher.requires_grad_(False)
    student=LocalNet(8)
    optimizer=torch.optim.Adam(student.parameters(),lr=.003)
    rng=np.random.default_rng(42)
    for _ in range(12):
        for batch in np.array_split(rng.permutation(len(train)),12):
            x=torch.tensor(train[batch])
            with torch.no_grad():
                target=teacher(x)
            optimizer.zero_grad()
            loss=nn.functional.mse_loss(student(x),target)
            loss.backward()
            optimizer.step()
    def score(x):
        student.eval()
        with torch.no_grad():
            t=torch.tensor(x)
            return ((student(t)-teacher(t))**2).mean(1,keepdim=True).numpy()
    return score


def image_score(maps):
    # Mean of largest 1% residuals; less sensitive to one noisy pixel.
    a=maps.reshape(len(maps),-1)
    k=max(1,a.shape[1]//100)
    return np.partition(a,-k,axis=1)[:,-k:].mean(1)


def evaluate(name,scorer,val,yval,test,ytest,mtest,seconds):
    v=image_score(scorer(val))
    tmap=scorer(test)
    scores=image_score(tmap)
    threshold=float(np.quantile(v[yval==0],.95))
    alert=scores>threshold
    return {"model":name,"image_AP":float(average_precision_score(ytest,scores)),
            "image_ROC_AUC":float(roc_auc_score(ytest,scores)),
            "pixel_AP":float(average_precision_score(mtest.ravel(),tmap.ravel())),
            "healthy_threshold":threshold,"test_FPR":float(alert[ytest==0].mean()),
            "test_recall":float(alert[ytest==1].mean()),"fit_seconds":seconds}


def run():
    torch.set_num_threads(2)
    (train,_,ytrain),(val,_,yval),(test,mtest,ytest)=generate(
        counts=(180,90,120),prevalences=(0,.4,.45))
    assert not ytrain.any()
    results=[]
    # Patch memory stores a deterministic subset of normal descriptors only.
    start=time.perf_counter()
    features=patch_features(train).reshape(-1,4)
    mean,scale=features.mean(0),np.maximum(features.std(0),1e-6)
    memory=((features-mean)/scale)[::3]
    nn_model=NearestNeighbors(n_neighbors=1).fit(memory)
    sec=time.perf_counter()-start
    def memory_score(x):
        f=patch_features(x)
        d=nn_model.kneighbors(((f-mean)/scale).reshape(-1,4),return_distance=True)[0]
        # Nearest patch distance map expanded to pixel resolution (coarse).
        return d.reshape(-1,1,8,8).repeat(8,axis=2).repeat(8,axis=3)
    results.append(evaluate("normal_patch_memory",memory_score,val,yval,test,ytest,mtest,sec))
    start=time.perf_counter()
    scorer=teacher_student(train)
    sec=time.perf_counter()-start
    results.append(evaluate("local_teacher_student",scorer,val,yval,test,ytest,mtest,sec))
    return {"synthetic":True,"fold_sizes":[len(train),len(val),len(test)],
            "test_prevalence":float(ytest.mean()),"memory_patches":len(memory),"models":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
