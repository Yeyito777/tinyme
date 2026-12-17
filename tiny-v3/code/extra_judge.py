"""Blinded sensitivity panel on the same 72 informal prompts. Each prompt is scored independently."""
from stats import *
from judging import kappa
import random
J=P/'judging'/'sensitivity'
def prepare():
    J.mkdir(exist_ok=True,mode=0o700)
    rs=rows(P/'sealed/casual.jsonl')
    sources=['v2','m1o','m1j','talk1o','talk1j','talk2o','talk2j','big1o','big1j']
    texts={n:read(R/f'test-{n}.json')['social']['casual']['sample'] for n in sources}
    for letter,seed in [('T',6313),('U',4729)]:
        rng=random.Random(seed);order=list(range(len(rs)));rng.shuffle(order)
        for j in range(3):
            d=letter+str(j+1)
            dest=J/d;dest.mkdir(exist_ok=True,mode=0o700)
            key=[];items=[]
            for i,pos in enumerate(order[j::3]):
                r=rs[pos]
                vals=sorted(set(z[pos] for z in texts.values()))
                rng.shuffle(vals)
                opts={chr(65+k):v for k,v in enumerate(vals)}
                row=f'{i+1:02d}'
                rec=dict(row=row,context=r['context'],rubric=r['rubric'],replies=opts)
                items.append(json.dumps(rec,ensure_ascii=False,separators=(',',':')))
                key.append(dict(row=row,idx=pos,classes={n:vals.index(z[pos]) for n,z in texts.items()}))
            write(J/f'key-{d}.json',key)
            assert len(items)==24
            (dest/'items.jsonl').write_text('\n'.join(items)+'\n')
            print(d,len(items),sum(len(set(rec['classes'].values())) for rec in key))
def panel(letter):
    cols=defaultdict(dict)
    for i in range(1,4):
        tag=letter+str(i)
        lines=(J/tag/'grades.txt').read_text().strip().splitlines()
        for line,record in zip(lines,read(J/f'key-{tag}.json'),strict=True):
            rid,*out=line.replace(':',' ').split()
            assert int(rid)==int(record['row']) and all(re.fullmatch('[012][012]',z) for z in out)
            assert len(out)==len(set(record['classes'].values())),(tag,rid)
            for name,ix in record['classes'].items():
                assert record['idx'] not in cols[name]
                cols[name][record['idx']]=[int(z) for z in out[ix]]
    return {name:np.asarray([marks[i] for i in range(72)]) for name,marks in cols.items()}
def summarize():
    p,q=panel('T'),panel('U')
    m={k:np.stack([p[k],q[k]]) for k in p}
    t={}
    for model,arr in m.items():
        rating=arr[:,:,0]
        t[model]=dict(fit=float(rating.mean()),full=float((rating==2).mean()),natural=float(arr[:,:,1].mean()))
        print(model,round(t[model]['fit'],3),round(t[model]['full'],3),round(t[model]['natural'],3))
    comparison={}
    for which,left,right in [('task',['m1j'],['m1o']),('dialogue',['talk1j','talk2j'],['talk1o','talk2o']),('long',['big1j'],['big1o'])]:
        d=np.stack([m[a]-m[b] for a,b in zip(left,right)])
        gain=d[:,:,:,0].mean((0,1));boot=np.random.default_rng(8180).choice(gain,size=(10000,len(gain))).mean(1)
        comparison[which]=dict(delta=float(gain.mean()),lo=float(np.quantile(boot,.025)),hi=float(np.quantile(boot,.975)),
                              by_seed=d[:,:,:,0].mean((1,2)).tolist(),natural=float(d[:,:,:,1].mean()))
    write(R/'sensitivity-judged.json',dict(models=t,comparisons=comparison))
    print(comparison)
def dialogue():
    models={k:[read(R/f'test-talk{i}{k}.json') for i in range(1,4)] for k in ['o','j']}
    clusters=[families(rows(P/'sealed'/(key+'.jsonl'))) for key in ['pending','switch']]
    d={}
    for tag,model in models.items():
        x=d[tag]={}
        for metric in ['greedy','sample','baseline','greedy_hit']:x[metric]=grouped(model,metric,clusters)
        x['dm']=nested_avg([r['dm'] for r in model])
        x['seconds']=sum(read(R/(r['name']+'.json'))['train_s'] for r in model)
        x['targets']=avg(read(R/(r['name']+'.json'))['targets'] for r in model)
        print(tag,x['greedy']['mean'],x['dm']['token_nll'],x['dm']['preference'])
    d['difference']=diff(models['j'],models['o'],clusters)
    write(R/'dialogue.json',d)
if __name__=='__main__':
    if sys.argv[1]=='mix':prepare()
    elif sys.argv[1]=='stats':dialogue()
    else:summarize()
