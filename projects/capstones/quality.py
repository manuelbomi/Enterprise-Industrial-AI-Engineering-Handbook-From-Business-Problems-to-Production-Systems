"""Synthetic camera + process measurements → classical CV / small CNN → review.

Training/validation/holdout use independent component IDs and RNGs. Brightness
shift affects test images. A positive decision requests human inspection only.
"""
import cv2
import numpy as np
import torch
from torch import nn
from sklearn.linear_model import LogisticRegression
from projects.capstones.common import metric, choose_threshold, write_reviews, emit


def fixture(seed,n,shift):
    rng=np.random.default_rng(seed)
    images=[]; process=[]; truth=[]
    for _ in range(n):
        # Process reading is correlated with, but not determinative of, defect.
        temperature=rng.normal(0,1)
        defect=rng.random()<1/(1+np.exp(-(-1.3+.7*temperature)))
        im=rng.normal(145+shift,13,(32,32))
        if defect:
            row,col=rng.integers(4,25,size=2)
            im[row:row+3,col:col+5]-=rng.uniform(18,65)
        # Healthy scratches/lighting nuisance can resemble a defect.
        if rng.random()<.18: im[10:12,5:22]-=rng.uniform(8,35)
        images.append(np.uint8(np.clip(im,0,255)));process.append(temperature);truth.append(int(defect))
    return np.array(images),np.array(process),np.array(truth)


def image_features(im, process):
    if im.shape!=(32,32) or im.dtype!=np.uint8 or not np.isfinite(process):
        raise ValueError("invalid camera/process contract")
    smooth=cv2.GaussianBlur(im,(5,5),0)
    residual=smooth.astype(float)-im.astype(float)
    return [float(np.std(im)),float(np.percentile(residual,99)),float(np.max(residual)),float(process)]


def run():
    torch.set_num_threads(1);torch.manual_seed(1411)
    (a,pa,y),(b,pb,yv),(c,pc,yt)=[fixture(1411,320,0),fixture(1412,100,4),fixture(1413,160,-18)]
    feats=lambda imgs,s:[image_features(i,t) for i,t in zip(imgs,s)]
    cv=LogisticRegression(max_iter=300).fit(feats(a,pa),y)
    class VisionNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.image=nn.Sequential(nn.Conv2d(1,8,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
                         nn.Conv2d(8,12,3,padding=1),nn.ReLU(),nn.AdaptiveMaxPool2d(1),nn.Flatten())
            self.out=nn.Linear(13,1)
        def forward(self,im,sensor):
            return self.out(torch.cat((self.image(im),sensor[:,None]),1)).squeeze(1)
    net=VisionNet();opt=torch.optim.Adam(net.parameters(),lr=.012)
    # Per-image centering is available at inference; robust to uniform lighting.
    def tensors(imgs,s):
        normalized=(imgs.astype(np.float32)-imgs.mean(axis=(1,2),keepdims=True))/40
        return torch.tensor(normalized,dtype=torch.float32)[:,None],torch.tensor(s,dtype=torch.float32)
    x,s=tensors(a,pa); target=torch.tensor(y,dtype=torch.float32)
    for _ in range(35):
        opt.zero_grad(); loss=nn.functional.binary_cross_entropy_with_logits(net(x,s),target)
        loss.backward();opt.step()
    def pred(imgs,s):
        with torch.no_grad():return torch.sigmoid(net(*tensors(imgs,s))).numpy()
    candidates={"prior":(np.full(len(b),y.mean()),np.full(len(c),y.mean())),
                "opencv_tabular":(cv.predict_proba(feats(b,pb))[:,1],cv.predict_proba(feats(c,pc))[:,1]),
                "tiny_cnn_sensor":(pred(b,pb),pred(c,pc))}
    validation={};holdout={}
    for name,(v,t) in candidates.items():
        cutoff=choose_threshold(yv,v,10,80)
        validation[name]=metric(yv,v,cutoff,10,80);holdout[name]=metric(yt,t,cutoff,10,80)
    chosen=min(validation,key=lambda n:validation[n]["error_cost_usd"])
    ledger=write_reviews("quality-demo","quality-review",
                         [(i,{"defect_probability":float(p),"disposition":"inspect"})
                          for i,p in enumerate(candidates[chosen][1]) if p>=holdout[chosen]["threshold"]],chosen)
    return {"sizes":[320,100,160],"seeds":[1411,1412,1413],"validation":validation,
            "holdout":holdout,"selected_on_validation":chosen,"ledger":ledger,
            "boundary":"No reject or machine motion; existing inspection unchanged."}


if __name__=="__main__":emit(run)
