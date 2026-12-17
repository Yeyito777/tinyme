"""Prospective independent evaluation. Run after freezing the protocol."""
from respond import *
from prefs import make_pairs,forced
from privateval import private_summary
def cases(rows,ans):
    return [hit(a,r['accept'],r['reject']) for a,r in zip(ans,rows)]
def pairsummary(pairs,ans):
    yes=cases([x for p in pairs for x in p],ans)
    both=np.array(yes).reshape(-1,2).prod(1)
    return dict(reply=ans,hit=yes,pair=both.tolist(),success=mean(both),accuracy=mean(yes),
                same=mean([a==b for a,b in zip(ans[::2],ans[1::2])]),
                groups=grouped(both,[p[0]['group'] for p in pairs]))
def scenario_tests():
    # Reconstruction of the motivating failure. The exact archived exchange
    # is not in the evaluation data. Keep unknown details explicit.
    cue='yes really try'
    scenarios=[['can you write me a haiku?', 'oh really',cue],
               ['can you write me a haiku?', 'oh really | oh nice | LOL',cue],
               ['can you write me a haiku?'],
               ['can you write me a haiku about rain?', 'oh really',cue],
               ['can you write me a haiku about a lighthouse?', 'oh really',cue],
               ['can you write me a haiku?', 'oh really', 'nah never mind'],
               ['can you tell me a joke?', 'oh really',cue],
               ['can you ask me a question?', 'oh really',cue]]
    return [dict(context=c) for c in scenarios]
def scenario(m,seed):
    rr=scenario_tests()
    greedy=respond(m,rr,0)
    draws=respond(m,rr*24,.67,seed)
    return [dict(greedy=s,draws=draws[i::len(rr)]) for i,s in enumerate(greedy)]
def eval_all(m,name,sampler_seed,save=True,include_diags=False):
    start=time.monotonic()
    dest=P/'results'/('test-'+name+'.json')
    res={'name':name,'sampler_seed':sampler_seed,'cases':{}}
    frozen=name=='v2' or name.startswith('v2sample_')
    if not frozen:
        meta=json.loads((P/'results'/(name+'.json')).read_text())
        res['sha']=checksum(P/'models'/(name+'.safetensors'))
        assert res['sha']==meta['sha']
    else:res['sha']=checksum(V2)
    for j,key in enumerate(('pending','switch')):
        pairs=make_pairs(readrows(P/'sealed'/(key+'.jsonl')))
        rows=[r for p in pairs for r in p]
        out={'prefs':forced(m,pairs,prompts_of,depth=4 if frozen else meta['args']['depth'])}
        for label,temp in [('greedy',0.),('sample',.67)]:
            replies=respond(m,rows,temp,sampler_seed+133*j)
            out[label]=pairsummary(pairs,replies)
        res['cases'][key]=out
        print(name,key,*(out[k]['success'] for k in ('greedy','sample')),
              'relative',mean([sum(p['baseline'])>0 for p in out['prefs']]),'s',round(time.monotonic()-start,2),flush=True)
    res['social']={}
    for j,key in enumerate(['actions','casual']):
        rows=readrows(P/'sealed'/(key+'.jsonl'))
        res['social'][key]={label:respond(m,rows,temp,sampler_seed+341+j)
                            for label,temp in [('greedy',0.),('sample',.67)]}
    res['legacy']={}
    for j,key in enumerate(['heldout','final']):
        rows=readrows(BASE/'v2'/(key+'.jsonl'))
        res['legacy'][key]={label:cases(rows,respond(m,rows,temp,sampler_seed+584+j))
                             for label,temp in [('greedy',0.),('sample',.67)]}
    res['scenarios']=scenario(m,sampler_seed+700)
    res['dm']=private_summary(m,sampler_seed+917)
    res['seconds']=round(time.monotonic()-start,3)
    if include_diags:
        from diagnose import diagnose
        update_json(P/'results'/('diag-'+name+'.json'),diagnose(m,name))
    if save:update_json(dest,res)
    print(name,'DONE','time',res['seconds'],'dm token',res['dm']['token_nll'],'pref',res['dm']['preference'],flush=True)
    return res
def check_freeze():
    assert (P/'notes/FREEZE.md').is_file()
    for manifest in ['sealed','protocol','freeze']:
        for line in (P/'notes'/(manifest+'.sha256')).read_text().splitlines():
            sha,path=line.split()
            assert checksum(P/path)==sha,path
if __name__=='__main__':
    os.umask(0o077)
    check_freeze()
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='+')
    p.add_argument('--seed',type=int,default=8369)
    p.add_argument('--diag',action='store_true')
    p.add_argument('--replace',action='store_true')
    args=p.parse_args()
    for name in args.names:
        path=P/'results'/('test-'+name+'.json')
        if path.is_file() and not args.replace:raise FileExistsError(name)
        eval_all(getmodel('v2' if name.startswith('v2sample_') else name),name,args.seed,include_diags=args.diag)
