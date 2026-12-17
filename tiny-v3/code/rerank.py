"""Exploratory frozen eight-way reply selection. Gold labels are used only by score().
See notes/ADDITIONAL.md. No candidate words are ever in predict() or choose().
"""
from diagnose import *
from benchmark import check_freeze, make_pairs
from prefs import query_losses, make_batch
from mlx.utils import tree_flatten
def predict(m,head,ps,depth=4):
    out=[]
    for i in range(0,len(ps),64):
        seq,start,_,_=make_batch([(p,[E]) for p in ps[i:i+64]])
        z=bridge.states(m,seq[:,:-1],start,depth).astype(mx.float32)
        pred=head.predictor(z.reshape(len(z),640))
        out.append(np.asarray(pred))
    return np.concatenate(out)
def targets(m,ans,depth=4):
    # Exactly the same anchor, causal depth and 31-token pool as training.
    out=[]
    for i in range(0,len(ans),128):
        rows=ans[i:i+128]
        arr=np.full((len(rows),K+1),E,dtype=np.int32);l=[]
        for j,row in enumerate(rows):
            n=min(len(row),K-1)
            arr[j,1:n+1]=row[:n]
            arr[j,n+1]=10
            l.append(n+1)
        emb=future_target(m,mx.array(arr),mx.zeros(len(rows),dtype=mx.int32),mx.array(l),depth)
        out.append(np.asarray(emb))
    return np.concatenate(out)
def center_dev(m,head):
    dev=join(load('devsim'),load('devacts'))
    contexts=[];answers=[]
    for x,a,n in zip(dev['seq'],dev['start'],dev['length']):
        contexts.append(x[:a+1].tolist());answers.append(x[a+1:a+n].tolist())
    p=predict(m,head,contexts)
    t=targets(m,answers)
    return p.mean(0),t.mean(0)
def choose(m,head,ps,replies,centers=None):
    # Returns only indices. Does not take the evaluation records or answer keys.
    r,k=replies.shape
    good=replies!=''
    queries=[];positions=[];texts=[]
    for i,items in enumerate(replies):
        for j,item in enumerate(items):
            if not good[i,j]:continue
            text=tok.encode(' '+item.replace('\n',' | '))
            positions.append((i,j))
            texts.append(text)
            queries.append((ps[i],text+[10]))
    if not positions:raise ValueError('all proposals blank')
    pos=np.array(positions,dtype=int)
    pidx=(pos[:,0],pos[:,1])
    def choose_highest(scores):
        matrix=np.full((r,k),-np.inf);matrix[pidx]=scores
        return matrix.argmax(1)
    per_token=-query_losses(m,queries,bs=32)/np.array([len(t)+1 for t in texts])
    picks={'first':np.zeros(r,dtype=int),'likelihood':choose_highest(per_token)}
    if head is not None:
        muq,mut=centers
        q=u(predict(m,head,ps)-muq)
        t=u(targets(m,texts)-mut)
        picks['forecast']=choose_highest((q[pos[:,0]]*t).sum(1))
    return picks,dict(nonempty=len(texts),total=int(replies.size),clipped=sum(len(a)>31 for a in texts))
def score(rs,replies,picks):
    correct=np.array([[hit(a,r['accept'],r['reject']) for a in opts] for r,opts in zip(rs,replies)])
    def agg(mask):
        pair=mask.reshape(-1,2).prod(1)
        return dict(accuracy=mean(mask),paired=mean(pair),bits=pair.tolist())
    out={name:agg(correct[np.arange(len(indices)),indices]) for name,indices in picks.items()}
    out['any']=agg(correct.max(1))
    assert all(out[k]['paired']<=out['any']['paired'] for k in picks)
    return out
def trial(name,seed):
    args=named(name)
    assert args['mode'] in ('ntp','ema_nce')
    m=getmodel(name)
    head=gethead(m,name,args['mode'])
    centers=center_dev(m,head) if head is not None else None
    result=dict(name=name,seed=seed,weights=n_params(head if head is not None else m))
    t0=time.monotonic()
    for j,group in enumerate(['pending','switch']):
        raw=readrows(P/'sealed'/(group+'.jsonl'))
        rows=[r for pair in make_pairs(raw) for r in pair]
        stimuli=[dict(context=x['context']) for x in rows]
        ps=prompts_of(stimuli)
        texts=respond(m,stimuli*8,.85,seed+31*j)
        matrix=np.array(texts).reshape(8,len(rows)).T
        picks,detail=choose(m,head,ps,matrix,centers)
        scores=score(rows,matrix,picks)
        result[group]=dict(summary=detail,scores=scores)
        print(name,group,{key:(val['paired'],val['accuracy']) for key,val in scores.items()},flush=True)
    result['elapsed']=round(time.monotonic()-t0,2)
    update_json(P/'results'/('rerank-'+name+'.json'),result)
if __name__=='__main__':
    os.umask(0o077)
    check_freeze()
    plan=json.loads((P/'notes/plan.json').read_text())
    for idx in map(int,sys.argv[1:]):
        assert 1<=idx<=3
        for arm in ('ordinary','primary'):
            n=plan['names'][arm][idx-1]
            trial(n,plan['samplers'][idx-1]+3000)
