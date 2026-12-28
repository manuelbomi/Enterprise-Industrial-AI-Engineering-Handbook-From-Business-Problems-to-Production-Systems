"""Tiny local vision-language question answering with ViT and cross-attention.

Synthetic panels contain two colored geometric symbols. Questions identify
side and attribute. No real equipment, photos, pretrained checkpoints or
safety-critical interpretation. One-token vocabulary, not a chatbot.
"""
from __future__ import annotations
import json
import numpy as np
import torch
from torch import nn
from transformers import ViTConfig, ViTModel

SHAPES=("square","circle","triangle")
COLORS=("red","green","blue")
QUESTIONS=("left shape","left color","right shape","right color")
PALETTE=np.array([[.85,.14,.15],[.15,.82,.19],[.16,.23,.87]],dtype=np.float32)


def panel(shape_color_pairs,rng):
    """Two 32x32 abstract symbols, different jitter/size/background per sample."""
    image=rng.uniform(.025,.09,size=(32,32,3)).astype(np.float32)
    yy,xx=np.mgrid[:32,:32]
    for side,(shape,color) in enumerate(shape_color_pairs):
        cx=(8 if side==0 else 24)+rng.integers(-2,3)
        cy=16+rng.integers(-3,4); radius=rng.integers(4,7)
        if shape==0:
            mask=(abs(xx-cx)<=radius)&(abs(yy-cy)<=radius)
        elif shape==1:
            mask=((xx-cx)**2+(yy-cy)**2)<=radius**2
        else:
            height=yy-(cy-radius)
            mask=(height>=0)&(height<=2*radius)&(abs(xx-cx)<=height/2)
        image[mask]=PALETTE[color]
    image+=rng.normal(0,.025,image.shape).astype(np.float32)
    return np.clip(image,0,1).transpose(2,0,1)


def dataset(n,seed,*,compositional=False):
    if type(n)!=int or n<1:
        raise ValueError("Positive number of panels required")
    rng=np.random.default_rng(seed)
    # Reserve unseen diagonal (shape index=color index) combinations.
    ordinary=[(s,c) for s in range(3) for c in range(3) if s!=c]
    diagonal=[(s,s) for s in range(3)]
    images=[]; targets=[]
    for _ in range(n):
        if compositional:
            pairs=[diagonal[rng.integers(3)],ordinary[rng.integers(len(ordinary))]]
            if rng.random()<.5: pairs.reverse()
        else:
            pairs=[ordinary[rng.integers(len(ordinary))] for _ in range(2)]
        images.append(panel(pairs,rng))
        # Shape IDs 0..2, color IDs 3..5. All four questions per image are
        # assigned AFTER panel generation/split; no image shared across sets.
        targets.append([pairs[0][0],3+pairs[0][1],pairs[1][0],3+pairs[1][1]])
    return torch.tensor(np.stack(images)),torch.tensor(targets,dtype=torch.long)


class TinyVisionLanguage(nn.Module):
    def __init__(self):
        super().__init__()
        # Actual Hugging Face ViT image encoder created from random config.
        self.vision=ViTModel(ViTConfig(image_size=32,patch_size=4,num_channels=3,
              hidden_size=48,num_hidden_layers=2,num_attention_heads=4,intermediate_size=96))
        self.query=nn.Embedding(len(QUESTIONS),48)
        # The language query attends to visual patch representations.
        # Here the decoder emits one answer token from a six-token vocabulary.
        self.cross=nn.MultiheadAttention(48,4,batch_first=True)
        self.head=nn.Sequential(nn.LayerNorm(48),nn.Linear(48,64),nn.GELU(),nn.Linear(64,6))

    def forward(self,pixels):
        v=self.vision(pixel_values=pixels).last_hidden_state
        q=self.query.weight.unsqueeze(0).expand(len(pixels),-1,-1)
        attended,_=self.cross(q,v,v,need_weights=False)
        return self.head(q+attended)


def evaluate(model,images,labels,*,blank=False):
    model.eval(); outputs=[]
    with torch.no_grad():
        for batch in images.split(32):
            logits=model(torch.zeros_like(batch) if blank else batch)
            outputs.append(logits)
        prob=torch.cat(outputs).softmax(-1)
        conf,pred=prob.max(-1)
        correct=pred.eq(labels)
        accept=conf>=.8 # predeclared threshold, NOT field calibrated
    return {"panels":len(images),"questions":int(labels.numel()),
            "accuracy":float(correct.float().mean()),
            "by_question":{name:float(correct[:,i].float().mean()) for i,name in enumerate(QUESTIONS)},
            "confidence_0_8_coverage":float(accept.float().mean()),
            "conditional_accuracy":float(correct[accept].float().mean()) if accept.any() else None}


def run(epochs=12):
    if type(epochs)!=int or epochs<1:
        raise ValueError("Positive epoch count required")
    torch.manual_seed(42); torch.set_num_threads(2)
    train_x,train_y=dataset(600,42)
    test_x,test_y=dataset(120,4242)
    shift_x,shift_y=dataset(120,8424,compositional=True)
    model=TinyVisionLanguage()
    before=evaluate(model,test_x,test_y)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.002)
    trace=[]
    for epoch in range(epochs):
        model.train(); total=0.
        for ids in torch.randperm(len(train_x)).split(32):
            logits=model(train_x[ids]); loss=nn.functional.cross_entropy(logits.reshape(-1,6),train_y[ids].flatten())
            if not torch.isfinite(loss): raise RuntimeError("Nonfinite VLM loss")
            optimizer.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.); optimizer.step()
            total+=float(loss.detach())*len(ids)
        if epoch in (0,epochs-1) or (epoch+1)%3==0:
            trace.append({"epoch":epoch+1,"train_loss":total/len(train_x)})
    return {"synthetic":True,"train_seed":42,"iid_test_seed":4242,"compositional_test_seed":8424,
            "train_panels":len(train_x),"train_questions":int(train_y.numel()),"epochs":epochs,
            "model_parameters":sum(p.numel() for p in model.parameters()),"untrained":before,
            "heldout_iid":evaluate(model,test_x,test_y),"blank_image_ablation":evaluate(model,test_x,test_y,blank=True),
            "unseen_shape_color_pairs":evaluate(model,shift_x,shift_y),"loss_trace":trace}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
