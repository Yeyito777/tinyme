"""Describe how the small net improvement is distributed over templates and prompts."""
from stats import *
def compute():
    plan,tests,_=get_runs()
    ordinary=score_arrays(tests['ordinary'],'greedy')
    primary=score_arrays(tests['primary'],'greedy')
    detail={};inc=0.
    for key,p,o in zip(('pending','switch'),primary,ordinary):
        raw=rows(P/'sealed'/(key+'.jsonl'))
        labels=families(raw);out={}
        names=list(dict.fromkeys(y for x,y in labels))
        d=p-o
        sums={n:int(d[:,[y==n for x,y in labels]].sum()) for n in names}
        lead=max(names,key=sums.get)
        mask=np.array([y==lead for x,y in labels])
        assert lead=={'pending':'template-07','switch':'paint_samples'}[key]
        out.update(net_extra=int(d.sum()),gained=int((d>0).sum()),lost=int((d<0).sum()),lead=lead,
            template_groups=len(sums),nonzero_families=sum(v!=0 for v in sums.values()),n_pairs=len(labels),
            unchanged_count=int((d.sum(0)==0).sum()),always_same=int(np.all(d==0,axis=0).sum()),
            biggest_extra=sums[lead],families=sums,lead_cases=np.flatnonzero(mask).tolist(),
            lead_ordinary=float(o[:,mask].mean()),lead_primary=float(p[:,mask].mean()),
            without_ordinary=float(o[:,~mask].mean()),without_primary=float(p[:,~mask].mean()),
            diff=float(d.mean()),without=float(d[:,~mask].mean()))
        detail[key]=out
        inc+=sums[lead]/(len(labels)*len(d)*2)
    total=avg(v['diff'] for v in detail.values())
    final=dict(original=total,removed_contribution=inc,share=inc/total,remaining=avg(v['without'] for v in detail.values()))
    for k,v in detail.items():print(k,{x:y for x,y in v.items() if x!='families'})
    print('summary',final)
    detail['summary']=final
    write(R/'concentration.json',detail)
if __name__=='__main__':compute()
