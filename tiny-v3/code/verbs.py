"""Swap two verbs. Same offer, same nouns, same order of the ordinal words."""
from twoacts import *
def prompts():
    rows=check_rows()[::2]
    out=[]
    for r in rows:
        for order in [0,1]:
            ordinal=['first','second'][::1-2*order]
            for keep in [0,1]:
                verb=['do','skip'][::1-2*keep]
                sentence=f"please {verb[0]} the {ordinal[0]} one and {verb[1]} the {ordinal[1]} one."
                c=list(r['context']);c[2]=sentence
                out.append(dict(act=r[ordinal[keep]],context=c,offer=r['pair'],order=order))
    assert len(out)==480 and len(set(tuple(x['context']) for x in out))==480
    ps=prompts_of(out)
    assert max(map(len,ps))<183 and all(p==ids(r['context']) for p,r in zip(ps,out))
    for a,b in zip(ps[::2],ps[1::2],strict=True):
        assert Counter(a)==Counter(b)
        assert sum(x!=y for x,y in zip(a,b,strict=True))==2
    assert all(a['act']==d['act'] and b['act']==c['act'] and a['act']!=b['act'] for a,b,c,d in zip(*[out[i::4] for i in range(4)]))
    return out
def test(name,rs):
    m=getmodel(name)
    if name!='v2':
        assert checksum(P/'models'/(name+'.safetensors'))==json.loads((P/'results'/(name+'.json')).read_text())['sha']
    train,labels=training_probes()
    z=encoded(m,train)
    classes=json.loads((P/'corpus/classes.json').read_text())[0]
    cy=np.asarray([classes.index(s) for s in KNOWN])
    vectors=encoded(m,prompts_of(rs))
    score=probe_model(z,np.eye(len(classes))[labels],vectors)[:,cy]
    act=np.asarray([KNOWN.index(r['act']) for r in rs]);idx=np.arange(len(rs))
    d=score[idx,act]-score[idx,act[idx^1]]
    greedy=respond(m,[dict(context=r['context']) for r in rs],0.)
    out=dict(delta=d.tolist(),replies=greedy)
    update_json(P/'results'/f'verbs-{name}.json',out)
    print(name,'done',len(rs),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    check_freeze()
    rs=prompts()
    print('PASS',len(rs),'contexts, 2 verb changes per pair',flush=True)
    for name in sys.argv[1:]:test(name,rs)
