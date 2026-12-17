"""Aggregate transfer of named actions on the held-out supplementary exercise."""
from stats import *
def compute():
    plan=read(P/'notes/plan.json')
    out={}
    for arm,files in plan['names'].items():
        trials=[read(R/('intent-'+name+'.json')) for name in files if (R/('intent-'+name+'.json')).exists()]
        if not trials:continue
        by=nested_avg([r['summary'] for r in trials])
        by['n_models']=len(trials)
        out[arm]=by
        print(arm,'n',len(trials),'6-way',round(by['class6'],3),'joint',round(by['joint'],3),'poem',round(by['greedy']['poem']['strict'],3),'question',round(by['greedy']['question']['strict'],3))
    write(R/'intent-summary.json',out)
    return out
if __name__=='__main__':compute()
