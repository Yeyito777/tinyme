"""Exploratory transfer of known speech acts. A fixed ridge readout on simulated training prompts."""
from diagnose import *
from benchmark import check_freeze
from prefs import make_batch
KNOWN=['poem','joke','story','question','advice','guess']
def encoded(m,prompts,depth=4):
    order=sorted(range(len(prompts)),key=lambda i:len(prompts[i]))
    z=np.empty((len(prompts),2,320),dtype=np.float32)
    for j in range(0,len(order),96):
        idx=order[j:j+96]
        seq,s,_,_=make_batch([(prompts[i],[E]) for i in idx])
        z[idx]=np.asarray(bridge.states(m,seq[:,:-1],s,depth))
    return z
def training_probes():
    rng=np.random.default_rng(732)
    items=[];labels=[]
    for kind,size in [('sim',4608),('acts',2304)]:
        ds=load(kind)
        idx=rng.choice(len(ds['seq']),size,replace=False)
        items.extend(ds['seq'][i,:ds['start'][i]+1].tolist() for i in idx)
        labels.extend(int(ds['label'][i,0]) for i in idx)
    return items,labels
def score(m,name):
    lab=json.load((P/'corpus/classes.json').open())[0]
    cy=np.array([lab.index(c) for c in KNOWN])
    probes,label=training_probes()
    train=encoded(m,probes)
    filled=readrows(P/'tests/intent.jsonl')
    labels=readrows(P/'tests/intent_labels.jsonl')
    social=readrows(P/'sealed/actions.jsonl')
    mapped=[{**r,'act':t['act']} for i,(t,r) in enumerate(zip(labels,social,strict=True))
            if t['index']==i and r['pair']==t['pair'] and t['act'] in KNOWN]
    assert len(mapped)==28
    prompts=prompts_of(filled+mapped)
    assert len(set(tuple(q) for q in prompts))==len(prompts)
    assert max(map(len,prompts))<183
    a=encoded(m,prompts)
    truth=np.array([lab.index(r['act']) for r in filled+mapped])
    pred=probe_model(train,np.eye(len(lab))[label],a)
    readout=cy[pred[:,cy].argmax(-1)]
    all23=pred.argmax(-1)==truth
    n=len(filled);acc=readout==truth
    u,v=truth[:n:2],truth[1:n:2]
    assert all(u!=v) and all(a['topic']==b['topic'] and a['context'][1:]==b['context'][1:] for a,b in zip(filled[::2],filled[1::2]))
    r=np.arange(n//2)
    delta=pred[2*r,u]+pred[2*r+1,v]-pred[2*r,v]-pred[2*r+1,u]
    greedy=respond(m,filled,0.,seed=120)
    sample=respond(m,filled,.67,seed=8369+1811)
    actions=[r['act'] for r in filled];freq=[r['group'] for r in filled]
    def format_scores(ans):
        metrics={}
        for field,check in [('poem',lambda x:x.count('\n')==2),('question',lambda x:'?' in x)]:
            yes=np.array([act==field for act in actions])
            got=np.array([check(x) for x in ans])
            metrics[field]=dict(hit=mean(got[yes]),false_positive=mean(got[~yes]),strict=mean(got[yes]&~got[np.where(yes)[0]^1]))
        metrics['same']=mean([x==y for x,y in zip(ans[::2],ans[1::2])])
        return metrics
    out=dict(n=n,actions=grouped(acc[:n],actions),class23=mean(all23[:n]),class6=mean(acc[:n]),
             joint=mean(delta>0),pair6=mean(acc[:n].reshape(-1,2).prod(-1)),frequency=grouped(acc[:n],freq),
             old28=mean(acc[n:]),old28full=mean(all23[n:]),greedy=format_scores(greedy),sample=format_scores(sample))
    print(name,'act, matched, social28',out['class6'],out['joint'],out['old28'],flush=True)
    update_json(P/'results'/('intent-'+name+'.json'),dict(summary=out,probe=[lab[k] for k in readout.tolist()],greedy=greedy,sample=sample))
if __name__=='__main__':
    os.umask(0o077);check_freeze()
    for name in sys.argv[1:]:score(getmodel(name),name)
