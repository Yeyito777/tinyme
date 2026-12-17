"""Mac only. Aggregate eight-way matching of real held-out replies, with no new data collection."""
from rerank import predict,targets,center_dev,u,query_losses,gethead,getmodel,named,check_freeze,update_json,P,checksum,V2
import privateval
import numpy as np
import os,sys,json
K=8
def construct():
    entries=[item[0] for item in privateval.trialset(privateval.examples())]
    assert len(entries)==496
    rng=np.random.default_rng(16899)
    rng.shuffle(entries);entries.sort(key=lambda v:len(v[1]))
    ps,ans=map(list,zip(*entries))
    assert all(x[-1]==10 and len(x)>1 for x in ans)
    assert max(map(len,ps))+max(map(len,ans))<=256
    sized=np.asarray(list(map(len,ans))).reshape(-1,K)
    return ps,ans,np.all(sized<=32,axis=1)
def summarize(scores):
    assert scores.ndim==3 and scores.shape[1:]==(K,K)
    x=np.diagonal(scores,axis1=1,axis2=2)
    gt=(scores>x[:,:,None]).sum(axis=2);eq=(scores==x[:,:,None]).sum(axis=2)
    assert (eq>=1).all() and np.isfinite(scores).all()
    return {'first':float(((gt==0)/eq).mean()),'pairwise':float((1-(gt+.5*(eq-1))/(K-1)).mean()),'ties':float((eq>1).mean())}
def lmscores(m,ps,ans):
    calls=[(p,a) for i,p in enumerate(ps) for a in ans[i//K*K:i//K*K+K]]
    w=np.array([len(a) for _,a in calls])
    log=-query_losses(m,calls,bs=24)/w
    return log.reshape(-1,K,K)
def embedding(m,h,ps,ans):
    muq,mut=center_dev(m,h)
    x=u(predict(m,h,ps)-muq).reshape(-1,K,320)
    y=u(targets(m,[a[:-1] for a in ans])-mut).reshape(-1,K,320)
    return x@y.transpose(0,2,1)
def score(name,ps,ans,short):
    meta=json.loads((P/'results'/('test-'+name+'.json')).read_text())
    assert checksum(V2 if name=='v2' else P/'models'/(name+'.safetensors'))==meta['sha']
    m=getmodel(name);args=named(name)
    scores={'likelihood':lmscores(m,ps,ans)}
    if args['mode'].startswith('ema_nce'):
        scores['predictor']=embedding(m,gethead(m,name,args['mode']),ps,ans)
    out={'n':len(ps),'pools':len(short),'complete_pools':int(short.sum()),'truncated':sum(len(a)>32 for a in ans),
         'duplicated_pools':sum(len(set(map(tuple,ans[i:i+K])))<K for i in range(0,len(ans),K))}
    for key,s in scores.items():
        for method,ss in [('raw',s),('adjusted',s-s.mean(1,keepdims=True))]:
            out[key+'_'+method]={'all':summarize(ss),'complete':summarize(ss[short])}
    update_json(P/'results'/('personal-'+name+'.json'),out)
    print(name,'evaluated',out['pools'],'pools',flush=True)
def test():
    x=np.tile(np.eye(K)[None,:,:],(3,1,1))
    assert summarize(x)['first']==1 and summarize(-x)['first']==0
    assert summarize(x*0)['first']==1/K and summarize(x*0)['pairwise']==.5
    # Enumerate every possible cyclic matching. A score matrix independent of
    # the correct order must get the chance rate on average.
    y=np.random.default_rng(1).normal(size=(3,K,K))
    for key,rate in [('first',1/K),('pairwise',.5)]:
        assert abs(np.mean([summarize(np.roll(y,i,axis=2))[key] for i in range(K)])-rate)<1e-9
if __name__=='__main__':
    os.umask(0o077);check_freeze();test()
    if sys.argv[1:]!=['--test']:
        data=construct()
        for name in sys.argv[1:]:score(name,*data)
