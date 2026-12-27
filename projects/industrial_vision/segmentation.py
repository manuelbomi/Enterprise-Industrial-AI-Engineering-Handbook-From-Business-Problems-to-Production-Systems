"""Tiny supervised U-Net vs calibrated OpenCV-style intensity residual.

Training is from scratch on synthetic grayscale pixels. No pretrained models.
TorchVision box IoU/NMS is demonstrated using connected-component proposals.
"""
import json
import time
import copy
import cv2
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
from torchvision.ops import box_iou,nms
from projects.industrial_vision.data import generate


def block(cin,cout):
    return nn.Sequential(nn.Conv2d(cin,cout,3,padding=1),nn.ReLU(),
                         nn.Conv2d(cout,cout,3,padding=1),nn.ReLU())


class TinyUNet(nn.Module):
    """Two encoder resolutions, bottleneck, skip-connected decoder."""
    def __init__(self):
        super().__init__()
        self.enc1=block(1,8)
        self.enc2=block(8,16)
        self.middle=block(16,24)
        self.up2=nn.ConvTranspose2d(24,16,2,stride=2)
        self.dec2=block(32,16)
        self.up1=nn.ConvTranspose2d(16,8,2,stride=2)
        self.dec1=block(16,8)
        self.out=nn.Conv2d(8,1,1)
        self.pool=nn.MaxPool2d(2)

    def forward(self,x):
        a=self.enc1(x)                    # N,8,64,64
        b=self.enc2(self.pool(a))         # N,16,32,32
        z=self.middle(self.pool(b))       # N,24,16,16
        z=self.dec2(torch.cat([self.up2(z),b],dim=1))
        z=self.dec1(torch.cat([self.up1(z),a],dim=1))
        return self.out(z)                # N,1,64,64 raw logits


def soft_dice_loss(logits,target):
    p=torch.sigmoid(logits)
    return 1-(2*(p*target).sum()+1)/(p.sum()+target.sum()+1)


def metric(mask,target):
    a,b=np.asarray(mask,dtype=bool),np.asarray(target,dtype=bool)
    if a.shape!=b.shape:
        raise ValueError("Pixel masks must have identical shapes")
    intersection=np.sum(a&b)
    union=np.sum(a|b)
    return {"dice":float(2*intersection/max(1,a.sum()+b.sum())),
            "iou":float(intersection/max(1,union))}


def residual(x):
    # Robust local illumination subtraction; rivets remain hard negatives.
    return np.stack([abs(im[0]-cv2.medianBlur((im[0]*255).astype(np.uint8),15)/255.) for im in x])[:,None]


def fixture_residual(x):
    # Known fixed-position rivets are not defects. Mask only the calibrated
    # fixture regions; misplaced parts or defects there need another check.
    scores=residual(x)
    yy,xx=np.mgrid[:64,:64]
    for cx,cy in ((10,10),(54,10),(10,54),(54,54)):
        scores[:,:,((xx-cx)**2+(yy-cy)**2)<=16]=0
    return scores


def normalize_image(x):
    # Per-image robust brightness centering uses only the current image.
    # This improves invariance to illumination, not physical calibration.
    return ((x-np.median(x,axis=(2,3),keepdims=True))/.15).astype(np.float32)


def predict(model,x):
    model.eval()
    with torch.no_grad():
        return np.concatenate([torch.sigmoid(model(torch.tensor(batch))).numpy()
                               for batch in np.array_split(x,max(1,len(x)//16))])


def select_threshold(scores,target,grid):
    return float(max(grid,key=lambda t:metric(scores>=t,target)["dice"]))


def boxes(mask):
    """Convert connected components to exclusive xyxy boxes for TorchVision."""
    contours,_=cv2.findContours(mask.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    out=[]
    for contour in contours:
        x,y,w,h=cv2.boundingRect(contour)
        if w*h>=3:
            out.append([x,y,x+w,y+h])
    return torch.tensor(out,dtype=torch.float32).reshape(-1,4)


def detection_overlap(predicted,truth):
    """Greedy matching at IoU>=.5, not full COCO mAP (no confidence curve)."""
    tp,fp,fn=0,0,0
    for a,b in zip(predicted,truth):
        proposals,actual=boxes(a[0]),boxes(b[0])
        if len(proposals) and len(actual):
            # Here all components have score 1; NMS is a demonstration of
            # eliminating redundant boxes. Real detectors return confidences.
            proposals=proposals[nms(proposals,torch.ones(len(proposals)),.5)]
        overlap=box_iou(proposals,actual)
        matched=0
        while overlap.numel() and overlap.max()>=.5:
            idx=int(overlap.argmax())
            i,j=divmod(idx,overlap.shape[1])
            matched+=1
            overlap[i,:]=-1
            overlap[:,j]=-1
        tp+=matched
        fp+=len(proposals)-matched
        fn+=len(actual)-matched
    return {"box_precision_at_iou50":tp/max(1,tp+fp),
            "box_recall_at_iou50":tp/max(1,tp+fn)}


def evaluate(name,scores,target,y,threshold):
    prediction=scores>=threshold
    out=metric(prediction,target)
    out.update(detection_overlap(prediction,target))
    # Explicit fixed minimum pixel count for human inspection queue.
    alarms=prediction.sum(axis=(1,2,3))>=6
    out.update(model=name,threshold=threshold,
               image_recall=float(alarms[y==1].mean()),
               healthy_false_alarm_rate=float(alarms[y==0].mean()))
    return out


def run():
    torch.set_num_threads(2)
    torch.manual_seed(42)
    (train,mtrain,_),(val,mval,_),_=generate()
    # The first exploratory test cohort informed design improvements:
    # use an independently seeded later cohort for this final comparison.
    test,mtest,ytest=generate(seed=2026)[2]
    results=[]
    for name,scorer in [("intensity_residual",residual),("fixture_residual",fixture_residual)]:
        threshold=select_threshold(scorer(val),mval,np.linspace(.05,.45,21))
        results.append(evaluate(name,scorer(test),mtest,ytest,threshold))
    train_norm,val_norm,test_norm=map(normalize_image,(train,val,test))
    model=TinyUNet()
    loader=DataLoader(TensorDataset(torch.tensor(train_norm),torch.tensor(mtrain)),batch_size=16,
                      shuffle=True,generator=torch.Generator().manual_seed(42))
    optimizer=torch.optim.Adam(model.parameters(),lr=.003)
    # Tiny positive pixels: weight the BCE, combine with overlap objective.
    # The weighting affects calibration; masks are scores, not calibrated risks.
    ratio=float((mtrain.size-mtrain.sum())/max(1,mtrain.sum()))
    criterion=nn.BCEWithLogitsLoss(pos_weight=torch.tensor(min(30.,ratio)))
    best_dice,best_state,best_epoch=-1.,None,0
    start=time.perf_counter()
    for epoch in range(12):
        model.train()
        for x,y in loader:
            optimizer.zero_grad()
            logits=model(x)
            loss=criterion(logits,y)+soft_dice_loss(logits,y)
            loss.backward()
            optimizer.step()
        dice=metric(predict(model,val_norm)>=.5,mval)["dice"]
        if dice>best_dice:
            best_dice,best_state,best_epoch=dice,copy.deepcopy(model.state_dict()),epoch+1
    model.load_state_dict(best_state)
    elapsed=time.perf_counter()-start
    threshold=select_threshold(predict(model,val_norm),mval,np.linspace(.1,.95,18))
    row=evaluate("tiny_UNet",predict(model,test_norm),mtest,ytest,threshold)
    row.update(fit_seconds=elapsed,best_epoch=best_epoch)
    results.append(row)
    return {"synthetic":True,"fold_sizes":[len(train),len(val),len(test)],
            "test_seed":2026,"test_prevalence":float(ytest.mean()),"models":results}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
