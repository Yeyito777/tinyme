"""Print compact partial totals, including no response strings."""
from stats import *
import argparse
if __name__=='__main__':
    plan=read(P/'notes/plan.json')
    print('arm n | paired by suite, combined | sampled combined | single hit | attribution | DM preference, token NLL | old100 | haiku3')
    for key,names in plan['names'].items():
        trials=[read(R/f'test-{name}.json') for name in names if (R/f'test-{name}.json').exists()]
        if not trials:continue
        def avgscore(metric):return [float(x.mean()) for x in score_arrays(trials,metric)]
        vals=avgscore('greedy')
        print(key,len(trials),'|',*(round(x*100,2) for x in [*vals,avg(vals),avg(avgscore('sample')),avg(avgscore('greedy_hit')),avg(avgscore('baseline'))]),'|',
              round(avg(x['dm']['preference'] for x in trials)*100,2),round(avg(x['dm']['token_nll'] for x in trials),4),
              round(avg(sum(x['legacy']['final']['sample']) for x in trials),2),
              sum(t.count('\n')==2 for x in trials for t in x['scenarios'][0]['draws']))
