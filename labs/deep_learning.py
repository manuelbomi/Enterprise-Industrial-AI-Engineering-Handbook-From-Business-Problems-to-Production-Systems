"""Small PyTorch shape and training examples; synthetic signals only."""
import torch
from torch import nn
class LSTMClassifier(nn.Module):
    def __init__(self):
        super().__init__(); self.rnn=nn.LSTM(6,32,batch_first=True); self.head=nn.Linear(32,1)
    def forward(self,x): return self.head(self.rnn(x)[0][:,-1]).squeeze(-1)
class SignalCNN(nn.Module):
    def __init__(self):
        super().__init__(); self.net=nn.Sequential(nn.Conv1d(6,32,7,padding=3),nn.ReLU(),nn.Conv1d(32,64,5,padding=2),nn.ReLU(),nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Linear(64,1))
    def forward(self,x): return self.net(x.transpose(1,2)).squeeze(-1)
class Autoencoder(nn.Module):
    def __init__(self):
        super().__init__(); self.encoder=nn.Sequential(nn.Linear(6,16),nn.ReLU(),nn.Linear(16,2)); self.decoder=nn.Sequential(nn.Linear(2,16),nn.ReLU(),nn.Linear(16,6))
    def forward(self,x): return self.decoder(self.encoder(x))
class SequenceAE(nn.Module):
    def __init__(self):
        super().__init__(); self.enc=nn.LSTM(6,16,batch_first=True); self.dec=nn.LSTM(16,16,batch_first=True); self.out=nn.Linear(16,6)
    def forward(self,x):
        _,(h,_)=self.enc(x); return self.out(self.dec(h[-1].unsqueeze(1).expand(-1,x.size(1),-1))[0])
def run():
    torch.manual_seed(42); torch.set_num_threads(2)
    x=torch.randn(128,60,6); y=(x[:,-10:,2].mean(1)>0).float()
    for model in [LSTMClassifier(),SignalCNN()]:
        opt=torch.optim.AdamW(model.parameters(),lr=.003)
        for _ in range(10):
            loss=nn.functional.binary_cross_entropy_with_logits(model(x[:96]),y[:96]); opt.zero_grad(); loss.backward(); opt.step()
        print(type(model).__name__,'held-out accuracy',((model(x[96:])>0)==y[96:].bool()).float().mean().item())
    healthy=torch.randn(256,1)*torch.tensor([[1.,2.,.5,1.,.2,3.]])+torch.randn(256,6)*.1
    ae=Autoencoder(); opt=torch.optim.AdamW(ae.parameters(),lr=.01)
    for _ in range(100):
        loss=nn.functional.mse_loss(ae(healthy[:192]),healthy[:192]); opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        threshold=((ae(healthy[192:])-healthy[192:])**2).mean(1).quantile(.99)
        print('AE threshold',threshold.item(),'anomaly score',((ae(torch.ones(1,6)*8)-8)**2).mean().item())
    print('Sequence AE shape',SequenceAE()(x[:2]).shape)
if __name__=='__main__': run()
