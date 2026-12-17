from stats import *
from verify_analysis import privacy
def compute():
    plan=read(P/'notes/plan.json')
    extra=rows(P/'tests/twoacts/cases.jsonl')
    original=rows(P/'tests/intent.jsonl')
    assert all(('haiku' in r['context'][0].lower())==(r['act']=='poem') for r in original)
    allowed,index=privacy()
    out={}
    for key in ['v2','ordinary','primary']:
        ns=plan['names'][key][:1 if key=='v2' else 5]
        results=[read(R/f'twoacts-{name}.json') for name in ns]
        for z in results:
            assert len(z['replies'])==len(z['delta'])==len(extra)
            assert all(not x or allowed(x,index) for x in z['replies'])
            a=np.array(z['delta'])
            assert abs((a>0).mean()-z['scores']['all']['two'])<1e-8
            assert abs((a.reshape(-1,2)>0).all(-1).mean()-z['scores']['all']['both'])<1e-8
        out[key]=nested_avg([r['scores'] for r in results])
        out[key]['by_seed']=[r['scores']['all']['two'] for r in results]
        print(key,out[key]['all'])
    write(R/'twoacts.json',out)
if __name__=='__main__':compute()
