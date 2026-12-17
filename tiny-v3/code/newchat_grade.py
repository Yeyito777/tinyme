"""Independent repetition of everyday conversational fit with fixed case-level matching."""
from stats import *
from newchat import GROUPS,KEYS,SEEDS,records,model_name
from verify_analysis import privacy
from judging import kappa
from intervals import paired_interval
import random,os
J=P/'judging/replicate'
def evidence():
    items=records()
    data=read(R/'newchat.json')
    assert data['meta']=={'n':128,'longest':81,'modified':0,'duplicate':0,'private_checked':True}
    allow,bank=privacy()
    ans={}
    for key in KEYS:
        for i,seed in enumerate(SEEDS,1):
            name=model_name(key,i)
            code=key+str(i)
            src=data['models'][code]
            assert src['seed']==seed and src['name']==name and src['sha']==read(R/f'test-{name}.json')['sha']
            assert len(src['answers'])==128 and all(not z or allow(z,bank) for z in src['answers'])
            ans[code]=src['answers']
    return items,ans
def prepare(items,ans):
    J.mkdir(exist_ok=True)
    assert not (J/'key-C1.json').exists()
    for letter,seed in [('C',67299),('D',47273)]:
        rng=random.Random(seed)
        groups=[list(range(g*32,(g+1)*32)) for g in range(4)]
        for g in groups:rng.shuffle(g)
        seen=[]
        for j in range(8):
            tag=letter+str(j+1)
            ix=[i for g in groups for i in g[j::8]]
            rng.shuffle(ix);seen.extend(ix)
            dest=J/tag;dest.mkdir(exist_ok=True,mode=0o700)
            rows=[];key=[]
            for p,i in enumerate(ix,1):
                trip=items[i]
                vals=sorted(set(v[i] for v in ans.values()));rng.shuffle(vals)
                opts={chr(65+k):v for k,v in enumerate(vals)}
                assert 1<=len(opts)<=15
                num=f'{p:02d}'
                rows.append(dict(row=num,context=trip['context'],rubric=trip['rubric'],replies=opts))
                key.append(dict(row=num,idx=i,classes={k:vals.index(v[i]) for k,v in ans.items()}))
            write(J/f'key-{tag}.json',key)
            assert len(rows)==16
            (dest/'items.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in rows))
            print(tag,len(rows),sum(len(r['replies']) for r in rows),flush=True)
        assert sorted(seen)==list(range(128))
def decode(letter,items,ans):
    vals={k:[None]*len(items) for k in ans}
    unique={}
    for j in range(8):
        tag=letter+str(j+1)
        file=J/tag/'grades.txt'
        ids=read(J/f'key-{tag}.json')
        rows_in=rows(J/tag/'items.jsonl')
        grades=file.read_text().strip().splitlines()
        assert len(ids)==len(rows_in)==len(grades)==16,tag
        for x,record,line in zip(ids,rows_in,grades,strict=True):
            code,*scores=line.replace(':',' ').split();i=x['idx']
            assert int(code)==int(x['row'])==int(record['row']),(tag,code,x['row'])
            assert record['context']==items[i]['context'] and record['rubric']==items[i]['rubric']
            options=list(record['replies'].values())
            assert len(scores)==len(options) and all(re.fullmatch('[012][012]',s) for s in scores),(tag,code)
            for t,s in zip(options,scores):
                assert (i,t) not in unique
                unique[i,t]=[int(n) for n in s]
                assert t or s=='00',(tag,code)
            for name,u in x['classes'].items():
                assert options[u]==ans[name][i]
                assert vals[name][i] is None
                vals[name][i]=unique[i,options[u]]
    return {key:np.array([vals[key+str(i)] for i in range(1,4)],dtype=float) for key in KEYS},unique
def summary(items,ans):
    p,u=decode('C',items,ans);q,v=decode('D',items,ans)
    assert u.keys()==v.keys()
    agreement={k:kappa(np.array([u[key][i] for key in u]),np.array([v[key][i] for key in u])) for i,k in enumerate(['fit','natural'])}
    print('agreement',len(u),agreement,flush=True)
    arr={key:np.stack([p[key],q[key]]) for key in KEYS}
    metrics={'fit':lambda x:x[:,:,:,0],'natural':lambda x:x[:,:,:,1],'full':lambda x:(x[:,:,:,0]==2).astype(float)}
    dims=['v2','talko','talkj','bigo','bigj']
    values={}
    for key in dims:
        z={}
        for name,f in metrics.items():
            a=f(arr[key])
            assert a.shape==(2,3,128)
            z[name]={'mean':float(a.mean()),'seed':a.mean((0,2)).tolist(),'panel':a.mean((1,2)).tolist(),
                     'groups':{g:float(a[:,:,i*32:i*32+32].mean()) for i,g in enumerate(GROUPS)}}
        values[key]=z
        print(key,'fit, natural, full',*[round(z[k]['mean'],4) for k in metrics])
    clusters=[[(r['id'].split('-')[0],r['id']) for r in items]]
    diffs={}
    for a,b in [('talkj','talko'),('talkj','v2'),('bigj','bigo'),('bigj','v2'),('talko','v2'),('bigo','v2')]:
        z={}
        for name,f in metrics.items():
            d=f(arr[a])-f(arr[b])
            c=paired_interval([d.mean(0)],clusters)
            c.update(panels=d.mean((1,2)).tolist(),wins=int((d>0).sum()),ties=int((d==0).sum()),losses=int((d<0).sum()))
            assert abs(c['delta']-(values[a][name]['mean']-values[b][name]['mean']))<1e-9
            z[name]=c
        diffs[a+'-'+b]=z
        print(a,b,'fit',*[round(z['fit'][k],3) for k in ('delta','lo','hi')],'full',round(z['full']['delta'],3),'natural',round(z['natural']['delta'],3))
    def passes(r):
        fit=r['fit']
        return fit['delta']>=.10 and fit['directions']>=2 and fit['lo']>0 and r['full']['delta']>=.05 and r['natural']['delta']>=-.10
    gates={tag:all(passes(diffs[tag+'j-'+other]) for other in [tag+'o','v2']) for tag in ['big','talk']}
    write(R/'replication.json',dict(comparisons=diffs,models=values,decision=gates,agreement=agreement,n=128,unique=len(u)))
    print('gates',gates,flush=True)
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='mix':prepare(*evidence())
    elif sys.argv[1]=='grade':summary(*evidence())
    else:raise ValueError(sys.argv[1])
