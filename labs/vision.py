"""Synthetic dimensional inspection and U-Net segmentation training step."""
import cv2
import numpy as np
import torch
from torch import nn
class UNet(nn.Module):
    def __init__(self):
        super().__init__(); self.enc=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU()); self.mid=nn.Sequential(nn.Conv2d(16,32,3,padding=1),nn.ReLU()); self.up=nn.ConvTranspose2d(32,16,2,stride=2); self.out=nn.Conv2d(32,1,1)
    def forward(self,x):
        skip=self.enc(x); z=self.mid(nn.functional.max_pool2d(skip,2)); return self.out(torch.cat([skip,self.up(z)],1))
def run():
    torch.set_num_threads(2)
    image=np.zeros((256,256),np.uint8); cv2.circle(image,(128,128),50,255,-1)
    contours,_=cv2.findContours(image,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    _,radius=cv2.minEnclosingCircle(contours[0]); print('Synthetic diameter mm',2*radius*.1)
    x=torch.tensor(image/255,dtype=torch.float32)[None,None]; y=x.clone(); model=UNet(); opt=torch.optim.Adam(model.parameters())
    loss=nn.functional.binary_cross_entropy_with_logits(model(x),y); opt.zero_grad(); loss.backward(); opt.step(); print('U-Net training step loss',loss.item())
if __name__=='__main__': run()
