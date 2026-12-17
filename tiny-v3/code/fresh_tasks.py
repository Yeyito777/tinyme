"""Verify the additional position and timeline checks without loading any model."""
from data import *
from intervals import families,balanced_groups
import messaging,re
SETS={'position':'fresh-choice/cases.jsonl','timeline':'fresh-time/cases.jsonl','same':'vary.jsonl'}
def get_sets():
    return {k:readrows(P/'tests'/path) for k,path in SETS.items()}
def check():
    data=get_sets()
    original=set()
    for group in ['pending','switch','actions','casual']:
        original.update(tuple(v['context']) for v in readrows(P/'sealed'/(group+'.jsonl')))
    for folder in ['corpus','dev']:
        for group in ['sim','acts']:
            original.update(tuple(v['context']) for v in readrows(P/folder/(group+'.jsonl')))
    rendered=set()
    for kind,rs in data.items():
        assert len(rs)==(128 if kind!='same' else 256)
        labels=families(rs);groups=balanced_groups(labels)
        if kind!='same':assert len(groups)==2 and all(v.shape==(8,4) for v in groups)
        counts=[]
        for row in rs:
            c=row['context']
            assert len(c)%2==1 and tuple(c) not in original
            prompt=messaging.prompt_tokens(tok,list(zip(c[::2],c[1::2])),c[-1])
            assert ids(c)==prompt and len(prompt)<=183 and tuple(prompt) not in rendered
            rendered.add(tuple(prompt));counts.append(len(prompt))
            terms=re.findall(r'\w+',' '.join(c).lower())
            assert all(terms.count(word)==1 for word in row['accept']+row['reject'])
        for a,b in zip(rs[::2],rs[1::2]):
            assert a['pair']==b['pair'] and a['accept']==b['reject'] and b['accept']==a['reject']
            assert a['context'][1::2]==b['context'][1::2]
            assert sum(x!=y for x,y in zip(a['context'],b['context'],strict=True))==1
        print(kind,len(rs),len(set(labels)),max(counts))
    assert len(rendered)==512
    return data
if __name__=='__main__':check()
