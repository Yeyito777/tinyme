from stats import *
def main():
    cohorts={k:[read(R/f'test-big{i}{tag}.json') for i in range(1,4)] for k,tag in [('ordinary','o'),('primary','j')]}
    clusters=[families(rows(P/'sealed'/(k+'.jsonl'))) for k in ['pending','switch']]
    outputs={}
    for tag,models in cohorts.items():
        x=outputs[tag]={}
        for k in ['greedy','sample','greedy_hit','baseline']:x[k]=grouped(models,k,clusters)
        x['dm']=nested_avg([m['dm'] for m in models])
        x['ladder']=nested_avg([read(R/('ladder-'+m['name']+'.json'))['groups'] for m in models])
        x['development']=nested_avg([read(R/('pilot-'+m['name']+'.json'))['result'] for m in models])
        x['seconds']=sum(read(R/(m['name']+'.json'))['train_s'] for m in models)
        print(tag,'development paired',x['development']['paired'],'unseen',x['greedy']['mean'],'sample',x['sample']['mean'],'private',x['dm']['token_nll'])
    outputs['difference']=diff(cohorts['primary'],cohorts['ordinary'],clusters)
    write(R/'long.json',outputs)
    print(outputs['difference'])
if __name__=='__main__':main()
