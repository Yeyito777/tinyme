from stats import *
from intervals import paired_interval
from fresh_tasks import check
from verify_analysis import wordmatch,privacy
def compute():
    plan=read(P/'notes/plan.json')
    raw=check();keep=('position','timeline');allowed,bank=privacy()
    clusters=[families(raw[k]) for k in keep]
    out={};scores={}
    for arm in ['v2','ordinary','primary']:
        names=plan['names'][arm][:1 if arm=='v2' else 5]
        rr=[read(R/f'fresh-{n}.json') for n in names]
        res=out[arm]={}
        scores[arm]={}
        for suite,rs in raw.items():
            g=np.array([s['group'] for s in rs[::2]])
            for batch in rr:
                r=batch[suite]
                flags=[wordmatch(answer,row) for row,answer in zip(rs,r['reply'],strict=True)]
                assert flags==r['hit'] and r['pair']==np.array(flags).reshape(-1,2).prod(1).tolist()
                assert all(allowed(t,bank) for t in r['reply'] if t)
            x=np.array([r[suite]['pair'] for r in rr])
            scores[arm][suite]=x
            res[suite]={'n':len(g),'pair':float(x.mean()),'seed':x.mean(1).tolist(),'item':avg(v[suite]['accuracy'] for v in rr),
                        'groups':{k:float(x[:,g==k].mean()) for k in sorted(set(g))}}
        res['fresh']=avg(res[k]['pair'] for k in keep)
        res['familiar_topics']=avg([res['position']['groups']['food'],res['timeline']['groups']['colors']])
        res['different_topics']=avg([res['position']['groups']['things'],res['timeline']['groups']['other']])
        print(arm,res['fresh'],res['position']['groups'],res['timeline']['groups'],res['same']['groups'])
    d={k:scores['primary'][k]-scores['ordinary'][k] for k in raw}
    out['delta']=paired_interval([d[k] for k in keep],clusters)
    print('delta',out['delta'])
    write(R/'transfer.json',out)
if __name__=='__main__':compute()
