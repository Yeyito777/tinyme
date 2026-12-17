from pathlib import Path
import sys,os,json,math,time,functools
os.umask(0o077)
base=Path(__file__).resolve().parent
os.chdir(base)
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from net2 import GPT,gate,n_params
stage=sys.argv[1]
cfg=json.loads((base.parent/'config.json').read_text())
mx.random.seed(112)
m=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')},dtype=mx.bfloat16)
initial=sys.argv[2] if len(sys.argv)>2 else ('../v1/chat' if stage=='base' else 'base')
if initial.startswith('gate'):gate(m)
m.load_weights(initial+'.safetensors')
if stage.startswith('gate') and not initial.startswith('gate'):gate(m)
batch=16
rng=np.random.default_rng(1412)
def load(name):
    raw=np.fromfile(name+'.u16',dtype='<u2').reshape(-1,257)
    assert (raw[:,1:]<32768).any(axis=1).all()
    rng.shuffle(raw)
    return raw
valid=load('../v1/me-val')
casual=load('casual')
skills=load('skills')
contrast=load('contrast')
if stage=='base':
    parts=[casual[128:],skills[128:],contrast[128:]]
    peak=.00035
elif stage in ('plain','gate'):
    parts=[load('../v1/me'),casual[128:1628],skills[128:1528],contrast[128:1328],load('social')[128:1128]]
    peak=.00015
elif stage=='focus':
    parts=[load('refine')[128:],load('refine')[128:],contrast[1200:2800],skills[1500:2500],casual[1800:3000],load('../v1/me')[:1300]]
    peak=.00024
elif stage=='voice':
    parts=[load('voice'),load('refine')[128:900],casual[3400:4100],skills[1700:2200],contrast[1600:2100],load('../v1/me')[1300:3400]]
    peak=.00012
elif stage=='deep':
    d=load('deep')
    parts=[d[100:],d[100:],load('voice')]*1+[load('voice') for _ in range(4)]+[load('refine')[128:2128],contrast[1800:4300],skills[1000:2600],casual[3800:6300],load('social')[1400:1800],load('../v1/me')[:2200]]
    peak=.000222
else:raise ValueError(stage)
train=np.concatenate(parts)
rng.shuffle(train)
steps=math.ceil(len(train)/batch)
warm=min(55,max(1,steps//10))
schedule=optim.join_schedules([optim.linear_schedule(8e-6,peak,warm),optim.cosine_decay(peak,steps-warm,end=peak*.09)],[warm])
opt=optim.AdamW(learning_rate=schedule,betas=[.9,.95],weight_decay=.01)
def cost(model,x):
    logits=model((x[:,:-1]&8191).astype(mx.int32))
    y=x[:,1:]
    losses=nn.losses.cross_entropy(logits.astype(mx.float32),(y&8191).astype(mx.int32),reduction='none')
    mask=y<32768
    return (losses*mask).sum(),mask.sum()
def mean(model,x):
    a,b=cost(model,x)
    return a/b
value_grad=nn.value_and_grad(m,mean)
state=[m.state,opt.state]
@functools.partial(mx.compile,inputs=state,outputs=state)
def step(x):
    value,grad=value_grad(m,x)
    grad,_=optim.clip_grad_norm(grad,1.0)
    opt.update(m,grad)
    return value
def validate(rows):
    total=tokens=0
    for i in range(0,len(rows),batch):
        a,b=cost(m,mx.array(rows[i:i+batch]))
        mx.eval(a,b)
        total+=a.item();tokens+=b.item()
    return round(total/tokens,5)
def save(path):
    tmp=path+'.tmp.safetensors'
    m.save_weights(tmp)
    os.replace(tmp,path+'.safetensors')
start=time.monotonic()
print(stage,n_params(m),'steps',steps,'targets',int((train[:,1:]<32768).sum()),'input slots',len(train)*256,'parts',list(map(len,parts)),flush=True)
for j in range(steps):
    loss=step(mx.array(train[j*batch:(j+1)*batch]))
    mx.eval(loss,state)
    if not math.isfinite(loss.item()):raise ValueError('nonfinite loss')
    if j in (0,9) or (j+1)%100==0:
        print(j+1,round(loss.item(),4),'elapsed',round(time.monotonic()-start,1),flush=True)
    if j+1 in {round(steps*i/4) for i in range(1,5)}:
        scores=[validate(rows) for rows in (valid,casual[:128],skills[:128],contrast[:128])]
        print('step',j+1,'val me, casual, skills, contrast',scores,'seconds',round(time.monotonic()-start,1),flush=True)
        save(stage if j+1==steps else stage+'-'+str(round((j+1)*4/steps)))
print('DONE',stage,flush=True)
