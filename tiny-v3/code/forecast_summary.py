from stats import *
from intervals import paired_interval
def summarize(names):
    trials=[read(R/f'forecast-{n}.json') for n in names]
    def no_bits(r):
        return {k:{w:{key:val for key,val in i.items() if key!='outcome'} for w,i in d.items()} for k,d in r.items()}
    x=nested_avg([no_bits(t) for t in trials])
    x['independent']=nested_avg([x[k] for k in ('pending','switch')])
    x['independent']['n']=376
    for scale in ['center','raw','dot']:x['independent'][scale].pop('pairs');x['independent'][scale].pop('tied')
    x['n']=len(names)
    print(names[0],len(names),*[f"{group} {x[group]['center']['joint']:.3f}" for group in ['simulator','now','wait','aside','bind','pending','switch','independent']])
    for group in ['simulator','now','wait','aside','bind','pending','switch','independent']:
        x[group]['by_seed']=[avg(r[g]['center']['joint'] for g in (('pending','switch') if group=='independent' else [group])) for r in trials]
    classes=[families(rows(P/'sealed'/(k+'.jsonl'))) for k in ('pending','switch')]
    matrices=[np.asarray([r[k]['center']['outcome'] for r in trials],dtype=float)*.5 for k in ('pending','switch')]
    x['above_chance']=paired_interval(matrices,classes)
    return x
if __name__=='__main__':
    plan=read(P/'notes/plan.json')
    out={key:summarize(plan['names'][key]) for key in ('primary','placebo')}
    if (R/'forecast-split3e.json').exists():
        for sub in ['j','e']:out['split'+sub]=summarize([f'split{i}{sub}' for i in range(1,4)])
    write(R/'forecast.json',out)
