"""Fresh chat evaluation. Scores saved elsewhere. No training or private contexts."""
from data import *
from audit import prompt,canonical
from collections import Counter
GROUPS=['hangout','care','plans','play']
KEYS=['v2','talko','talkj','bigo','bigj']
SEEDS=[45599,51407,61757]
def records():
    out=[]
    for tag in GROUPS:
        rs=readrows(P/'tests/chat'/tag/'cases.jsonl')
        assert len(rs)==32
        assert Counter(len(x['context']) for x in rs)=={1:8,3:12,5:12}
        for i,r in enumerate(rs,1):
            assert r['id']==f'{tag}-{i:02d}' and set(r)=={'id','context','rubric'}
            assert all(isinstance(z,str) and z.strip() for z in [*r['context'],r['rubric']])
            assert sum(len(t)+5 for t in r['context'])<=280
            out.append(r)
    return out
def setup(data,private=False):
    wanted=set();maxlen=0
    for r in data:
        enc,line=prompt(r)
        assert enc==ids(r['context']),r['id']
        assert line not in wanted and len(enc)<=183,r['id']
        maxlen=max(maxlen,len(enc));wanted.add(line)
    assert len(wanted)==128
    comparison=[]
    for root in ['corpus','dev']:
        comparison.extend(P/root/(k+'.jsonl') for k in ['acts','sim'])
    comparison.extend(P/'sealed'/(k+'.jsonl') for k in ['pending','switch','casual','actions'])
    for file in comparison:
        assert not any(canonical(frame(r['context'])) in wanted for r in readrows(file))
    for name in ['dialogue']+(['replay'] if private else []):
        z=load(name)
        for i,ix in enumerate(z['start']):
            assert canonical(tok.decode(z['seq'][i,1:int(ix)+1].tolist())) not in wanted
    print('PASS 128 new cases, max prompt',maxlen,'tokens',flush=True)
    return {'n':len(wanted),'longest':maxlen,'modified':0,'duplicate':0,'private_checked':private}
def model_name(tag,i):
    return 'v2' if tag=='v2' else f'{tag[:-1]}{i}{tag[-1]}'
def generate():
    from benchmark import check_freeze,checksum,getmodel,respond,V2,update_json
    check_freeze()
    for manifest in ('replication-design','replication'):
        for line in (P/'notes'/f'{manifest}.sha256').read_text().splitlines():
            h,path=line.split();assert checksum(P/path)==h,path
    rs=records()
    meta=setup(rs,True)
    inputs=[{'context':r['context']} for r in rs]
    data={}
    for tag in KEYS:
        for i,seed in enumerate(SEEDS,1):
            name=model_name(tag,i)
            reference=json.loads((P/'results'/f'test-{name}.json').read_text())['sha']
            assert reference==checksum(V2 if name=='v2' else P/'models'/(name+'.safetensors'))
            replies=respond(getmodel(name),inputs,.67,seed=seed)
            assert len(replies)==128
            data[tag+str(i)]=dict(name=name,sha=reference,seed=seed,answers=replies)
            print(tag,i,'completed',flush=True)
    update_json(P/'results'/'newchat.json',dict(meta=meta,models=data))
if __name__=='__main__':
    os.umask(0o077)
    if '--generate' in sys.argv:generate()
    else:setup(records())
