"""Blinded, per-prompt response coding. Judges read only the independent synthetic items."""
from stats import *
import random
J=P/'judging'
def mix():
    plan=read(P/'notes/plan.json')
    selection=[('v2',0),('ordinary',0),('primary',0),('labels',0),('ordinary',1),('primary',1)]
    public=[]
    sources={f'{arm}-{i}':read(R/f"test-{plan['names'][arm][i]}.json")['social'] for arm,i in selection}
    for name in ('actions','casual'):
        for idx,item in enumerate(rows(P/'sealed'/(name+'.jsonl'))):
            record={k:item[k] for k in ['context','intent','rubric'] if k in item}
            answers={code:src[name]['sample'][idx] for code,src in sources.items()}
            public.append((name,idx,record,answers))
    assert len(public)==184
    for panel in ('R','S'):
        rng=random.Random(5737 if panel=='R' else 9891)
        rng.shuffle(public)
        for idx in range(4):
            key=panel+str(idx+1)
            dest=J/key
            dest.mkdir(exist_ok=True,mode=0o700)
            outputs=[];codes=[]
            for j,(suite,n,r,ans) in enumerate(public[idx::4]):
                unique=sorted(set(ans.values()))
                rng.shuffle(unique)
                rowid=f'{j+1:02d}'
                opts={chr(65+k):value for k,value in enumerate(unique)}
                rev={v:k for k,v in opts.items()}
                codes.append(dict(row=rowid,suite=suite,pos=n,codes={k:rev[v] for k,v in ans.items()}))
                outputs.append(json.dumps(dict(row=rowid,**r,replies=opts),ensure_ascii=False,separators=(',',':')))
            assert len(codes)==46
            (dest/'items.jsonl').write_text('\n'.join(outputs)+'\n')
            write(J/f'key-{key}.json',codes)
            print(key,len(outputs),sum(len(set(r['codes'].values())) for r in codes))
def load_panel(panel):
    panel_scores=defaultdict(dict)
    for i in range(4):
        key=panel+str(i+1)
        codes=read(J/f'key-{key}.json')
        raw=(J/key/'grades.txt').read_text().strip().splitlines()
        assert len(raw)==46,(key,len(raw))
        for record,line in zip(codes,raw,strict=True):
            rowid,*marks=line.replace(':',' ').split()
            answers=record['codes']
            assert int(rowid)==int(record['row']) and len(marks)==len(set(answers.values())),(key,rowid,len(marks),len(set(answers.values())))
            assert all(re.fullmatch('[012][012]',x) for x in marks),(key,rowid)
            for k,v in answers.items():
                pos=(record['suite'],record['pos'])
                assert pos not in panel_scores[k]
                panel_scores[k][pos]=[int(x) for x in marks[ord(v)-65]]
    assert all(len(vals)==184 for vals in panel_scores.values())
    return panel_scores
def kappa(x,y):
    # Unweighted agreement. Repeated responses count once per prompt in use below.
    p=avg(x==y)
    base=sum((x==v).mean()*(y==v).mean() for v in range(3))
    return dict(agreement=p,kappa=float((p-base)/(1.-base)) if base<1 else None,n=len(x))
def evaluate():
    data=[load_panel(p) for p in ('R','S')]
    table={}
    first=data[0]
    result={}
    for suite in ('actions','casual'):
        rs=rows(P/'sealed'/(suite+'.jsonl'))
        ordered=[(suite,i) for i in range(len(rs))]
        scores={k:np.array([[p[k][idx] for idx in ordered] for p in data]) for k in first}
        codes=[x for j in range(1,5) for x in read(J/f'key-R{j}.json') if x['suite']==suite]
        judge=[]
        for rec in codes:
            seen=set()
            for name,key in rec['codes'].items():
                if key not in seen:
                    judge.append(scores[name][:,rec['pos']])
                    seen.add(key)
        t=np.array(judge)
        res={'agreement':{kind:kappa(t[:,0,j],t[:,1,j]) for j,kind in enumerate(['fit','natural'])}}
        groups=defaultdict(list)
        for i,r in enumerate(rs):groups[r['group']].append(i)
        if suite=='actions':
            pmap=defaultdict(list)
            for i,r in enumerate(rs):pmap[r['pair']].append(i)
            pi=np.array(list(pmap.values()))
            assert pi.shape==(56,2)
        for arm in ['v2','ordinary','labels','primary']:
            keys=[k for k in scores if k.startswith(arm+'-')]
            mat=np.stack([scores[k] for k in keys])
            fit=mat[:,:,:,0];nat=mat[:,:,:,1]
            res[arm]=dict(seeds=len(keys),mean=float(fit.mean()),full=float((fit==2).mean()),
              partial=float((fit==1).mean()),natural=float(nat.mean()),natural2=float((nat==2).mean()),
              meanBySeed=fit.mean((1,2)).tolist(),fullBySeed=(fit==2).mean((1,2)).tolist(),
              byGroup={g:float(fit[:,:,ix].mean()) for g,ix in groups.items()})
            if suite=='actions':
                pairfit=(fit[:,:,pi]==2).all(-1)
                res[arm]['both']=float(pairfit.mean())
                res[arm]['bothBySeed']=pairfit.mean((1,2)).tolist()
            res[arm]['naturalBySeed']=nat.mean((1,2)).tolist()
        for left,right in [('primary','ordinary'),('primary','labels'),('ordinary','v2')]:
            n=min(res[left]['seeds'],res[right]['seeds'])
            a,b=[np.stack([scores[f'{k}-{s}'] for s in range(n)]) for k in (left,right)]
            diff=a-b
            details={}
            for j,dim in enumerate(['fit','natural']):
                u=diff[:,:,:,j]
                v=u.mean((0,1))
                boot=np.random.default_rng(11).choice(v,size=(10000,len(v))).mean(1)
                if suite=='actions':
                    v=v[pi].mean(-1)
                    boot=np.random.default_rng(11).choice(v,size=(10000,len(v))).mean(1)
                details[dim]=dict(delta=float(u.mean()),win=int((u>0).sum()),loss=int((u<0).sum()),tie=int((u==0).sum()),
                      interval=np.quantile(boot,[.025,.975]).tolist(),seeds=u.mean((1,2)).tolist(),judges=u.mean((0,2)).tolist())
            res[left+'-'+right]=details
        result[suite]=res
        print(suite,{k:round(res[k]['mean'],3) for k in ['v2','ordinary','labels','primary']},res['primary-ordinary']['fit'])
        table[suite]={k:v.tolist() for k,v in scores.items()}
    write(R/'judgement.json',result)
    write(J/'details.json',table)
if __name__=='__main__':
    if sys.argv[1]=='mix':mix()
    elif sys.argv[1]=='validate':load_panel(sys.argv[2])
    else:evaluate()
