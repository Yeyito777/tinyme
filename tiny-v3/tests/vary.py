"""Keep the two selected frames intact, change the English content words only."""
from pathlib import Path
import json,random,itertools,collections,re
P=Path(__file__).resolve().parents[1]
def read(path):return [json.loads(s) for s in path.read_text().splitlines()]
def vary():
    rng=random.Random(45003)
    foods='candy chips toast popcorn cheese fruit bread rice soup salad pizza pasta cake fish apple pear'.split()
    colors='blue green red black white orange yellow pink purple gray brown'.split()
    left=read(P/'sealed'/'pending.jsonl')
    right=read(P/'sealed'/'switch.jsonl')
    old={tuple(q['context']) for q in left+right}
    def getpair(group,j,source,index,subs):
        items=[]
        for r in source[2*(index-1):2*index]:
            def change(sentence):
                return re.sub(r'\b(?:'+'|'.join(subs)+r')\b',lambda m:subs[m[0]],sentence)
            items.append(dict(pair=f'{group}-{j}',group=group,family=group,context=[change(x) for x in r['context']],
                     accept=[subs[r['accept'][0]]],reject=[subs[r['reject'][0]]]))
        assert not any(tuple(item['context']) in old for item in items)
        return items
    combinations=[p for p in itertools.combinations(foods,2) if set(p) not in [{'chips','candy'},{'toast','popcorn'},{'cheese','fruit'}]]
    rng.shuffle(combinations)
    records=[]
    for j,(x,y) in enumerate(combinations[:32]):
        order=[x,y] if j%2 else [y,x]
        records.extend(getpair('snack',2*j,left,209,dict(zip(('cheese','fruit'),order))))
        source,words=(7,['candy','chips']) if j%2 else (21,['toast','popcorn'])
        records.extend(getpair('snack',2*j+1,left,source,dict(zip(words,order))))
    triples=list(itertools.permutations(colors,3))
    rng.shuffle(triples)
    recorded=0
    for w in triples:
        if any(w==tuple(re.findall(r'\b(?:'+'|'.join(colors)+r')\b',' '.join(q['context']))) for q in right if q['family']=='paint_samples'):continue
        records.extend(getpair('door',recorded,right,40,dict(zip(['purple','pink','green'],w))))
        recorded+=1
        if recorded==64:break
    assert len(records)==256 and len(set(tuple(x['context']) for x in records))==256
    assert not old.intersection(tuple(x['context']) for x in records)
    for a,b in zip(records[::2],records[1::2]):
        assert a['accept']==b['reject'] and a['reject']==b['accept'] and a['accept']!=b['accept']
        assert sum(s!=t for s,t in zip(a['context'],b['context']))==1
        for item in [a,b]:
            cx=item['context'];accept=item['accept'][0]
            if item['group']=='door':
                seq=[w for w in re.findall(r'\w+',' '.join(cx)) if w in colors]
                assert len(seq)==3 and seq[0 if 'first' in cx[-1] else -1]==accept
            else:
                seq=[w for w in re.findall(r'\w+',cx[2]) if w in foods]
                assert len(seq)==2 and seq[0 if 'first' in cx[2] else 1]==accept
    (P/'tests/vary.jsonl').write_text(''.join(json.dumps(v)+'\n' for v in records))
    print('PASS',collections.Counter(v['group'] for v in records))
if __name__=='__main__':vary()
