"""Additional descriptive summaries, no training decisions."""
from stats import *
from data import tok
def pairs_for(key):
    out=defaultdict(list)
    for r in rows(P/'sealed'/(key+'.jsonl')):out[r['pair']].append(r)
    assert all(len(p)==2 for p in out.values())
    return list(out.values())
def mentions(row):
    a=row['accept'][0];b=row['reject'][0]
    seen=[w for w in re.findall(r'\w+',' '.join(row['context']).casefold()) if w in (a,b)]
    return {k:int(bool(seen) and seen[j]==a) for k,j in [('first',0),('last',-1)]}
def exact(text,answer):
    return re.findall(r'\w+',text.casefold())==[answer]
def baselines(pairs):
    data={}
    for baseline in ('first','last'):
        a=np.array([[mentions(r)[baseline] for r in pp] for pp in pairs])
        data[baseline]=dict(one=float(a.mean()),paired=float(a.prod(1).mean()))
    data['identical_final']=sum(p[0]['context'][-1]==p[1]['context'][-1] for p in pairs)
    data['both_present']=sum(all(all(w in re.findall(r'\w+',' '.join(r['context']).casefold()) for w in r['accept']+r['reject']) for r in pp) for pp in pairs)
    return data
def decompose(runs,key,pairs,excluded):
    good=np.array([not any(j in excluded for j in (i*2,2*i+1)) for i in range(len(pairs))])
    xs=[r['cases'][key]['greedy'] for r in runs]
    n=len(xs)
    strict=np.array([ [exact(t,pairs[j//2][j%2]['accept'][0]) for j,t in enumerate(result['reply'])] for result in xs]).reshape(n,-1,2)
    bad=np.array([[not bool(t) for t in result['reply']] for result in xs])
    pp=np.array([r['pair'] for r in xs])
    hit=np.array([r['hit'] for r in xs]).reshape(n,-1,2)
    same=np.array([a['context'][-1]==b['context'][-1] for a,b in pairs])
    sub={}
    for k,ix in [('same',same),('new',~same)]:
        if ix.any():sub[k]=dict(n=int(ix.sum()),one=float(hit[:,ix].mean()),pair=float(pp[:,ix].mean()))
    return dict(subset=sub,exact_item=float(strict.mean()),exact_pair=float(strict.prod(-1).mean()),blank=float(bad.mean()),
               unflagged=int(good.sum()),clean=float(pp[:,good].mean()))
def compare_pair_changes(a,b,key):
    s=np.array([r['cases'][key]['greedy']['pair'] for r in a])-np.array([r['cases'][key]['greedy']['pair'] for r in b])
    return dict(gained=int((s==1).sum()),lost=int((s==-1).sum()),tied=int((s==0).sum()),n=int(s.size),unique_gained=int((s.mean(0)>0).sum()),unique_lost=int((s.mean(0)<0).sum()))
def all_extras():
    plan,runs,train=get_runs()
    audit=read(R/'audit.json')
    out={}
    for group in ('pending','switch'):
        pairs=pairs_for(group)
        extras={'heuristic':baselines(pairs)}
        for arm,model in runs.items():
            extras[arm]=decompose(model,group,pairs,audit[group]['flagged'])
        extras['paired_changes']=compare_pair_changes(runs['primary'],runs['ordinary'],group)
        out[group]=extras
    for prefix in ('ladder','lex','read','rerank'):
        out[prefix]={}
        for arm,names in plan['names'].items():
            results=[read(R/(prefix+'-'+name+'.json')) for name in names if (R/(prefix+'-'+name+'.json')).is_file()]
            if not results:continue
            if prefix=='ladder':
                info=nested_avg([{k:x[k] for k in ['groups','prefs','both_prefer','one']} for x in results])
            elif prefix=='lex':
                info=nested_avg([{k:x[k] for k in ['groups','paired','tasks']} for x in results])
            elif prefix=='read':
                info=nested_avg([{group:{key:{k:v for k,v in d.items() if k!='bits'} for key,d in x[group].items() if key in ('center','raw')} for group in ('pending','switch')} for x in results])
            else:
                info=nested_avg([{group:{m:{k:v for k,v in d.items() if k!='bits'} for m,d in x[group]['scores'].items()} for group in ('pending','switch')} for x in results])
                info['weights']=results[0]['weights']
                info['clipped']=sum(x[group]['summary']['clipped'] for x in results for group in ('pending','switch'))
                info['total']=sum(x[group]['summary']['total'] for x in results for group in ('pending','switch'))
            info['n']=len(results)
            out[prefix][arm]=info
    write(R/'extras.json',out)
    return out
if __name__=='__main__':
    if '--heuristics' in sys.argv:
        for key in ('pending','switch'):print(key,baselines(pairs_for(key)))
    else:all_extras()
