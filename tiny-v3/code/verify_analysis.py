"""Recompute masked claims and protocol integrity independent of the MLX scoring path."""
from pathlib import Path
import json,hashlib,sys,math,re,collections,statistics,importlib.util
import numpy as np
P=Path(__file__).resolve().parents[1];R=P/'results'
def read(path):return json.loads(path.read_text())
def verify_hashes():
    n=0
    for f in ['protocol','sealed','freeze','additional','extensions','dialogue']:
        for line in (P/'notes'/(f+'.sha256')).read_text().splitlines():
            h,name=line.split()
            assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h,name
            n+=1
    return n
def stream_digest(seed,updates):
    # Derive from serialized row counts and seed with no private replay data.
    a,b=[len(np.load(P/'corpus'/(name+'.npz'))['seq']) for name in ('sim','acts')]
    streams=np.random.SeedSequence(seed).spawn(3)
    def first(n,columns,k):
        rng=np.random.default_rng(streams[k])
        buf=[]
        while len(buf)<updates*columns:buf.extend(rng.permutation(n).tolist())
        return np.reshape(buf[:columns*updates],(updates,columns))
    sims=first(a//2,16,0)
    left=np.repeat(2*sims,2,axis=1)
    left[:,1::2]+=1
    all_ids=np.column_stack((left,a+first(b,8,1),a+b+first(12000,12,2))).astype(np.int64)
    return hashlib.sha256(all_ids.tobytes()).hexdigest()
def privacy():
    path=P.parent/'tiny-v2/stage/privacy.py'
    spec=importlib.util.spec_from_file_location('guard',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.allowed,module.load()
def wordmatch(reply,r):
    w=reply.casefold()
    yes=any(re.search(r'(?<!\w)'+re.escape(z)+r'(?!\w)',w) for z in r['accept'])
    no=any(re.search(r'(?<!\w)'+re.escape(z)+r'(?!\w)',w) for z in r['reject'])
    return int(yes and not no)
def clean_read(rows):
    pairs=collections.OrderedDict()
    for row in rows:pairs.setdefault(row['pair'],[]).append(row)
    assert all(len(v)==2 for v in pairs.values())
    return [r for cases in pairs.values() for r in cases]
def independent_summary(model,rs,validate):
    rates=[];wrote=0
    for suite in ['pending','switch']:
        scored=model['cases'][suite]
        counts=[]
        for mode in ['greedy','sample']:
            entries=scored[mode]
            assert len(entries['reply'])==len(rs[suite])
            marks=[wordmatch(s,r) for s,r in zip(entries['reply'],rs[suite],strict=True)]
            assert entries['hit']==marks
            flags=[marks[i]&marks[i+1] for i in range(0,len(marks),2)]
            assert flags==entries['pair']
            assert abs(sum(flags)/len(flags)-entries['success'])<.000001
            counts.append(sum(flags)/len(flags))
            for a in entries['reply']:validate(a);wrote+=1
        rates.append(counts)
    for suite in ['actions','casual']:
        social=model['social'][suite]
        for mode in ['greedy','sample']:
            for a in social[mode]:validate(a);wrote+=1
    for q in model['scenarios']:
        for a in [q['greedy'],*q['draws']]:validate(a);wrote+=1
    assert len(model['scenarios'])==8 and model['dm']['token_count']==9787
    assert model['dm']['n']==496
    return [(a+b)/2 for a,b in zip(*rates)],wrote
def main(require_all=False):
    n=verify_hashes()
    plan=read(P/'notes/plan.json')
    ref=read(R/'summary.json') if (R/'summary.json').is_file() else None
    test={k:clean_read([json.loads(line) for line in (P/'sealed'/(k+'.jsonl')).read_text().splitlines()]) for k in ['pending','switch']}
    allowed,index=privacy()
    unique=set()
    def check(t):
        assert isinstance(t,str)
        if t and t not in unique:assert allowed(t,index)
        unique.add(t)
    hashes=set()
    counted=0;groups={};v2=None;runs=0;all_cells=0
    cache={}
    for arm,models in plan['names'].items():
        estimates=[]
        for i,name in enumerate(models):
            f=R/f'test-{name}.json'
            if not f.is_file() and not require_all:continue
            rec=read(f)
            assert rec['sampler_seed']==plan['samplers'][i]
            assert rec['name']==name
            if name=='v2':v2=rec
            if arm=='v2':
                for typ in ('pending','switch'):assert rec['cases'][typ]['greedy']==v2['cases'][typ]['greedy']
            else:
                train=read(R/(name+'.json'))
                assert train['initial']==v2['sha']
                assert rec['sha']==train['sha']
                assert rec['sha'] not in hashes
                hashes.add(rec['sha'])
                assert train['param_count']==9999168
                cfg=plan['methods'][arm]
                assert train['args']['mode']==cfg['mode']
                assert train['args']['lr']==.000165 and train['args']['depth']==4
                assert train['args']['scale']==cfg['weight']
                assert train['args']['seed']==plan['seeds'][i]
                k=(plan['seeds'][i],cfg['steps'])
                if k not in cache:cache[k]=stream_digest(*k)
                assert train['batch_hash']==cache[k]
                assert train['examples']==cfg['steps']*52 and train['window']==96
                assert np.isfinite(np.asarray(train['curves'])).all()
                runs+=1
            rates,ntexts=independent_summary(rec,test,check)
            all_cells+=1;counted+=ntexts
            estimates.append(rates)
        if not estimates:continue
        agg=np.mean(estimates,axis=0)
        groups[arm]=[len(estimates),*agg.tolist()]
        if ref is not None and require_all:
            assert np.allclose(agg,[ref['scores'][arm][k]['mean'] for k in ('greedy','sample')],atol=1e-9)
    if require_all:
        assert runs==35 and all_cells==40 and ref is not None
        e=ref['comparisons']['primary-ordinary']['greedy']
        assert abs(groups['primary'][1]-groups['ordinary'][1]-e['delta'])<1e-8
        assert abs(sum(e['each'])/5-e['delta'])<1e-8
        assert all(not read(R/'audit.json')[k]['flagged'] for k in ('pending','switch','casual','actions'))
    report=dict(assets=n,training_runs=runs,evaluations=all_cells,generated=counted,distinct_generated=len(unique),rates=groups)
    if require_all:(R/'verified.json').write_text(json.dumps(report,indent=2))
    print('PASS assets',n,'trained',runs,'evaluated',all_cells,'responses checked',counted,'unique',len(unique),flush=True)
if __name__=='__main__':main('--final' in sys.argv)
