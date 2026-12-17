from stats import *
def collect():
    plan=read(P/'notes/plan.json')
    lex=set(read(P/'corpus/classes.json')[1])
    results={}
    for arm in ('ordinary','primary'):
        info={};names=plan['names'][arm]
        for key,expected in [('pending',107),('switch',104)]:
            rr=rows(P/'sealed'/(key+'.jsonl'))
            ok=np.array([a['accept'][0] in lex and b['accept'][0] in lex for a,b in zip(rr[::2],rr[1::2])])
            assert ok.sum()==expected
            data=[]
            for n in names:
                original=read(R/f'test-{n}.json')['cases'][key]
                lower=read(R/f'lower-{n}.json')[key]
                rec={'original':{'pair':original['greedy']['pair'],'joint':[int(sum(p['baseline'])>0) for p in original['prefs']]},'lower':{'pair':lower['pair'],'joint':lower['joint']}}
                if arm=='primary':
                    rec['original']['read']=.5+.5*np.asarray(read(R/f'forecast-{n}.json')[key]['center']['outcome'])
                    rec['lower']['read']=.5+.5*np.asarray(lower['read'])
                data.append({tag:{subset:{measure:float(np.asarray(v)[mask].mean()) for measure,v in metrics.items()} for subset,mask in [('all',np.ones(len(ok),bool)),('familiar',ok),('other',~ok)]} for tag,metrics in rec.items()})
            info[key]=nested_avg(data)
        info['average']=nested_avg([info['pending'],info['switch']]);results[arm]=info
        print(arm,info['average'])
    write(R/'casing.json',results)
if __name__=='__main__':collect()
