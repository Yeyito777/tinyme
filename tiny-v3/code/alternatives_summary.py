from stats import *
def summarize():
    names=read(P/'notes/plan.json')['names']['primary']
    data=[read(R/('alternatives-'+n+'.json')) for n in names]
    agg=nested_avg(data)
    agg['average']={key:avg(agg[s][key]['mean'] for s in ('pending','switch')) for key in ('correct','rejected','correct_matched','rejected_matched')}
    agg['average']['close']=avg(agg[s]['close'] for s in ('pending','switch'))
    assert abs(agg['average']['close']-read(R/'forecast.json')['primary']['independent']['center']['single'])<.0001
    agg['by_seed']=[{s:[r[s]['correct']['mean'],r[s]['rejected']['mean'],r[s]['close']] for s in ('pending','switch')} for r in data]
    print(agg['average'])
    write(R/'alternatives.json',agg)
if __name__=='__main__':summarize()
