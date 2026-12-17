"""Paired, stratified template-family × seed bootstrap for the predeclared score.
The same training shuffle and family resamples apply to both arms.
"""
from collections import defaultdict
import numpy as np
def families(rows):
    seen=defaultdict(list)
    for r in rows:seen[r['pair']].append(r)
    out=[]
    for a,b in seen.values():
        assert (a['group'],a['family'])==(b['group'],b['family'])
        assert a['accept']==b['reject'] and b['accept']==a['reject']
        out.append((a['group'],a['family']))
    return out
def balanced_groups(labels):
    g=defaultdict(lambda:defaultdict(list))
    for i,(kind,family) in enumerate(labels):g[kind][family].append(i)
    indices=[np.array(list(sub.values())) for sub in g.values()]
    assert len(set(sub.shape for sub in indices))==1
    return indices
def paired_interval(values,clusters,reps=20000,seed=85603):
    n=values[0].shape[0]
    rng=np.random.default_rng(seed)
    seed_weights=rng.multinomial(n,np.ones(n)/n,size=reps)/n
    summary=np.zeros(reps)
    for diffs,labels in zip(values,clusters,strict=True):
        assert diffs.shape==(n,len(labels))
        groups=balanced_groups(labels)
        suite=np.zeros((reps,n))
        for indices in groups:
            nf=indices.shape[0]
            wt=rng.multinomial(nf,np.ones(nf)/nf,size=reps)/nf
            # Equal family sizes, group sizes and equal weight across the two suites.
            suite+=wt@diffs[:,indices].mean(-1).T
        summary+=(suite*seed_weights).sum(1)/len(groups)
    summary/=len(values)
    change=np.mean([v.mean(axis=1) for v in values],axis=0)
    lo,hi=np.quantile(summary,[.025,.975])
    return dict(delta=float(change.mean()),lo=float(lo),hi=float(hi),
                directions=int((change>0).sum()),each=change.tolist(),n=n,
                leave_one_out=[float(np.delete(change,j).mean()) for j in range(n)] if n>1 else [])
def score_arrays(runs,metric):
    xs=[]
    for key in ('pending','switch'):
        scores=[]
        for run in runs:
            s=run['cases'][key]
            if metric in ('greedy','sample'):v=s[metric]['pair']
            elif metric in ('greedy_hit','sample_hit'):
                v=np.array(s[metric.split('_')[0]]['hit']).reshape(-1,2).mean(1)
            elif metric in ('baseline','swap','sham'):
                v=[float(sum(y[metric])>0) for y in s['prefs']]
            elif metric.endswith('_margin'):
                v=[float(np.mean(y[metric.split('_')[0]])) for y in s['prefs']]
            elif metric=='both_prefer':v=[int(min(y['baseline'])>0) for y in s['prefs']]
            elif metric=='stuck':
                a=s['greedy']['reply']
                v=[int(x.casefold()==y.casefold()) for x,y in zip(a[::2],a[1::2])]
            else:raise ValueError(metric)
            scores.append(v)
        xs.append(np.asarray(scores,dtype=np.float64))
    return xs
def diff(runs,baseline,clusters,metric='greedy',reps=20000):
    x=score_arrays(runs,metric)
    y=score_arrays(baseline,metric)
    return paired_interval([a-b for a,b in zip(x,y)],clusters,reps)
def test():
    rng=np.random.default_rng(89)
    flags=[[(str(g),str(f)) for g in range(groups) for f in range(k) for _ in range(per)]
            for groups,k,per in [(6,12,3),(5,8,4)]]
    v=[rng.normal(size=(5,len(fl))) for fl in flags]
    r=paired_interval(v,flags,reps=5000)
    assert abs(r['delta']-np.mean([a.mean() for a in v]))<1e-11
    c=paired_interval([np.ones_like(a)*.1 for a in v],flags)
    assert np.allclose([c['lo'],c['hi'],c['delta']],.1)
    # Copying observations within each family does not manufacture precision.
    r2=paired_interval([np.repeat(a,5,axis=1) for a in v],[[lab for lab in labs for _ in range(5)] for labs in flags],reps=5000)
    assert np.allclose([r['lo'],r['hi']],[r2['lo'],r2['hi']])
    print('PASS two-suite average, family clustering, seed averaging, identical deltas')
if __name__=='__main__':test()
