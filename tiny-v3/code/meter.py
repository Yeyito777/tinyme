"""Conservative count of generated 5/7/5 forms. No inference about quality."""
from pathlib import Path
from collections import defaultdict,Counter
import re,json,sys,functools
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(None)
def cmu():
    table=defaultdict(set)
    for line in (ROOT/'.dict/cmudict/data/cmudict.dict').read_text().splitlines():
        parts=line.split('#')[0].split()
        if not parts:continue
        table[parts[0].split('(')[0]].add(sum(p[-1].isdigit() for p in parts[1:]))
    return table
def scan(line):
    table=cmu()
    counts={0}
    words=re.findall("[a-z]+(?:'[a-z]+)?",line.casefold().replace('’',"'"))
    if not words or re.search(r'\d|[^\x00-\x7f]',line.replace('’',"'")):return set()
    for word in words:
        counts={a+b for a in counts for b in table.get(word,())}
    return counts
def assess(text):
    lines=[x.strip() for x in text.replace('|','\n').splitlines() if x.strip()]
    if len(lines)!=3:return 'other'
    pattern=[scan(line) for line in lines]
    if not all(pattern):return 'unknown'
    if all(v=={k} for v,k in zip(pattern,(5,7,5))):return 'exact'
    if all(k in v for v,k in zip(pattern,(5,7,5))):return 'possible'
    return 'off'
def norm(t):
    return ' | '.join(re.sub(r'\s+',' ',x).strip().casefold() for x in t.replace('|','\n').splitlines() if x.strip())
@functools.lru_cache(None)
def training_text():
    all_replies=set();lines=set()
    for row in map(json.loads,(ROOT/'corpus/acts.jsonl').open()):
        t=norm(row['answer'])
        all_replies.add(t)
        if row['act']=='poem':lines.update(t.split(' | '))
    return all_replies,lines
def summary(replies):
    known,lines=training_text()
    results=Counter(assess(s) for s in replies)
    return dict(total=len(replies),three=len(replies)-results['other'],matched=results['exact'],possible=results['possible'],
                off=results['off'],unknown=results['unknown'],copied=sum(norm(s) in known for s in replies),
                recombined=sum(norm(s).count(' | ')==2 and set(norm(s).split(' | '))<=lines for s in replies))
if __name__=='__main__':
    for split in ['corpus','dev']:
        data=[row['answer'] for row in map(json.loads,(ROOT/split/'acts.jsonl').open()) if row['act']=='poem']
        print(split,summary(data))
        bad=[(s,scan(s),k) for x in data for s,k in zip(x.split(' | '),(5,7,5)) if k not in scan(s)]
        print('missed',len(bad),bad[:2])
