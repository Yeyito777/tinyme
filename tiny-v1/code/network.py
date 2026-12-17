import torch
from torch import nn
from torch.nn import functional as F
from safetensors.torch import load_file

class Norm(nn.RMSNorm):
    def __init__(self,size): super().__init__(size,eps=1e-5)
    def forward(self,x):
        return F.rms_norm(x,(x.shape[-1],),self.weight.to(x.dtype),1e-5)

class Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.qkv=nn.Linear(320,960,bias=False)
        self.proj=nn.Linear(320,320,bias=False)
        self.qn=Norm(64)
        self.kn=Norm(64)
        phase=torch.outer(torch.arange(256),10000**(-torch.arange(32)/32))
        self.register_buffer('c',phase.cos(),persistent=False)
        self.register_buffer('s',phase.sin(),persistent=False)

    def forward(self,x):
        b,t,d=x.shape
        q,k,v=self.qkv(x).view(b,t,3,5,64).permute(2,0,3,1,4).unbind(0)
        c=self.c[:t].to(x.dtype)
        s=self.s[:t].to(x.dtype)
        def rope(z):
            a,b=z.chunk(2,-1)
            return torch.cat((a*c-b*s,b*c+a*s),-1)
        z=F.scaled_dot_product_attention(rope(self.qn(q)),rope(self.kn(k)),v,is_causal=True)
        return self.proj(z.transpose(1,2).reshape(b,t,d))

class MLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc=nn.Linear(320,1280,bias=False)
        self.out=nn.Linear(1280,320,bias=False)
    def forward(self,x):return self.out(F.gelu(self.fc(x)))

class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.n1,self.n2=Norm(320),Norm(320)
        self.attn=Attention()
        self.mlp=MLP()
    def forward(self,x):
        x=x+self.attn(self.n1(x))
        return x+self.mlp(self.n2(x))

class Tiny(nn.Module):
    def __init__(self,path):
        super().__init__()
        self.emb=nn.Embedding(8192,320)
        self.blocks=nn.Sequential(*[Block() for _ in range(6)])
        self.norm=Norm(320)
        self.load_state_dict(load_file(path))
    def forward(self,ids):
        w=self.emb.weight
        if ids.is_cuda:w=w.bfloat16()
        return F.linear(self.norm(self.blocks(F.embedding(ids,w))),w)

if __name__=='__main__':
    torch.set_num_threads(2)
    m=Tiny('weights/random-step0.safetensors')
    print(sum(p.numel() for p in m.parameters()))
    y=m(torch.tensor([[8191,11,23,575,13,777]]))[0,-1,:8]
    print(y)
    ref=torch.tensor([0.5059975981712341,0.7630835175514221,0.1406879425048828,-0.21275685727596283,-0.1694602370262146,0.36657094955444336,-0.7628917694091797,0.012395870871841908])
    print((y-ref).abs().max())
