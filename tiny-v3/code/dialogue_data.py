"""Additional data-mix control. Use lowercased SODA dialogues already present for v2."""
from data import *
import random
from collections import Counter
def main():
    rng=random.Random(78302)
    rows=readrows(BASE/'tiny-v2/data/casual.jsonl')
    packed=alloc(len(rows));n=0
    used=set();kinds=Counter()
    avoid={frame(x['context']).casefold() for name in ('pending','switch','actions','casual') for x in readrows(P/'sealed'/(name+'.jsonl'))}
    for row in rows:
        turns=list(range(3,len(row),2));rng.shuffle(turns);turns.append(1)
        for j in turns:
            ans=tok.encode(' '+row[j]+'\n')
            if len(ans)>K or len(ans)<=1 or ans[-1]!=10:continue
            lo=max(j-7,0)
            while lo<j:
                x=ids(row[lo:j])
                if len(x)<=LIM and len(x)+len(ans)<=T+1:break
                lo+=2
            if lo>=j:continue
            raw=frame(row[lo:j]).casefold()
            if raw in used or raw in avoid:continue
            put(packed,n,x,ans)
            used.add(raw);n+=1
            kinds[j-lo]+=1
            break
    assert n>=38400
    d=get(packed,slice(0,n))
    save('dialogue',d)
    print('unique exchanges',n,'context turns',kinds,'answer tokens',int(d['length'].sum()),flush=True)
if __name__=='__main__':main()
