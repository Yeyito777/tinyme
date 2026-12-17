"""Tightly paired v3 training in MLX. All variants have the v2 inference graph.

There is no special oracle token. Positions -2 and -1 of the reply prefix
(B and :) read the dialogue, and cannot read the reply or the target view.
Only auxiliary gradients differ. No private text is printed.
"""
from data import *
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten, tree_map
from model import GPT, n_params
import bridge
import time, argparse, functools, subprocess, datetime, random
N=40
V2=BASE/'v2/me.safetensors'
def mkmodel(file=V2,precision=mx.bfloat16):
    m=GPT(8192,320,6,5,dtype=precision,qk_norm=True)
    m.load_weights(str(file))
    assert n_params(m)==9999168
    mx.eval(m.parameters())
    return m
def unit(v):
    return v*mx.rsqrt(mx.sum(mx.square(v),axis=-1,keepdims=True)+1e-7)
def centered(v):
    return unit(v-v.mean(axis=0,keepdims=True))
def gather(h,idx):
    return h[mx.arange(h.shape[0])[:,None],idx]
def actslots(s):
    return mx.stack([s-1,s],axis=1)
def hidden(m,x,depth):
    h=m.emb(x).astype(m.dtype)
    for layer in m.blocks[:depth]:
        h=layer(h,'causal')
    return h
def readcols(m,seq,start,depth=4,perturb=None):
    h=hidden(m,seq,depth)
    slots=actslots(start)
    z=gather(h,slots)
    if perturb is not None:
        h=h.at[mx.arange(len(start))[:,None],slots].add((perturb-z).astype(h.dtype))
    for layer in m.blocks[depth:]:
        h=layer(h,'causal')
    return h,z.astype(mx.float32)
def logits(m,head):
    return (m.norm(head)@m.emb.weight.astype(m.dtype).T).astype(mx.float32)
def reply_loss(m,seq,start,length,depth=4,perturb=None):
    pos=mx.minimum(start[:,None]+mx.arange(K),seq.shape[1]-2)
    if getattr(m,'bridge_depth',0):
        assert m.bridge_depth==depth and 0<depth<6
        head,z=bridge.transfer(m,seq,start,depth,K,perturb)
    else:
        h,z=readcols(m,seq[:,:-1],start,depth,perturb)
        head=gather(h,pos)
    log=logits(m,head)
    truth=gather(seq,pos+1)
    valid=mx.arange(K)<length[:,None]
    losses=nn.losses.cross_entropy(log,truth)
    return (losses*valid).sum(-1),length,z
def clean_target(m,x,parts,depth=4):
    # Separate pass, tied weights. Gradients never enter through this branch.
    h=mx.stop_gradient(hidden(m,x,depth)).astype(mx.float32)
    mask=(parts[:,None,:]==mx.array([1,2])[None,:,None]).astype(mx.float32)
    return (mask@h)/mx.maximum(1.,mask.sum(-1,keepdims=True))
def answer_target(m,seq,start,length,depth):
    pos=mx.minimum(start[:,None]+1+mx.arange(K),seq.shape[1]-1)
    x=gather(seq,pos)
    x=mx.concatenate([mx.full((x.shape[0],1),E,dtype=mx.int32),x],axis=-1)
    part=mx.arange(K+1)[None,:]
    # Use first half and second half of reply including its terminating newline.
    parts=mx.where((part>0)&(part<=length[:,None]),1+(part>length[:,None]//2).astype(mx.int32),0)
    return clean_target(m,x,parts,depth)
def label_bank(m):
    # Fixed tied-input prototypes give one logit per possible class. No learning
    # of a private auxiliary classifier, embeddings are frozen at initialization.
    ans=[]
    w=m.emb.weight.astype(mx.float32)
    for words in json.loads((P/'corpus/classes.json').read_text()):
        enc=[tok.encode(' '+word) for word in words]
        n=max(map(len,enc))
        t=mx.array([row+[E]*(n-len(row)) for row in enc])
        mask=(t!=E).astype(mx.float32)[:,:,None]
        vec=(w[t]*mask).sum(1)/mask.sum(1)
        ans.append(mx.stop_gradient(centered(vec)))
    mx.eval(*ans)
    return ans
def categorical(q,label,bank):
    q=centered(q)
    return sum(nn.losses.cross_entropy((q[:,j]@w.T)*20.,label[:,j],reduction='mean') for j,w in enumerate(bank))*.5
def cosloss(q,t,center=True):
    norm=centered if center else unit
    return 1.-mx.sum(norm(q)*norm(t),axis=-1).mean()
def separate(q,t,label):
    p=(centered(q).transpose(1,0,2)@centered(t).transpose(1,2,0)) / .08
    matches=(label.T[:,:,None]==label.T[:,None,:]).astype(mx.float32)
    # A target focus is contextualized by its action, so match both.
    matches=mx.stack([matches[0],matches[0]*matches[1]])
    positives=matches/matches.sum(-1,keepdims=True)
    return (mx.logsumexp(p,axis=-1)-(p*positives).sum(-1)).mean()
def last_target(m,seq,start,length,depth):
    # An isolated future view ending on its last content token.
    pos=mx.minimum(start[:,None]+1+mx.arange(K-1),seq.shape[1]-1)
    xv=gather(seq,pos)
    xv=mx.concatenate([mx.full((xv.shape[0],1),E,dtype=mx.int32),xv],axis=1)
    h=hidden(m,xv,depth)
    return m.norm(h[mx.arange(len(start)),length-1]).astype(mx.float32)
def objective(m,seq,start,length,targets,parts,label,*,mode,bank,depth,scale):
    s,n,z=reply_loss(m,seq,start,length,depth)
    ce=s.sum()/n.sum()
    q=z[:N]
    if mode=='ntp':return ce,(ce,mx.array(0.))
    if mode in ('last','last_center','last_wrong'):
        a=m.norm(z[:,1].astype(m.dtype)).astype(mx.float32)
        b=last_target(m,seq,start,length,depth)
        if mode=='last_wrong':b=mx.roll(b,13,axis=0)
        aux=cosloss(a,b,mode=='last_center')
    elif mode=='labels':
        aux=categorical(q,label[:N],bank)
    else:
        if mode in ('reply','reply_wrong'):
            t=answer_target(m,seq[:N],start[:N],length[:N],depth)
            if mode=='reply_wrong':t=mx.roll(t,13,axis=0)
        else:
            t=clean_target(m,targets[:N],parts[:N],depth)
        if mode=='contrast':
            aux=separate(q,t,label[:N])
        else:
            if mode=='shuffle':t=mx.roll(t,13,axis=0)
            aux=cosloss(q,t,mode!='raw')
    return ce+scale*aux,(ce,aux)
class TrainingBundle(nn.Module):
    """Training-only heads. Only the underlying net is used at inference."""
    def __init__(self,m,mode):
        super().__init__()
        self.net=m
        if mode=='classify':
            nlabels=list(map(len,json.loads((P/'corpus/classes.json').read_text())))
            self.heads=[nn.Sequential(nn.LayerNorm(320),nn.Linear(320,k)) for k in nlabels]
        else:
            k=640 if mode in ('ema_state','ema_state_wrong','ema_mixed') else 320
            self.predictor=nn.Sequential(nn.LayerNorm(640),nn.Linear(640,384),nn.GELU(),nn.Linear(384,k))
def future_target(teacher,seq,start,length,depth):
    # One unambiguous pool for even one-token replies. Exclude newline and padding.
    pos=mx.minimum(start[:,None]+1+mx.arange(K-1),seq.shape[1]-1)
    x=gather(seq,pos)
    x=mx.concatenate([mx.full((x.shape[0],1),E,dtype=mx.int32),x],axis=-1)
    h=mx.stop_gradient(hidden(teacher,x,depth)[:,1:]).astype(mx.float32)
    mask=(mx.arange(K-1)[None,:]<(length-1)[:,None]).astype(mx.float32)
    return (unit(h)*mask[:,:,None]).sum(1)/mx.maximum(1.,mask.sum(1)[:,None])
def extended_objective(bundle,seq,start,length,targets,parts,label,*,mode,teacher,depth,scale):
    m=bundle.net
    s,n,z=reply_loss(m,seq,start,length,depth)
    ce=s.sum()/n.sum()
    if mode=='classify':
        aux=sum(nn.losses.cross_entropy(head(z[:N,j]),label[:N,j],reduction='mean')
                for j,head in enumerate(bundle.heads))*.5
    else:
        pred=bundle.predictor(z.reshape(z.shape[0],640))
        if mode in ('ema_state','ema_state_wrong'):
            target=clean_target(teacher,targets[:N],parts[:N],depth)
            if mode.endswith('_wrong'):target=mx.roll(target,13,axis=0)
            aux=cosloss(pred[:N].reshape(N,2,320),target)
        elif mode=='ema_mixed':
            target=clean_target(teacher,targets[:N],parts[:N],depth)
            q=pred.reshape(-1,2,320)
            clean=cosloss(q[:N],target)
            future=cosloss(q.mean(1),future_target(teacher,seq,start,length,depth))
            aux=(clean+future)*.5
        else:
            target=future_target(teacher,seq,start,length,depth)
            if mode.endswith('_wrong'):target=mx.roll(target,13,axis=0)
            aux=cosloss(pred,target)
            if mode.startswith('ema_pair'):
                # The first 32 examples are simulator pairs. Match the *change*
                # in the future representation as the conversation changes.
                dq=pred[:32:2]-pred[1:32:2]
                dt=target[:32:2]-target[1:32:2]
                aux=.5*(aux+cosloss(dq,dt,False))
            elif mode.startswith('ema_nce'):
                p=(centered(pred)@centered(target).T)/.10
                # Identical token sequences should be co-positives.
                pos=mx.minimum(start[:,None]+1+mx.arange(K),seq.shape[1]-1)
                ids=mx.where(mx.arange(K)<length[:,None],gather(seq,pos),E)
                if mode.endswith('_wrong'):ids=mx.roll(ids,13,axis=0)
                same=mx.all(ids[:,None,:]==ids[None,:,:],axis=-1).astype(mx.float32)
                pos=same/same.sum(-1,keepdims=True)
                aux=(mx.logsumexp(p,axis=-1)-(p*pos).sum(-1)).mean()
    return ce+scale*aux,(ce,aux)
EXTENDED=('classify','ema_state','ema_reply','ema_mixed','ema_wrong','ema_pair','ema_nce','ema_nce_wrong','ema_pair_wrong','ema_state_wrong')
def asmx(data,ix=None):
    return tuple(mx.array(x if ix is None else x[ix]) for x in (data[k] for k in ('seq','start','length','target','parts','label')))
def valid(m,ds,depth=4):
    result={}
    for key,rows in ds.items():
        losses=[];n=[];c=[]
        for pos in range(0,len(rows['seq']),64):
            seq,start,l,t,p,_=asmx(rows,slice(pos,pos+64))
            s,nnn,z=reply_loss(m,seq,start,l,depth)
            if key!='replay':
                a=clean_target(m,t,p,depth)
                c.append(1.-cosloss(z,a))
            losses.append(s.sum())
            n.append(nnn.sum())
        result[key]=round((sum(losses)/sum(n)).item(),5)
        if c:result[key+'_align']=round((sum(c)/len(c)).item(),4)
    return result
def checksum(a):return hashlib.sha256(Path(a).read_bytes()).hexdigest()
def update_json(dest,entry):
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(entry,indent=2));tmp.replace(dest)
def run(args):
    mx.random.seed(args.seed)
    t0=time.monotonic()
    d,batches=batch_ids(args.seed,args.steps)
    assert np.all(d['label'][:len(d['label'])-12000]>=0)
    steps=args.steps;scale=args.scale
    print('start',args.name,args.mode,steps,'seed',args.seed,'weight',scale,'depth',args.depth,flush=True)
    dest=P/'models'/(args.name+'.safetensors')
    meta=P/'results'/(args.name+'.json')
    if (dest.exists() or meta.exists()) and not args.replace:raise FileExistsError(args.name)
    m=mkmodel()
    if args.bridge:m.bridge_depth=args.depth
    bank=label_bank(m)
    peak=args.lr;warm=max(1,min(60,steps//10))
    sched=optim.join_schedules([optim.linear_schedule(peak*.05,peak,warm),optim.cosine_decay(peak,steps-warm,end=peak*.08)],[warm])
    opt=optim.AdamW(learning_rate=sched,betas=[.9,.95],weight_decay=.01)
    extended=args.mode in EXTENDED
    online=TrainingBundle(m,args.mode) if extended else m
    teacher=mkmodel() if args.mode.startswith('ema_') else None
    kw=dict(mode=args.mode,scale=scale,depth=args.depth)
    fn=(functools.partial(extended_objective,teacher=teacher,**kw) if extended else
        functools.partial(objective,bank=bank,**kw))
    gradfn=nn.value_and_grad(online,fn)
    state=[online.state,opt.state]
    if teacher is not None:state.append(teacher.state)
    @functools.partial(mx.compile,inputs=state,outputs=state)
    def step(*batch):
        (value,(ce,aux)),grad=gradfn(online,*batch)
        grad,gnorm=optim.clip_grad_norm(grad,1.)
        opt.update(online,grad)
        if teacher is not None:
            b=args.momentum
            teacher.update(tree_map(lambda t,x:b*t+(1-b)*x,teacher.parameters(),m.parameters()))
        return mx.stack([value,ce,aux,gnorm])
    datasets={'devsim':load('devsim'),'devacts':load('devacts')}
    record={'args':vars(args),'batch_hash':hashlib.sha256(batches.tobytes()).hexdigest(),'steps':steps,
            'targets':int(d['length'][batches].sum()),'examples':int(batches.size),'param_count':n_params(m),'trainable':n_params(online),
            'initial':checksum(V2),'start':datetime.datetime.now(datetime.timezone.utc).isoformat(),'window':T,'curves':[]}
    stats=[];t1=time.monotonic();measure=t1
    logs={1,10,steps,*range(100,steps+1,100)}
    if args.smoke:logs.add(2)
    for i,ix in enumerate(batches,1):
        vals=step(*asmx(d,ix))
        mx.eval(state,vals)
        arr=np.asarray(vals)
        if not np.isfinite(arr).all():raise ValueError((i,arr))
        stats.append(arr)
        if i in logs:
            now=time.monotonic()
            summary=[round(float(v),5) for v in np.mean(stats,axis=0)]
            print(args.name,'step',i,'L / ce / aux / norm',summary,'s',round(now-t1,2),flush=True)
            record['curves'].append([i,now-t1,*summary]);stats=[]
            if i==10:measure=now
    t2=time.monotonic()
    record.update(train_s=round(t2-t1,4),step_ms=round((t2-measure)*1000/max(1,steps-10),4),
                  peak_memory_mb=round(mx.get_peak_memory()/1e6,2))
    if not args.smoke:record['valid']=valid(m,datasets,args.depth)
    if teacher is not None:
        record['teacher_emb_delta']=mx.sqrt(((teacher.emb.weight-m.emb.weight)**2).mean()).item()
        assert record['teacher_emb_delta']>0
    if not args.no_save:
        if teacher is not None and args.save_teacher:
            aux=P/'models'/(args.name+'.ema.safetensors')
            teacher.save_weights(str(aux))
            record['ema_sha']=checksum(aux)
        if extended:
            aux_weights={k:v for k,v in tree_flatten(online.parameters()) if not k.startswith('net.')}
            mx.save_safetensors(str(P/'models'/(args.name+'.head.safetensors')),aux_weights)
        tmp=dest.with_suffix('.tmp.safetensors')
        m.save_weights(str(tmp))
        tmp.replace(dest)
        record['sha']=checksum(dest)
    record['total_s']=round(time.monotonic()-t0,3)
    update_json(meta,record)
    print('DONE',args.name,record.get('valid'),record['step_ms'],'ms',flush=True)
if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('name');p.add_argument('mode',choices=['ntp','labels','raw','state','contrast','reply','reply_wrong','shuffle','last','last_center','last_wrong',*EXTENDED])
    p.add_argument('--scale',type=float,default=.5);p.add_argument('--depth',type=int,default=4)
    p.add_argument('--seed',type=int,default=101);p.add_argument('--steps',type=int,default=960)
    p.add_argument('--lr',type=float,default=1.65e-4)
    p.add_argument('--save-teacher',action='store_true')
    p.add_argument('--bridge',action='store_true')
    p.add_argument('--momentum',type=float,default=.992)
    p.add_argument('--smoke',action='store_true');p.add_argument('--replace',action='store_true')
    p.add_argument('--no-save',action='store_true')
    run(p.parse_args())
