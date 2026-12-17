"""Read the chosen action in two otherwise identical prompts, with both actions named."""
from intent_probe import *
import re
from collections import Counter
def check_rows():
    rs=readrows(P/'tests/twoacts/cases.jsonl')
    assert len(rs)==240 and len(set(tuple(x['context']) for x in rs))==len(rs)
    ps=prompts_of(rs)
    assert all(ids(x['context'])==p and len(p)<=183 for p,x in zip(ps,rs))
    for a,b in zip(rs[::2],rs[1::2]):
        assert a['pair']==b['pair'] and a['group']==b['group'] and a['group'] in ('positive','cancel')
        assert a['context'][-1]==b['context'][-1] and a['context'][1::2]==b['context'][1::2]
        assert sum(v!=w for v,w in zip(a['context'],b['context'],strict=True))==1
        assert a['act']!=b['act'] and a['first']==b['first'] and a['second']==b['second']
        assert {a['act'],b['act']}=={a['first'],a['second']}
        for r in [a,b]:
            terms=re.findall(r'\w+',' '.join(r['context'][::2]).lower())
            actions=['poem' if x=='haiku' else x for x in terms if x in set(KNOWN)-{'poem'}|{'haiku'}]
            assert actions==[r['first'],r['second']],r['pair']
    assert set(Counter(q['act'] for q in rs).values())=={40}
    assert len(set(q['pair'] for q in rs))==120
    assert Counter(r['group'] for r in rs)=={'positive':120,'cancel':120}
    print('verified',len(rs),'contexts, max',max(map(len,ps)),'tokens',flush=True)
    return rs
def evaluate(name,rs):
    m=getmodel(name)
    if name!='v2':
        assert checksum(P/'models'/(name+'.safetensors'))==json.loads((P/'results'/(name+'.json')).read_text())['sha']
    train,labels=training_probes()
    z=encoded(m,train)
    classes=json.loads((P/'corpus/classes.json').read_text())[0]
    cy=np.asarray([classes.index(s) for s in KNOWN])
    # Recompute the original six-way labels as a positive check on probe identity.
    old=readrows(P/'tests/intent.jsonl')
    vectors=encoded(m,prompts_of(old+rs))
    sc=probe_model(z,np.eye(len(classes))[labels],vectors)[:,cy]
    recorded=json.loads((P/'results'/('intent-'+name+'.json')).read_text())['probe'][:len(old)]
    assert [KNOWN[i] for i in sc[:len(old)].argmax(-1)]==recorded
    sc=sc[len(old):]
    act=np.asarray([KNOWN.index(r['act']) for r in rs])
    ix=np.arange(len(rs));a=sc[ix,act]-sc[ix,act[ix^1]]
    prediction=sc.argmax(-1)
    chosen=a>0
    answer=respond(m,[dict(context=r['context']) for r in rs],0.)
    out={}
    for label in ['all','positive','cancel']:
        mask=np.array([label=='all' or label==r['group'] for r in rs])
        both=chosen[mask].reshape(-1,2)
        d=a[mask].reshape(-1,2).sum(1)
        scores={'six':float((prediction[mask]==act[mask]).mean()),'two':float(chosen[mask].mean()),'both':float(both.all(1).mean()),
                'joint':float(((d>0)+.5*(d==0)).mean()),'ties':float((a[mask]==0).mean()),
                'same':float(np.mean([answer[i]==answer[i^1] for i in ix[mask]]))}
        for act_name,check in [('poem',lambda a:a.count('\n')==2),('question',lambda a:'?' in a)]:
            here=ix[(act==KNOWN.index(act_name))&mask]
            valid=np.asarray(list(map(check,answer)))
            scores[act_name]={'n':len(here),'yes':float(valid[here].mean()),'other':float(valid[here^1].mean()),
                              'selective':float((valid[here]&~valid[here^1]).mean())}
        out[label]=scores
    update_json(P/'results'/f'twoacts-{name}.json',dict(scores=out,delta=a.tolist(),pred=prediction.tolist(),replies=answer))
    print(name,'finished',out['all']['two'],out['all']['both'],flush=True)
if __name__=='__main__':
    os.umask(0o077);check_freeze()
    rr=check_rows()
    for name in sys.argv[1:]:evaluate(name,rr)
