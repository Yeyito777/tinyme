from benchmark import *
def ladder(m,name):
    raw=readrows(P/'tests/ladder.jsonl')
    pairs=make_pairs(raw)
    rs=[r for pp in pairs for r in pp]
    g=[a['group'] for a,b in pairs]
    assert max(len(x) for x in prompts_of(rs))<183
    text=respond(m,rs,0.)
    results=pairsummary(pairs,text)
    ranked=forced(m,pairs,prompts_of,depth=4,patch=False)
    results['prefs']=grouped([int(sum(p['baseline'])>0) for p in ranked],g)
    results['both_prefer']=grouped([int(min(p['baseline'])>0) for p in ranked],g)
    results['one']=grouped(np.array(results['hit']).reshape(-1,2).mean(1),g)
    print(name,results['groups'],flush=True)
    update_json(P/'results'/('ladder-'+name+'.json'),results)
if __name__=='__main__':
    os.umask(0o077)
    check_freeze()
    for name in sys.argv[1:]:ladder(getmodel(name),name)
