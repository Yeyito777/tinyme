"""Quantify forced log odds after replacing the two context states before block five."""
from stats import *
from intervals import paired_interval
def compute():
    plan,runs,_=get_runs()
    clusters=[families(rows(P/'sealed'/(k+'.jsonl'))) for k in ('pending','switch')]
    out={}
    for metric in ('margin','assignment'):
        ss={}
        mm='_margin' if metric=='margin' else ''
        for key in ('ordinary','primary','placebo'):
            opposite=score_arrays(runs[key],'swap'+mm)
            random=score_arrays(runs[key],'sham'+mm)
            ss[key]=[x-y for x,y in zip(opposite,random)]
        ss['primary-ordinary']=[x-y for x,y in zip(ss['primary'],ss['ordinary'])]
        out[metric]={k:paired_interval(v,clusters) for k,v in ss.items()}
        print(metric,{k:tuple(round(z[x],4) for x in ('delta','lo','hi')) for k,z in out[metric].items()})
    write(R/'patch.json',out)
if __name__=='__main__':compute()
