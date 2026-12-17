"""Independent validation of matched, warm-started reader transfer."""
from stats import *
from verify_analysis import independent_summary,privacy,clean_read,stream_digest
def compute():
    rs={k:clean_read(rows(P/f'sealed/{k}.jsonl')) for k in ['pending','switch']}
    clusters=[families(rs[k]) for k in ['pending','switch']]
    parent=read(R/'dbridge0.json')
    check,index=privacy()
    def safe(t):
        if t:assert check(t,index)
    groups={};sources={};total=0
    for tag,suffix in [('anchor',''),('words','o'),('embedding','e')]:
        names=['dbridge0'] if not suffix else [f'warm{i}{suffix}' for i in range(1,4)]
        studies=[read(R/f'test-{name}.json') for name in names]
        sources[tag]=studies
        for i,(n,study) in enumerate(zip(names,studies,strict=True)):
            args=read(R/f'{n}.json');a=args['args']
            assert a['depth']==4 and a['bridge'] and args['param_count']==9999168 and args['sha']==study['sha']
            assert study['sampler_seed']==[25261,28393,31481][i]
            if suffix:
                assert a['seed']==[7547,8447,9157][i] and args['initial']==parent['sha']
                assert a['lr']==.0000825 and a['steps']==420 and a['split']==suffix and a['table_frozen']
                assert a['mode']==('ntp' if suffix=='o' else 'ema_nce')
                assert a['scale']==(0 if suffix=='o' else .17)
                assert args['batch_hash']==stream_digest(a['seed'],420)
                assert args['examples']==420*52 and np.isfinite(args['curves']).all()
            total+=independent_summary(study,rs,safe)[1]
        scores=groups[tag]={k:grouped(studies,k,clusters) for k in ('greedy','sample','baseline')}
        scores['dm']=nested_avg([v['dm'] for v in studies])
        scores['development']=nested_avg([read(R/f'pilot-{name}.json')['result'] for name in names])
        if suffix:scores['ladder']=nested_avg([read(R/f'ladder-{name}.json')['groups'] for name in names])
        print(tag,'familiar',scores['development']['paired'],'independent',scores['greedy']['mean'],'sampled',scores['sample']['mean'])
    assert total==14504
    groups['outputs_checked']=total
    groups['difference']=diff(sources['embedding'],sources['words'],clusters)
    write(R/'warm.json',groups)
if __name__=='__main__':compute()
