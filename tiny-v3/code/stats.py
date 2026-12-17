"""Study aggregation and paired intervals, using no raw historical messages."""
from pathlib import Path
import json, sys, re, itertools, hashlib
from collections import defaultdict,Counter
import numpy as np
from intervals import families,score_arrays,diff
from meter import assess,summary as meter_summary
P=Path(__file__).resolve().parents[1]
R=P/'results'
def read(path):return json.loads(Path(path).read_text())
def rows(path):return [json.loads(x) for x in Path(path).read_text().splitlines()]
def avg(seq):return float(np.mean(list(seq)))
def write(path,record):
    p=Path(path)
    tmp=p.with_suffix('.partial')
    tmp.write_text(json.dumps(record,indent=2,ensure_ascii=False,allow_nan=False))
    tmp.replace(p)
def get_runs():
    plan=read(P/'notes/plan.json')
    runs={}
    training={}
    for arm,names in plan['names'].items():
        runs[arm]=[read(R/f'test-{n}.json') for n in names]
        assert [r['name'] for r in runs[arm]]==names
        if arm=='v2':
            assert len(set(r['sha'] for r in runs[arm]))==1
            assert [r['sampler_seed'] for r in runs[arm]]==plan['samplers']
            continue
        training[arm]=[read(R/f'{name}.json') for name in names]
        assert len(training[arm])==len(plan['seeds'])
        for j,(run,meta) in enumerate(zip(runs[arm],training[arm])):
            assert meta['sha']==run['sha']
            assert meta['args']['seed']==plan['seeds'][j] and meta['args']['mode']==plan['methods'][arm]['mode']
            assert meta['initial']==runs['v2'][0]['sha'] and meta['param_count']==9999168
            assert run['sampler_seed']==plan['samplers'][j]
            assert meta['steps']==plan['methods'][arm]['steps']
            assert meta['args']['scale']==plan['methods'][arm]['weight']
            assert meta['args']['depth']==plan['methods'][arm]['depth']
            assert meta['args'].get('bridge',False)==plan['methods'][arm].get('bridge',False)
    for arm,metas in training.items():
        for m,b in zip(metas,training['ordinary']):
            if m['steps']==b['steps']:
                assert (m['batch_hash'],m['targets'],m['examples'])==(b['batch_hash'],b['targets'],b['examples'])
    return plan,runs,training
def grouped(model,which,clusters):
    arrays=score_arrays(model,which)
    agg={}
    for key,z,cs in zip(['pending','switch'],arrays,clusters):
        by=defaultdict(list)
        for j,(group,_) in enumerate(cs):by[group].append(z[:,j])
        agg[key]=dict(mean=float(z.mean()),groups={g:avg(group) for g,group in by.items()})
    agg['mean']=avg(z.mean() for z in arrays)
    agg['by_seed']=np.mean([z.mean(1) for z in arrays],axis=0).tolist()
    return agg
def success_breakdown(model,cases):
    result={}
    for suite,pairs in cases.items():
        codes=Counter()
        transitions=Counter()
        for run in model:
            ans=run['cases'][suite]['greedy']['reply']
            for k,pair in enumerate(pairs):
                label=[]
                for text,r in zip(ans[2*k:2*k+2],pair):
                    w=set(re.findall(r'\w+',text.casefold()))
                    a,b=bool(w.intersection(r['accept'])),bool(w.intersection(r['reject']))
                    status=['neither','foil','hit','both'][int(a)*2+int(b)]
                    codes[status]+=1
                    label.append(status)
                transitions[tuple(sorted(label))]+=1
        n=sum(codes.values())
        result[suite]=dict(codes={k:v/n for k,v in codes.items()},
           both_hit=transitions['hit','hit']*2/n,
           always_same_candidate=transitions['foil','hit']*2/n,
           no_candidate_either=transitions['neither','neither']*2/n,
           inverted=transitions['foil','foil']*2/n)
    return result
def nested_avg(ds):
    x=ds[0]
    if isinstance(x,dict):return {k:nested_avg([d[k] for d in ds]) for k in x}
    if isinstance(x,list):return np.mean(ds,axis=0).tolist()
    return avg(ds)
def aggregate(all_arms=True):
    plan,runs,training=get_runs()
    cases={};clusters=[]
    for name in ['pending','switch']:
        data=rows(P/'sealed'/(name+'.jsonl'))
        clusters.append(families(data))
        groups=defaultdict(list)
        for row in data:groups[row['pair']].append(row)
        cases[name]=list(groups.values())
    res={'plan':plan,'scores':{},'comparisons':{},'timing':{}}
    for arm,model in runs.items():
        scores={}
        for what in ['greedy','sample','greedy_hit','sample_hit','baseline','swap','sham','baseline_margin','swap_margin','sham_margin','both_prefer','stuck']:
            scores[what]=grouped(model,what,clusters)
        scores['failures']=success_breakdown(model,cases)
        scores['dm']=nested_avg([r['dm'] for r in model])
        scores['legacy']={k:{s:avg([sum(r['legacy'][k][s]) for r in model]) for s in ['greedy','sample']} for k in ['final','heldout']}
        scores['legacy_rate']={k:{s:v/len(model[0]['legacy'][k][s]) for s,v in sub.items()} for k,sub in scores['legacy'].items()}
        scores['creative']=[dict(sample=meter_summary([t for r in model for t in r['scenarios'][j]['draws']]),
                greedy=meter_summary([r['scenarios'][j]['greedy'] for r in model])) for j in range(8)]
        scores['seconds']=sum(r['seconds'] for r in model)
        if (R/('diag-'+model[0]['name']+'.json')).is_file():
            diagnostics=[read(R/('diag-'+r['name']+'.json')) for r in model if (R/('diag-'+r['name']+'.json')).is_file()]
            scores['diagnostics']=nested_avg([{k:v for k,v in info.items() if k!='mode'} for info in diagnostics])
            scores['diagnostic_n']=len(diagnostics)
        if (R/('lex-'+model[0]['name']+'.json')).is_file():
            checks=[read(R/('lex-'+r['name']+'.json')) for r in model if (R/('lex-'+r['name']+'.json')).is_file()]
            scores['stress']=nested_avg([{k:v for k,v in z.items() if k!='bits'} for z in checks])
            scores['stress_n']=len(checks)
        res['scores'][arm]=scores
    comparisons=[('primary','ordinary'),('primary','labels'),('primary','longer'),('primary','v2')]
    comparisons+=[(a,'ordinary') for a in runs if a not in ('ordinary','primary','v2')]
    comparisons+=[('ordinary','v2'),('labels','v2')]
    for a,b in comparisons:
        if a not in runs or b not in runs:continue
        stats={}
        for metric in ['greedy','sample','greedy_hit','baseline','both_prefer','stuck']:
            stats[metric]=diff(runs[a],runs[b],clusters,metric,reps=20000)
        res['comparisons'][a+'-'+b]=stats
    for k,metas in training.items():
        res['timing'][k]=dict(n=len(metas),seconds=sum(m['train_s'] for m in metas),
             seconds_median=float(np.median([m['train_s'] for m in metas])),
             step_ms_median=float(np.median([m['step_ms'] for m in metas])),
             targets=avg(m['targets'] for m in metas),examples=metas[0]['examples'],
             trainable=metas[0]['trainable'],steps=metas[0]['steps'])
    write(R/'summary.json',res)
    for a,s in res['scores'].items():
        print(a,'greedy, sample, hit, direction, dm',*[round(s[k]['mean']*100,2) for k in ['greedy','sample','greedy_hit','baseline']],round(s['dm']['token_nll'],4))
    for vs in ('ordinary','labels','longer','v2'):
        z=res['comparisons']['primary-'+vs]['greedy']
        print('vs',vs,'delta and CI',*[round(z[k]*100,3) for k in ('delta','lo','hi')])
    return res
if __name__=='__main__':aggregate()
