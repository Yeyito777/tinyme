"""One offline Mac pass on masked Discord windows. No message text in logs."""
from pathlib import Path
import sys,os,json,math,time,functools
os.umask(0o077)
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from model import GPT
test='--test' in sys.argv
cfg=json.loads((base.parent/'config.json').read_text())
m=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')},dtype=mx.bfloat16)
m.load_weights(str(base.parent/'random-step0.safetensors' if test else base/'chat.safetensors'))
batch=16
rng=np.random.default_rng(1412)
def load(name):
    raw=np.fromfile(base/(name+'.u16'),dtype='<u2').reshape(-1,257)
    assert (raw[:,1:]<32768).any(axis=1).all()
    rng.shuffle(raw)
    return raw
train,valid=load('me'),load('me-val')
if test:train,valid=train[:48],valid[:16]
steps=math.ceil(len(train)/batch)
warm=min(16,max(1,steps//10))
schedule=optim.join_schedules([optim.linear_schedule(5e-6,1.2e-4,warm),optim.cosine_decay(1.2e-4,steps-warm,end=1e-5)],[warm])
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
def validate():
    total=tokens=0
    for i in range(0,len(valid),batch):
        a,b=cost(m,mx.array(valid[i:i+batch]))
        mx.eval(a,b)
        total+=a.item();tokens+=b.item()
    return total/tokens
def save(path):
    tmp=base/(path+'.tmp.safetensors')
    m.save_weights(str(tmp))
    os.replace(tmp,base/(path+'.safetensors'))
start=time.monotonic()
best=(float('inf'),None)
initial=validate()
print('initial',initial,'steps',steps,'training targets',int((train[:,1:]<32768).sum()),flush=True)
for j in range(steps):
    loss=step(mx.array(train[j*batch:(j+1)*batch]))
    mx.eval(loss,state)
    if not math.isfinite(loss.item()):raise ValueError('nonfinite loss')
    if j+1 in {round(steps*i/4) for i in range(1,5)}:
        v=validate()
        print('step',j+1,'validation',v,'seconds',round(time.monotonic()-start,2),flush=True)
        if not test:save('me-'+str(j+1))
        if v<best[0]:best=(v,j+1)
if not test:
    import shutil
    shutil.copyfile(base/('me-'+str(best[1])+'.safetensors'),base/'me.tmp')
    os.replace(base/'me.tmp',base/'me.safetensors')
print('selected',best,flush=True)
