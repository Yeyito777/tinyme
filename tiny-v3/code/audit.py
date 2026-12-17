"""Post-freeze, prior to scoring. Exact and templated overlap and rendering checks.
No free text from any earlier dialogue is saved. Exact rendered prompts include A: and B:.
"""
from data import *
import re,messaging,unicodedata
from collections import defaultdict
def canonical(text):
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())
def prompt(r):
    ctx=r['context'];hist=list(zip(ctx[::2],ctx[1::2]))
    text=messaging.prompt_tokens(tok,hist,ctx[-1])
    rendered=canonical(tok.decode(text[1:]))
    return text,rendered
def masked(text,targets):
    protected=set(targets)-{'none'}
    return tuple('*' if x in protected else x for x in re.findall(r'\w+',text.casefold()))
def sources():
    for f in [BASE/'v1/me.u16',*sorted((BASE/'v2').glob('*.u16'))]:
        raw=np.fromfile(f,dtype='<u2').reshape(-1,257)&8191
        yield f.name,(canonical(tok.decode(a.tolist()).replace('<|endoftext|>',' ')) for a in raw)
    replay=load('replay')
    yield 'replay',(canonical(tok.decode(a[1:int(j)+1+int(length)].tolist())) for a,j,length in zip(replay['seq'],replay['start'],replay['length']))
    for split in ['corpus','dev']:
        for key in ['sim','acts']:
            rows=readrows(P/split/(key+'.jsonl'))
            yield split+'/'+key,(canonical(frame(r['context'])+' '+r['answer']) for r in rows)
def dm_check():
    from privateval import trialset,examples
    pairs=trialset(examples())
    rep=load('replay')
    recent=set()
    for x,s,l in zip(rep['seq'],rep['start'],rep['length']):
        prefix=x[1:s+1].tolist();ans=x[s+1:s+1+l].tolist()
        recent.add((tuple(prefix[-32:]),tuple(ans)))
    return dict(n=len(pairs),replay32_or_shorter=sum((tuple(p[0][0][1:][-32:]),tuple(p[0][1])) in recent for p in pairs))
def run():
    from benchmark import check_freeze
    check_freeze()
    names=['pending','switch','actions','casual']
    data={name:readrows(P/'sealed'/(name+'.jsonl')) for name in names}
    for name,count in zip(names,(432,320,112,72)):assert len(data[name])==count
    keys=defaultdict(set);masked_keys=defaultdict(set)
    reports={}
    for name,rows in data.items():
        counts=[];edits=[];pairmap=defaultdict(list)
        for j,r in enumerate(rows):
            assert len(r['context'])%2 and all(t.strip() for t in r['context'])
            x,p=prompt(r)
            assert x[-2:]==[66,58];counts.append(len(x))
            if p!=canonical(frame(r['context'])):edits.append(j)
            keys[p].add((name,j))
            if 'pair' in r:pairmap[r['pair']].append(p)
            if 'accept' in r:
                assert len(r['accept'])==len(r['reject'])==1 and r['accept']!=r['reject']
                for word in r['accept']+r['reject']:
                    assert re.fullmatch(r'\w+',word) and word.casefold()==word
                masked_keys[masked(p,r['accept']+r['reject'])].add((name,j))
        assert all(len(set(x))==len(x)==2 for x in pairmap.values()),name
        reports[name]=dict(count=len(rows),max_tokens=max(counts),changed=edits)
    # A small anchored index for matching full prompts anywhere within packed rows.
    index=defaultdict(list)
    for p in keys:index[tuple(p.split()[:5])].append(p)
    short={len(x) for x in index}
    found=defaultdict(set)
    for source,blocks in sources():
        for block in blocks:
            pieces=block.split()
            for i,w in enumerate(pieces):
                if w!='a:':continue
                for k in short:
                    for candidate in index.get(tuple(pieces[i:i+k]),()):
                        if block.startswith(candidate) or ' '+candidate in block:
                            found[source].update(keys[candidate])
    for split in ['corpus','dev']:
        for key in ['sim','acts']:
            for r in readrows(P/split/(key+'.jsonl')):
                m=masked(frame(r['context']),[r['focus']])
                if m in masked_keys:found['simple_template'].update(masked_keys[m])
    found['duplicate']={ij for indices in keys.values() if len(indices)>1 for ij in indices}
    for kind,info in reports.items():
        info['flags']={source:sorted(j for k,j in flags if k==kind) for source,flags in found.items()}
        info['flagged']=sorted({*info['changed'],*(j for flags in info['flags'].values() for j in flags)})
        print(kind,info['count'],info['max_tokens'],len(info['changed']),{s:len(x) for s,x in info['flags'].items() if x})
    reports['dm']=dm_check()
    reports['corpus_hashes']={str(path.name):hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted((P/'corpus').glob('*.npz'))}
    from learn import update_json
    print('aggregate validation',reports['dm'])
    update_json(P/'results'/'audit.json',reports)
if __name__=='__main__':run()
