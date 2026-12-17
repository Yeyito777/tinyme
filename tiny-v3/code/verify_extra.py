"""Check supplementary training cells and outputs without access to private replay examples."""
from verify_analysis import verify_hashes,stream_digest,privacy,independent_summary,clean_read
from stats import *
from meter import *
def stream_dialogue(seed):
    # Combine the independently selected conversational and private replay indices.
    m=len(np.load(P/'corpus/dialogue.npz')['seq'])
    assert m==44311
    sources=np.random.SeedSequence(seed).spawn(3)
    arr=[]
    for source,k,n,start in [(0,40,m,0),(2,12,12000,m)]:
        rng=np.random.default_rng(sources[source])
        seq=[]
        while len(seq)<960*k:seq.extend(rng.permutation(n).tolist())
        arr.append(np.reshape(seq[:960*k],(960,k))+start)
    return hashlib.sha256(np.column_stack(arr).astype(np.int64).tobytes()).hexdigest()
def check_probes(full):
    plan=read(P/'notes/plan.json')
    actual=0;counts=Counter()
    for k,names in plan['names'].items():
        for n in names[:1 if k=='v2' else 5]:
            dg=read(R/f'diag-{n}.json');rd=read(R/f'read-{n}.json')
            teacher=k in ['primary','state','future','placebo']
            assert dg['has_ema']==teacher and all(rd[g]['teacher_saved']==teacher for g in ('pending','switch'))
            assert len(read(R/f'lex-{n}.json')['bits'])==720
            assert len(read(R/f'ladder-{n}.json')['pair'])==192
            actual+=1
            for prefix in ('intent','cue','rerank','personal','forecast','fresh','lower','twoacts','verbs','alternatives'):
                if (R/f'{prefix}-{n}.json').exists():counts[prefix]+=1
    assert actual==36
    assert all(counts[k]==n for k,n in dict(intent=26,cue=26,rerank=6,personal=16,forecast=10).items())
    if full:assert counts['fresh']==counts['twoacts']==counts['verbs']==11 and counts['lower']==10 and counts['alternatives']==5
    return dict(diagnostic_sets=actual,series=counts)
def run(full=True):
    n=verify_hashes()
    for check in ['personalmatch','split-design','split-code','forecast','casing','transfer','twoacts','armbyarm','verbs','replication-design','replication','warm','alternatives']:
        for line in (P/f'notes/{check}.sha256').read_text().splitlines():
            code,item=line.split()
            assert code==hashlib.sha256((P/item).read_bytes()).hexdigest(),item
            n+=1
    allow,bank=privacy()
    checked=set()
    def safe(t):
        if t in checked:return
        assert isinstance(t,str)
        if t:assert allow(t,bank)
        checked.add(t)
    rs={key:clean_read(rows(P/f'sealed/{key}.jsonl')) for key in ('pending','switch')}
    original=read(R/'test-v2.json')['sha']
    claims=check_probes(full)
    runs=0;total=0;checkpoints=set()
    for code,seeds,samplers,steps,arms,summary in [('talk',[1741,2797,3931],[5821,11353,5573],960,{'o':'o','j':'j'},'dialogue'),
            ('big',[7103,8731,9209],[23057,24953,31657],2880,{'o':'ordinary','j':'primary'},'long'),
            ('split',[7547,8447,9157],[25261,28393,31481],960,{'o':'spoken','j':'joint','e':'separate'},'split')]:
        for i,(seed,sampler) in enumerate(zip(seeds,samplers,strict=True),1):
            digest=stream_dialogue(seed) if code=='talk' else stream_digest(seed,steps)
            tokens=set()
            for suffix,arm in arms.items():
                name=f'{code}{i}{suffix}'
                if not full and not (R/f'test-{name}.json').exists():continue
                train=read(R/f'{name}.json');scored=read(R/f'test-{name}.json')
                assert train['sha']==scored['sha'] and train['sha'] not in checkpoints
                checkpoints.add(train['sha'])
                assert train['initial']==original and train['param_count']==9999168
                assert train['examples']==steps*52 and train['batch_hash']==digest and train['steps']==steps
                spec=train['args']
                assert spec['seed']==seed and scored['sampler_seed']==sampler and train['window']==96
                assert spec['mode']==('ntp' if suffix=='o' else 'ema_nce') and spec['scale']==(0 if suffix=='o' else .17)
                assert spec['depth']==(3 if code=='split' else 4) and bool(spec['bridge'])==(code=='split')
                assert spec['lr']==.000165 and spec['momentum']==.992
                assert np.isfinite(train['curves']).all()
                tokens.add(train['targets'])
                rates,generated=independent_summary(scored,rs,safe)
                if full:
                    agg=read(R/f'{summary}.json')[arm]
                    assert np.allclose(rates,[agg[key]['by_seed'][i-1] for key in ('greedy','sample')])
                if code=='split':
                    assert spec['table_frozen'] and spec['split']==suffix
                    assert read(R/f'diag-{name}.json')['has_ema']==(suffix!='o')
                runs+=1;total+=generated
            assert len(tokens)<=1
    if full:
        assert runs==21 and total==43512
        assert all(x['same']==x['n']==24 for x in read(R/'discord-check.json').values())
        assert read(R/'verified.json')['training_runs']==35
    claims.update(assets=n,runs=runs,outputs=total,unique=len(checked))
    if full:write(R/'verified-extra.json',claims)
    print('PASS',claims)
if __name__=='__main__':run('--partial' not in sys.argv)
