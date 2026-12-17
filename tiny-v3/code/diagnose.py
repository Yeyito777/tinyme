"""Development diagnostics for the latent space. Only aggregate scores leave this script."""
from respond import *
from prefs import forced
def u(x):
    return x/(np.linalg.norm(x,axis=-1,keepdims=True)+1e-9)
def c(x):
    return u(x-x.mean(0,keepdims=True))
def flatten(x):
    return x.reshape(len(x),-1)
def geometry(x):
    # Average cosine across distinct samples, then spectral participation
    # ratio of the *centered* sample covariance. These are separate notions.
    x=flatten(x).astype(np.float64)
    xn=u(x);n=len(x)
    cos=((xn.sum(0)**2).sum()-n)/(n*(n-1))
    x=x-x.mean(0)
    cov=x.T@x
    return dict(cos=round(float(cos),5),rms=round(float(np.sqrt(np.square(x).mean())),6),
                rank=round(float(np.trace(cov)**2/np.square(cov).sum()),3))
def align(q,t,both):
    # Symmetric pair matching removes constant target preference.
    raw=(u(q)*u(t)).sum(-1)
    q=c(q);t=c(t)
    corr=(q*t).sum(-1)
    idx=np.random.default_rng(3737).permutation(len(q))
    perm=np.empty_like(idx);perm[idx]=np.roll(idx,1)
    wrong=(q*t[perm]).sum(-1)
    q=flatten(q[both]);t=flatten(t[both])
    same=(q*t).sum(-1)
    cross=(q*t[np.arange(len(t))^1]).sum(-1)
    d=(same-cross).reshape(-1,2).mean(1)
    return dict(cos=mean(raw),centered=mean(corr),permuted=mean(wrong),pair=mean(d>0),delta=mean(d))
def named(name):
    if name=='v2':return {'mode':'ntp','depth':4}
    return json.loads((P/'results'/(name+'.json')).read_text())['args']
def gethead(m,name,mode):
    if mode not in EXTENDED:return None
    a=TrainingBundle(m,mode)
    weights=mx.load(str(P/'models'/(name+'.head.safetensors')))
    assert set(weights)=={k for k,v in tree_flatten(a.parameters()) if not k.startswith('net.')}
    a.load_weights(list(weights.items()),strict=False)
    return a
def collect(m,batches,depth,mode='ntp',bundle=None,alltargets=False,teacher=None):
    outs={}
    for i in range(0,len(batches['start']),96):
        seq,start,l,t,p,label=asmx(batches,slice(i,i+96))
        z=bridge.states(m,seq[:,:-1],start,depth).astype(mx.float32)
        r={'z':z}
        if alltargets:
            mentor=m if teacher is None else teacher
            r.update(state=clean_target(mentor,t,p,depth),split=answer_target(m,seq,start,l,depth),
                     future=future_target(mentor,seq,start,l,depth),last=last_target(m,seq,start,l,depth))
            if mode.startswith('ema_'):
                x=bundle.predictor(z.reshape(len(l),640))
                if mode in ('ema_state','ema_state_wrong','ema_mixed'):x=x.reshape(len(l),2,320)
                r['forecast']=x
            if mode=='classify':
                r['act_l']=bundle.heads[0](z[:,0]);r['focus_l']=bundle.heads[1](z[:,1])
            if mode.startswith('last'):r['lastq']=m.norm(z[:,1])
        mx.eval(r)
        for k,v in r.items():outs.setdefault(k,[]).append(np.asarray(v))
    return {k:np.concatenate(v,0) for k,v in outs.items()}
def probe_model(xtrain,y,x):
    """Fixed ridge penalty scaled by mean energy. Trained on in-domain train examples only."""
    xtrain=flatten(xtrain).astype(np.float64);x=flatten(x).astype(np.float64)
    mu=xtrain.mean(0)
    a=u(xtrain-mu);b=u(x-mu)
    gram=a.T@a
    w=np.linalg.solve(gram+np.eye(gram.shape[0])*(.15*len(a)/gram.shape[0]),a.T@(y-y.mean(0)))
    return (b@w+y.mean(0)).astype(np.float32)
def probe(m,depth,dev,devz,groups,both):
    rng=np.random.default_rng(732)
    train=[]
    for kind,size in [('sim',4608),('acts',2304)]:
        ds=load(kind)
        train.append(get(ds,rng.choice(len(ds['seq']),size,replace=False)))
    tr=join(*train)
    z=collect(m,tr,depth)['z']
    labels=json.loads((P/'corpus/classes.json').read_text())
    n=len(labels[0])
    eyes=[np.eye(len(choices),dtype=np.float32)[tr['label'][:,i]] for i,choices in enumerate(labels)]
    pred=probe_model(z,np.hstack(eyes),devz)
    action=dev['label'][:,0];focus=dev['label'][:,1]
    aok=(pred[:,:n].argmax(-1)==action)
    inrange=focus>=0
    fok=pred[:,n:].argmax(-1)==focus
    k=np.flatnonzero(both)
    other=k^1
    common=(focus[k]>=0)&(focus[other]>=0)
    delta=(pred[k,n+focus[k]]-pred[k,n+focus[other]])[common].reshape(-1,2).mean(1)
    return dict(action=mean(aok),actSim=mean(aok[:600]),actSocial=mean(aok[600:]),focus=mean(fok[inrange]),
                simFocus=mean(fok[inrange&both]),pair=mean(delta>0),n=len(delta))
def devpairs():
    r=readrows(P/'dev/devsim.jsonl')
    both=[]
    pairs=[]
    for a,b in zip(r[::2],r[1::2]):
        valid='none' not in [a['focus'],b['focus']]
        both.extend([valid]*2)
        if valid:pairs.append([{**x,'accept':[x['focus']],'reject':[y['focus']]} for x,y in [(a,b),(b,a)]])
    return pairs,both
def diagnose(m,name,include_probe=True):
    arg=named(name)
    mode=arg['mode'];depth=arg['depth']
    bundle=gethead(m,name,mode)
    dev=join(load('devsim'),load('devacts'))
    ema_path=P/'models'/(name+'.ema.safetensors')
    teacher=mkmodel(file=ema_path,precision=mx.float32) if ema_path.exists() else None
    d=collect(m,dev,depth,mode,bundle,True,teacher)
    pairs,both=devpairs()
    both=np.array(both+[False]*len(load('devacts')['start']))
    z=d['z']
    info={'depth':depth,'mode':mode,'has_ema':teacher is not None,'slots':geometry(z),'clean_alignment':align(z,d['state'],both),
          'split_alignment':align(z,d['split'],both)}
    if mode.startswith('last'):q,t=d['lastq'],d['last']
    elif mode in ('reply','reply_wrong'):q,t=z,d['split']
    elif mode.startswith('ema_state'):q,t=d['forecast'],d['state']
    elif mode=='ema_mixed':
        q,t=d['forecast'].mean(1),d['future']
        info['mixed_state_align']=align(d['forecast'],d['state'],both)
    elif mode.startswith('ema_'):q,t=d['forecast'],d['future']
    else:q,t=z,d['state']
    info.update(forecast=geometry(q),target=geometry(t),alignment=align(q,t,both))
    if mode=='classify':info.update(action_acc=mean(d['act_l'].argmax(-1)==dev['label'][:,0]))
    if mode=='labels':
        init=getmodel('v2')
        w=label_bank(init)
        info['action_acc']=mean((c(z[:,0])@np.asarray(w[0]).T).argmax(-1)==dev['label'][:,0])
    if include_probe:
        info['probe']=probe(m,depth,dev,z,None,both)
    pref=forced(m,pairs,prompts_of,depth)
    info['pairprefs']={k:mean([sum(y[k])>0 for y in pref]) for k in ('baseline','swap','sham')}
    info['pairmargins']={k:mean([np.mean(y[k]) for y in pref]) for k in ('baseline','swap','sham')}
    return info
if __name__=='__main__':
    os.umask(0o077)
    for name in sys.argv[1:]:
        t=time.monotonic()
        d=diagnose(getmodel(name),name)
        print(name,d['slots'],'forecast',d['alignment'],'probe',d['probe'],'causal',d['pairprefs'],round(time.monotonic()-t,2),flush=True)
        update_json(P/'results'/('diag-'+name+'.json'),d)
