import time,sys,os,math,json
from pathlib import Path
import numpy as np
from network import Tiny,torch,F
from safetensors.torch import save_file

def orth(g):
    x=g.bfloat16()
    x=x/(x.float().norm(dim=(1,2),keepdim=True)+1e-7).bfloat16()
    for i in range(5):
        a=x@x.mT
        b=torch.baddbmm(a,a,a,beta=-4.775,alpha=2.0315)
        x=torch.baddbmm(x,b,x,beta=3.4445)
    return x

class Optim:
    def __init__(self,m,chat):
        self.hidden=[p for n,p in m.named_parameters() if p.ndim==2 and n.startswith('blocks')]
        self.velocity=[torch.zeros_like(p) for p in self.hidden]
        self.norms=[p for p in m.parameters() if p.ndim==1]
        self.lr=torch.tensor(0.,device='cuda')
        self.mu_lr=torch.tensor(0.,device='cuda')
        self.adam=torch.optim.AdamW([dict(params=[m.emb.weight],weight_decay=.1),dict(params=self.norms,weight_decay=0.)],lr=self.lr,betas=(.9,.95),fused=True,capturable=True)
    @torch.no_grad()
    def step(self):
        self.adam.step()
        g=[p.grad for p in self.hidden]
        torch._foreach_lerp_(self.velocity,g,.05)
        u=torch._foreach_lerp(g,self.velocity,.95)
        sq=torch.cat([z.view(-1,320,320) for z in u if z.numel()<=320*960])
        wide=torch.stack([z if z.shape[0]==320 else z.T for z in u if z.numel()==320*1280])
        sm=orth(sq).float()*self.mu_lr
        lg=orth(wide).float()*self.mu_lr
        i=j=0
        for p in self.hidden:
            if p.numel()==320*1280:
                if p.shape[0]==320:p.sub_(lg[j])
                else:p.sub_(lg[j].T,alpha=2.)
                j+=1
            else:
                n=p.shape[0]//320
                p.sub_(sm[i:i+n].reshape_as(p));i+=n

def load(name):
    raw=np.fromfile('data/'+name+'.u16',dtype=np.uint16).reshape(-1,257)
    return torch.tensor(raw.astype(np.int32),device='cuda')

def loss(m,rows,reduce='mean'):
    with torch.autocast('cuda',dtype=torch.bfloat16,cache_enabled=False):
        logits=m(rows[:,:-1]&8191)
        y=rows[:,1:].long()
        y=y.masked_fill(y>=32768,-100)
        return F.cross_entropy(logits.flatten(0,1),y.flatten(),reduction=reduce)

@torch.no_grad()
def evaluate(m,valid):
    score=sum(loss(m,v,'sum') for v in valid.split(32))
    return (score/(valid[:,1:]<32768).sum()).item()

def save(m,name):
    path='out/'+name+'.safetensors'
    save_file({k:v.detach().cpu().contiguous() for k,v in m.state_dict().items()},path+'.tmp')
    os.replace(path+'.tmp',path)
    print('saved',name,flush=True)

def stage(name,path):
    chat=name=='chat'
    data=load(name)
    val=load(name+'-val')
    batch=64
    steps=len(data)//batch
    m=Tiny(path).cuda()
    opt=Optim(m,chat)
    static=data[:batch].clone()
    params=list(m.parameters())
    print(name,'start',steps,'val',evaluate(m,val),flush=True)
    def step():
        m.zero_grad(set_to_none=True)
        ce=loss(m,static)
        ce.backward()
        torch.nn.utils.clip_grad_norm_(params,1.,foreach=True)
        opt.step()
        return ce.detach()
    def set_lr(i):
        x=i/steps
        factor=min(1.,(i+1)/100.,(1-x)/(.35 if chat else .22))
        opt.lr.fill_(factor*(.00065 if chat else .003))
        opt.mu_lr.fill_(factor*(.004 if chat else .02))
    begin=time.monotonic()
    graph=torch.cuda.CUDAGraph()
    for i in range(steps):
        static.copy_(data[i*batch:(i+1)*batch])
        set_lr(i)
        if i<5:
            ce=step()
        else:
            if i==5:
                torch.cuda.synchronize()
                with torch.cuda.graph(graph):
                    ce=step()
            graph.replay()
        if i in (0,5,20,50) or (i+1)%250==0 or i+1==steps:
            value=ce.item()
            sec=time.monotonic()-begin
            print(name,i+1,'loss',round(value,4),'seconds',round(sec,2),'tok/s',int((i+1)*batch*256/sec),'VRAM',round(torch.cuda.max_memory_allocated()/1e9,2),flush=True)
            if not math.isfinite(value): raise RuntimeError('unstable')
        if (i+1)%1526==0 or i+1==steps or i==249:
            v=evaluate(m,val)
            print(name,'step',i+1,'val',round(v,5),flush=True)
            if not math.isfinite(v):raise RuntimeError('invalid validation loss')
            if i+1==steps:save(m,name)
            elif (i+1)%1526==0:save(m,name+'-'+str(i+1))
    torch.cuda.synchronize()

if __name__=='__main__':
    torch.manual_seed(42)
    Path('out').mkdir(exist_ok=True)
    print(torch.cuda.get_device_name(),torch.__version__)
    with torch.cuda.stream(torch.cuda.Stream()):
        if not Path('out/english.safetensors').exists():
            stage('english','weights/random-step0.safetensors')
        stage('chat','out/english.safetensors')
    print('DONE',flush=True)
