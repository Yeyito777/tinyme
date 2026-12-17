"""Common tokenization and batch stream. Private replay is read only on the Mac."""
from pathlib import Path
from collections import Counter
import math,json,hashlib,sys,os
import numpy as np
P=Path(__file__).resolve().parents[1]
BASE=P.parent
if (BASE/'tok.py').is_file():
    sys.path.insert(0,str(BASE))
    V=BASE
else:
    V=BASE/'tiny-v1/weights'
    sys.path.insert(0,str(V))
from tok import BPE
tok=BPE.load(V/'tokenizer.json')
E=tok.eot
assert E==8191
T=96
K=32
D=20
LIM=79
def readrows(path):
    with path.open() as f:return [json.loads(line) for line in f]
def frame(context):
    assert len(context)%2==1
    return ''.join(('A: ' if i%2==0 else 'B: ')+s+'\n' for i,s in enumerate(context))+'B:'
def ids(context):
    xs=[E]+tok.encode(frame(context))
    assert xs[-2:]==[66,58]
    return xs

def target_text(a,v):
    # Canonical clean view. Pool just the action and focus words. The latter
    # is contextualized by the earlier action. No answer string enters here.
    pre=[E]+tok.encode('action')
    x=tok.encode(' '+a);y=tok.encode(' '+v);mid=tok.encode(' on')
    t=pre+x+mid+y
    if len(t)>D:raise ValueError((a,v,len(t)))
    return t,[0]*len(pre)+[1]*len(x)+[0]*len(mid)+[2]*len(y)
def alloc(n):
    return dict(seq=np.full((n,T+1),E,dtype=np.uint16), start=np.zeros(n,dtype=np.uint16),
                length=np.zeros(n,dtype=np.uint16), target=np.full((n,D),E,dtype=np.uint16),
                parts=np.zeros((n,D),dtype=np.uint8), label=np.zeros((n,2),dtype=np.int16))
def put(data,i,context,response,labels=None):
    assert context[-2:]==[66,58] and len(response)<=K and len(context)+len(response)<=T+1
    assert response[-1]==10 and len(response)>1
    x=context+response
    data['seq'][i,:len(x)]=x
    data['start'][i]=len(context)-1 # Colon position which predicts first answer token
    data['length'][i]=len(response)
    if labels:
        a,v,ia,iv=labels
        t,p=target_text(a,v)
        data['target'][i,:len(t)]=t
        data['parts'][i,:len(t)]=p
        data['label'][i]=ia,iv
def get(d,ix):return {k:v[ix] for k,v in d.items()}
def join(*ds):return {k:np.concatenate([x[k] for x in ds]) for k in ds[0]}
def save(name,d):
    dest=P/'corpus'/(name+'.npz')
    np.savez_compressed(dest,**d)
def load(name):
    with np.load(P/'corpus'/(name+'.npz')) as z:return {k:z[k].astype(np.int32) for k in z.files}
def pack(rows,classes,paired=False):
    raw=alloc(len(rows));mask=np.ones(len(rows),dtype=bool)
    n=0
    for i,r in enumerate(rows):
        ctx=ids(r['context']);ans=tok.encode(' '+r['answer']+'\n')
        if len(ctx)>LIM or len(ans)>K or len(ctx)+len(ans)>T+1 or ans[-1]!=10:
            mask[i]=False; continue
        a=r['act'];v=r['focus'].lower()
        put(raw,i,ctx,ans,[a,v,classes[0].get(a,-1),classes[1].get(v,-1)])
    if paired:mask=np.repeat(mask.reshape(-1,2).all(1),2)
    return get(raw,mask),[r for i,r in enumerate(rows) if mask[i]]
def replay(name,out,n,rng):
    raw=np.fromfile(BASE/name,dtype='<u2').reshape(-1,257)
    rng.shuffle(raw)
    i=0;data=alloc(n)
    for row in raw:
        starts=np.flatnonzero((row[1:]<32768)&(row[:-1]>=32768))+1
        rng.shuffle(starts)
        for s in starts:
            s=int(s)
            if s<4 or list(row[s-2:s]&8191)!=[66,58]:continue
            end=s
            while end<257 and row[end]<32768:end+=1
            if not 2<=end-s<=K or row[end-1]!=10:continue
            x=(row[:s]&8191).tolist()
            # Only keep the current dialogue, and its recent history.
            limit=T+1-(end-s)
            pos=max(len(x)-limit+1,max((j+1 for j,v in enumerate(x) if v==E),default=0))
            ctx=[E]+x[pos:]
            put(data,i,ctx,row[s:end].tolist())
            i+=1
            if i==n:break
        if i==n:break
    if i<n:raise ValueError((out,n,i))
    return data
def pack_sim():
    tr=readrows(P/'corpus/sim.jsonl');sa=readrows(P/'corpus/acts.jsonl')
    train=tr+sa
    classes=[{v:i for i,v in enumerate(sorted(set(x[key].lower() for x in train)))} for key in ('act','focus')]
    (P/'corpus/classes.json').write_text(json.dumps([list(c) for c in classes]))
    for key,rows,paired in [('sim',tr,True),('acts',sa,False),('devsim',readrows(P/'dev/sim.jsonl'),True),('devacts',readrows(P/'dev/acts.jsonl'),False)]:
        d,rr=pack(rows,classes,paired)
        print(key,len(rr),'/',len(rows),'supervised',int(d['length'].sum()),'mean length',round(float(d['length'].mean()),2),'max target',(d['target']!=E).sum(1).max())
        save(key,d)
        if key.startswith('dev'):
            (P/'dev'/(key+'.jsonl')).write_text(''.join(json.dumps(x)+'\n' for x in rr))
        assert all(tok.decode(row[int(s)+1:int(s)+1+int(l)].tolist())==' '+r['answer']+'\n' for row,s,l,r in zip(d['seq'],d['start'],d['length'],rr))
    print('classes',list(map(len,classes)))
def replay_cache():
    rng=np.random.default_rng(379)
    d=join(*(replay(name+'.u16',name,n,rng) for name,n in [('v2/casual',5400),('v2/skills',2000),('v2/voice',1300),('v1/me',3300)]))
    d=get(d,rng.permutation(len(d['seq'])))
    print('replay',len(d['seq']),int(d['length'].sum()))
    save('replay',d)
def batch_ids(seed,steps,paired=True):
    # identical sequence across variants; each step has 32 simulator rows (16 pairs),
    # 8 open action rows, 12 replay examples. Aux is never computed for replay.
    streams=iter(np.random.SeedSequence(seed).spawn(3))
    sim,act,repl=[load(s) for s in ('sim','acts','replay')]
    ns,na,nr=[len(q['start']) for q in (sim,act,repl)]
    def seq(n,c):
        rng=np.random.default_rng(next(streams))
        return np.concatenate([rng.permutation(n) for _ in range(math.ceil(steps*c/n))])[:steps*c].reshape(steps,c)
    idx=seq(ns//2,16)
    si=np.stack([idx*2,idx*2+1],axis=-1).reshape(steps,32)
    ai=seq(na,8)+ns;ri=seq(nr,12)+ns+na
    return join(sim,act,repl),np.hstack([si,ai,ri])
if __name__=='__main__':
    os.umask(0o077)
    if 'replay' in sys.argv:replay_cache()
    else:pack_sim()
