"""Secondary results, grouped by split-gradient rule."""
from stats import *
from verify_analysis import stream_digest
def compute():
    cohorts={}
    ref=read(R/'test-v2.json')['sha']
    clusters=[families(rows(P/'sealed'/(k+'.jsonl'))) for k in ('pending','switch')]
    results={};trained=[]
    for key,c in [('spoken','o'),('joint','j'),('separate','e')]:
        names=['split'+str(i)+c for i in range(1,4)]
        runs=[read(R/('test-'+name+'.json')) for name in names]
        cohorts[key]=runs
        meta=[read(R/(name+'.json')) for name in names]
        for x,m,t,s in zip(runs,meta,[7547,8447,9157],[25261,28393,31481],strict=True):
            spec=m['args']
            assert spec['split']==c and spec['bridge'] and spec['table_frozen'] and spec['depth']==3
            assert spec['mode']==('ntp' if c=='o' else 'ema_nce')
            assert spec['scale']==(0 if c=='o' else .17)
            assert m['param_count']==9999168 and m['steps']==960 and spec['seed']==t
            assert m['batch_hash']==stream_digest(t,960)
            assert m['initial']==ref and m['sha']==x['sha'] and x['sampler_seed']==s
            assert x['name']==spec['name'] and x['dm']['n']==496 and np.isfinite(np.array(m['curves'])).all()
            trained.append(m['sha'])
        sub=results[key]={}
        for measurement in ['greedy','sample','greedy_hit','baseline','both_prefer']:
            sub[measurement]=grouped(runs,measurement,clusters)
        sub['dm']=nested_avg([m['dm'] for m in runs])
        sub['ladder']=nested_avg([read(R/('ladder-'+n+'.json'))['groups'] for n in names])
        sub['development']=nested_avg([read(R/('pilot-'+n+'.json'))['result'] for n in names])
        sub['probe']=nested_avg([read(R/('diag-'+n+'.json'))['probe'] for n in names])
        sub['seconds']=sum(m['train_s'] for m in meta)
        print(key,'dev',sub['development']['paired'],'novel',sub['greedy']['mean'],'sample',sub['sample']['mean'],'loss',sub['dm']['token_nll'])
    assert len(set(trained))==9
    results['difference']={f'{a}-{b}':diff(cohorts[a],cohorts[b],clusters) for a,b in [('joint','spoken'),('separate','spoken'),('separate','joint')]}
    write(R/'split.json',results)
    return results
if __name__=='__main__':compute()
