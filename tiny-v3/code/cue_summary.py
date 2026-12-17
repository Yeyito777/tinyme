from stats import *
from meter import norm,training_text
def summary():
    plan=read(P/'notes/plan.json')
    all_data={}
    allresp,lines=training_text()
    for arm,names in plan['names'].items():
        inputs=[read(R/('cue-'+name+'.json')) for name in names if (R/('cue-'+name+'.json')).is_file()]
        if not inputs:continue
        scores={}
        for cond in ['full','original','canonical']:
            for group in ['overall','novel','familiar']:
                rows=[x for cohort in inputs for x in cohort if x['condition']==cond and (x['group']==group or group=='overall')]
                poems=[x['answer'] for x in rows if x['act']=='poem']
                qs=[x['answer'] for x in rows if x['act']=='question']
                assert len(poems)==len(qs)
                met=meter_summary(poems)
                flags=[assess(v) in ('exact','possible') for v in poems]
                sc=dict(n=len(poems),three=met['three']/len(poems),question=avg('?' in x for x in qs),
                     meter=avg(flags),meter_recombined=avg(ok and set(norm(v).split(' | '))<=lines for ok,v in zip(flags,poems)),counts=met)
                scores.setdefault(cond,{})[group]=sc
        scores['models']=len(inputs)
        all_data[arm]=scores
        print(arm,[round(scores[cond]['overall']['three'],3) for cond in ['full','original','canonical']],
                  [round(scores[cond]['overall']['meter'],3) for cond in ['full','original','canonical']])
    write(R/'cues.json',all_data)
if __name__=='__main__':summary()
