from stats import *
def compute():
    plan=read(P/'notes/plan.json')
    results={}
    for key in ['v2','ordinary','primary','placebo']:
        files=plan['names'][key][:(1 if key=='v2' else 5)]
        rr=[read(R/f'personal-{name}.json') for name in files]
        out=nested_avg(rr);results[key]=out
        assert out['n']==496 and out['pools']==62
        print(key, 'n',len(rr), 'uncut',out['complete_pools'],'pools with duplicates',out['duplicated_pools'])
        for metric in ['likelihood_raw','likelihood_adjusted','predictor_raw','predictor_adjusted']:
            if metric not in out:continue
            print(metric,*[round(out[metric][part]['first']*100,2) for part in ['all','complete']])
        out['shuffles']={k:[x[k]['all']['first'] for x in rr] for k in out if isinstance(out[k],dict)}
    write(R/'personal.json',results)
if __name__=='__main__':compute()
