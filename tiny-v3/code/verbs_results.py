from stats import *
from verify_analysis import privacy
def measure():
    plan=read(P/'notes/plan.json')
    offers=rows(P/'tests/twoacts/cases.jsonl')[::2]
    active=np.asarray([r[k] for r in offers for k in ('first','second','second','first')])
    assert len(active)==480
    allowed,index=privacy()
    result={}
    for key in ('v2','ordinary','primary'):
        lst=plan['names'][key][:1 if key=='v2' else 5]
        inputs=[read(R/f'verbs-{n}.json') for n in lst]
        d=np.asarray([t['delta'] for t in inputs]);w=np.asarray([t['replies'] for t in inputs])
        assert d.shape==w.shape==(len(lst),480) and np.isfinite(d).all()
        assert all(not x or allowed(x,index) for x in w.flatten())
        ok=d>0;p=ok.reshape(-1,2)
        q=w.reshape(-1,2)
        results={'two':float(ok.mean()),'by_run':ok.mean(1).tolist(),'both':float(p.all(1).mean()),'wrong_both':float((~p).all(1).mean()),
                 'same_choice':float((p[:,0]!=p[:,1]).mean()),'same_reply':float((q[:,0]==q[:,1]).mean()),
                 'ties':int((d==0).sum()),'all_four':float(ok.reshape(-1,4).all(1).mean())}
        for act,check in [('poem',lambda text:text.count('\n')==2),('question',lambda text:'?' in text)]:
            here=np.flatnonzero(active==act)
            yes=np.vectorize(check)(w)
            results[act]=dict(yes=float(yes[:,here].mean()),foil=float(yes[:,here^1].mean()),selective=float((yes[:,here]&~yes[:,here^1]).mean()))
        result[key]=results
        print(key,results['two'],results['both'],results['same_choice'],results['same_reply'])
    write(R/'verbs.json',result)
if __name__=='__main__':measure()
