"""Offline turns, identical framing to the Mac app. Common uniforms for paired sampling."""
from learn import *
from model import KVCache
import messaging,re
sys.path.append(str(BASE/'v2'))
import privacy
@functools.lru_cache(None)
def blocked():
    return privacy.load()
def split_history(context):
    assert len(context)%2
    return list(zip(context[::2],context[1::2])),context[-1]
def prompts_of(rows):
    return [messaging.prompt_tokens(tok,*split_history(x['context'])) for x in rows]
def getmodel(name):
    m=mkmodel(file=V2 if name=='v2' else P/'models'/(name+'.safetensors'),precision=mx.float32)
    if name!='v2':
        meta=json.loads((P/'results'/(name+'.json')).read_text())['args']
        if meta.get('bridge'):m.bridge_depth=meta['depth']
    return m
def nexttoken(z,temp,u):
    if not temp:return mx.argmax(z,axis=-1)
    top=mx.argpartition(-z,39,axis=-1)[:,:40]
    scores=mx.take_along_axis(z,top,axis=-1)
    order=mx.argsort(-scores,axis=1)
    p=mx.softmax(mx.take_along_axis(scores,order,axis=-1)/temp,axis=-1)
    j=mx.minimum((mx.cumsum(p,axis=-1)<mx.array(u)[:,None]).sum(1),39)
    return mx.take_along_axis(top,order,axis=-1)[mx.arange(top.shape[0]),j]
def batched(m,prompts,temp,uniforms,cap=72,bs=48):
    outs=[None]*len(prompts)
    order=sorted(range(len(prompts)),key=lambda i:len(prompts[i]))
    for k in range(0,len(order),bs):
        ix=order[k:k+bs]
        ps=[prompts[i] for i in ix]
        n=len(ps);index=np.arange(n);lens=np.array(list(map(len,ps)))
        lo,hi=int(lens.min()),int(lens.max())
        assert hi+cap<=256
        tokens=np.full((n,hi+cap),E,dtype=np.int32)
        for i,p in enumerate(ps):tokens[i,:len(p)]=p
        done=np.zeros(n,bool)
        depth=getattr(m,'bridge_depth',0)
        if depth:
            init,cache=bridge.prefill(m,mx.array(tokens[:,:hi]),mx.array(lens-1,dtype=mx.int32),depth)
            lens=np.full(n,hi);lo=hi
        else:
            x=mx.array(tokens[:,:lo]);cache=[KVCache() for _ in m.blocks]
        for pos in range(lo,hi+cap):
            if depth and pos==lo:
                z=logits(m,init)
            else:
                h=m.emb(x).astype(m.dtype)
                for layer,c in zip(m.blocks,cache):h=layer(h,'causal' if x.shape[1]>1 else None,c)
                z=logits(m,h[:,-1,:])
            u=None if not temp else uniforms[ix,np.clip(pos-lens,0,cap-1)]
            nxt=np.asarray(nexttoken(z,temp,u))
            here=(lens<=pos)&(~done)
            tokens[here,pos]=nxt[here]
            # Resolve the v2 stop rule before any more tokens are accepted.
            for i in index[here]:
                buf=tokens[i,lens[i]:pos+1]
                if nxt[i]==E or len(buf)==cap or messaging.finished(tok.decode(buf.tolist())):
                    end=pos if nxt[i]==E else pos+1
                    outs[ix[i]]=messaging.tidy(tok.decode(tokens[i,lens[i]:end].tolist()))
                    done[i]=True
            if done.all():break
            x=mx.array(tokens[:,pos:pos+1])
    assert None not in outs
    return outs
def respond(m,rows,temp,seed=5794,cap=72,bs=48,private_prompts=None):
    prompts=prompts_of(rows) if private_prompts is None else private_prompts
    count=len(prompts)
    u=np.random.default_rng(seed).random((count,3,cap),dtype=np.float32)
    accepted=['']*count
    ids=list(range(count))
    for j in range(3 if temp else 1):
        if not ids:break
        outs=batched(m,[prompts[i] for i in ids],temp,u[ids,j,:],cap,bs)
        retry=[]
        for i,out in zip(ids,outs):
            if private_prompts is None:
                history=split_history(rows[i]['context'])[0]
            else:history=[]
            if privacy.allowed(out,blocked()) and (not temp or messaging.fresh(out,history)):
                accepted[i]=out
            else:retry.append(i)
        ids=retry
    return accepted
def wordset(text):
    return set(re.findall(r'\w+',text.casefold()))
def hit(answer,include,exclude):
    w=wordset(answer)
    return int(bool(w.intersection(include)) and not w.intersection(exclude))
def mean(v):
    return round(float(np.mean(v)),6)
def grouped(data,groups):
    return {str(g):mean([x for x,h in zip(data,groups) if h==g]) for g in sorted(set(groups))}
def pilot(m,name):
    t0=time.monotonic()
    sims=readrows(P/'dev/devsim.jsonl')
    acts=readrows(P/'dev/devacts.jsonl')
    sims_out=respond(m,sims,0.)
    acts_out=respond(m,acts,0.)
    x=[];grp=[];keep=[]
    for i,(r,out) in enumerate(zip(sims,sims_out)):
        other=sims[i^1]
        assert r['pair']==other['pair']
        if 'none' in [r['focus'],other['focus']]:continue
        assert r['focus']!=other['focus']
        grp.append(r['family'])
        x.append(hit(out,[r['focus']],[other['focus']]))
    pair=np.array(x).reshape(-1,2).prod(1)
    a=[w['act'] for w in acts]
    focus=[hit(out,[r['focus']],[]) for out,r in zip(acts_out,acts) if r['focus']!='none']
    form=[int((out.count('\n')==r['answer'].count('|')) if g in ['poem','rhyme'] else '?' in out)
          for out,r,g in zip(acts_out,acts,a) if g in ['poem','rhyme','question']]
    info=dict(hit=mean(x),paired=mean(pair),groups=grouped(pair,grp[::2]),focus=mean(focus),form=mean(form),
            mean_words=mean([len(o.split()) for o in acts_out]),uniq=round(len(set(acts_out))/len(acts),4))
    info['elapsed']=round(time.monotonic()-t0,2)
    print(name,json.dumps(info),flush=True)
    update_json(P/'results'/('pilot-'+name+'.json'),dict(result=info,sim=sims_out,act=acts_out))
if __name__=='__main__':
    os.umask(0o077)
    for name in sys.argv[1:]:pilot(getmodel(name),name)
