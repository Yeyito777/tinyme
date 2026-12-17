"""Compare the same two-option word assignment diagnostic across domains."""
from reading import *
from benchmark import check_freeze
from pathlib import Path
@functools.lru_cache(None)
def train_sample():
    corpus=readrows(P/'corpus/sim.jsonl')
    def admissible(r):
        n=len(ids(r['context']));v=len(tok.encode(' '+r['answer']+'\n'))
        return n<=LIM and v<=K and n+v<=T+1
    rng=np.random.default_rng(6203);sample=[]
    for i in rng.permutation(len(corpus)):
        r=corpus[i]
        if r['focus']!='none' and admissible(r) and admissible(corpus[i^1]):
            sample.append(dict(context=r['context'],accept=[r['focus']]))
        if len(sample)==1024:break
    assert len(sample)==1024
    return sample
def train_centers(m,name,info,head,ema):
    sample=train_sample()
    q,t,_=predict_word(m,name,sample,info,head,ema)
    return q.mean(0),t.mean(0)
def match(q,t):
    # The two correct candidate vectors are adjacent and also serve as one
    # another's alternative. A null direction gives half-credit for a tie.
    n=len(q)//2
    q=q.astype(np.float64);t=t.astype(np.float64)
    margin=((t-t[np.arange(len(t))^1])*q).sum(-1).reshape(n,2)
    d=margin.sum(1)
    assert np.allclose(d,((q[::2]-q[1::2])*(t[::2]-t[1::2])).sum(-1),rtol=1e-7,atol=1e-9)
    return {'joint':float(((d>0).astype(float)+.5*(d==0)).mean()),'tied':int((d==0).sum()),'pairs':n,
            'both':float((margin>0).all(1).mean()),'single':float((margin>0).mean()),'margin':float(margin.mean()),
            'outcome':np.sign(d).astype(int).tolist()}
def score(name):
    info=named(name)
    assert info['mode'] in ('ema_nce','ema_nce_wrong') and info['depth'] in [3,4]
    meta=json.loads((P/'results'/(name+'.json')).read_text())
    assert checksum(P/'models'/(name+'.safetensors'))==meta['sha']
    path=P/'models'/(name+'.ema.safetensors')
    assert path.exists() and checksum(path)==meta['ema_sha']
    ema=mkmodel(file=path,precision=mx.float32)
    m=getmodel(name);head=gethead(m,name,info['mode'])
    q0,t0=train_centers(m,name,info,head,ema)
    suites={'simulator':devpairs()[0]}
    for label in ('pending','switch'):suites[label]=make_pairs(readrows(P/'sealed'/(label+'.jsonl')))
    extra=make_pairs(readrows(P/'tests'/'ladder.jsonl'))
    for kind in ('now','wait','aside','bind'):suites[kind]=[p for p in extra if p[0]['group']==kind]
    assert list(map(len,suites.values()))==[277,216,160]+[48]*4
    out={}
    for key,pp in suites.items():
        rr=[r for p in pp for r in p]
        assert all(a['accept']==b['reject'] and b['accept']==a['reject'] for a,b in pp)
        q,t,_=predict_word(m,name,rr,info,head,ema)
        out[key]={'center':match(u(q-q0),u(t-t0)),'raw':match(u(q),u(t)),'dot':match(q,t)}
        # The same isolated answer word must give the same target for different
        # contexts after encoding it. This check would fail on prefix leakage.
        words=defaultdict(list)
        for v,a in zip(t,rr):words[a['accept'][0]].append(v)
        assert max(float(np.max(np.abs(np.asarray(v)-v[0]))) for v in words.values())<.00005
    update_json(P/'results'/('forecast-'+name+'.json'),out)
    print(name,[round(x['center']['joint'],3) for x in out.values()],flush=True)
if __name__=='__main__':
    from collections import defaultdict
    os.umask(0o077);check_freeze()
    for name in sys.argv[1:]:score(name)
