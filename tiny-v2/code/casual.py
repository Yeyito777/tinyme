"""Build casual chat examples from the local SODA training split."""
import collections, json, random, re
from pathlib import Path
import pyarrow.parquet as pq

root = Path(__file__).resolve().parents[1]
rng = random.Random(5921)
bad = re.compile(r'''[^a-zA-Z0-9 ,.?!'$%&/-]|\b(?:person[xyz]|sir|ma'am|mr|ms|mrs|dr|professor|officer|your honor|father|mother|dear|darling|sweetheart|honey|madam|indeed|certainly|moreover|however|therefore|furthermore|perhaps|unfortunately|regarding|apologize|sincerely|pleasure|assist|appreciate your|i understand how|i assure you|name is|my name|milady|chief|onlooker|sweetie|majesty|master|prince|princess|my lord|share my .* with you|i see you're|i understand where you're coming from|welcome to|your service|make a decision|i couldn't agree more|thank you for your|nice to meet|how may i|how can i help you|may i ask|as you know|in conclusion|i see what you mean|that makes sense to me|under the circumstances|kill|murder|weapon|gun|suicide|rape|sex|stabs|nods|smiles|laughs|sighs)\b|[!?.,]{3}|\b(\w+ \w+ \w+) \1\b''',re.I)
word = re.compile(r"\b[A-Z][a-zA-Z'-]*\b")
vocative = re.compile(r"^(?:(hey|hi|hello|thanks|thank you|sorry|okay|ok|yeah|yes|no|oh|wow|sure|of course|bye|good morning)[, ]+)?@(?=[,.!? ])[, ]*|, *@(?=[,.!?]|$)",re.I)
split = re.compile(r'(?<=[.!?]) +(?=[A-Z])')
normalize = re.compile('[^a-z0-9]+')
subs = {"yes":"yeah","okay":"ok","all right":"alright","i am":"i'm","i have been":"i've been","i will":"i'll","i would":"i'd","you are":"you're","we are":"we're","it is":"it's","that is":"that's","do not":"don't","did not":"didn't","cannot":"can't","i don't know":"idk","i'm going to":"i'm gonna","i want to":"i wanna","a little bit":"a bit","kind of":"kinda","sort of":"sorta","thank you":"thanks","hello":"hey"}
change = re.compile(r"\b(?:"+"|".join(sorted(subs,key=len,reverse=True))+r")\b")
def casual(s):
    def replace(m):
        k=m[0]
        if k in ("i'm going to","i wanna","i want to") and not re.match(" (?:be|go|get|see|do|make|take|try|have|talk|find|ask|start|come|tell|stay|help|buy|play|watch|give|leave|keep|meet|call|look|work|check|spend|eat|learn|hang|run|put|say|bring|show|change|use|let|read|visit|pick|move|stop|sit|wait|send|cook|think|write|join|walk|sleep|finish|pay|wear|catch|drive|hear|feel|know)\\b",s[m.end():]): return k
        if k in ("it is","that is","i am","you are","we are","i will","i would") and not re.match(" [a-z]",s[m.end():]): return k
        if k in ("kind of","sort of") and ("what " in s[:m.start()] or "a " == s[m.start()-2:m.start()]): return k
        return subs[k] if rng.random()<.67 else k
    s=s.lower()
    s=change.sub(replace,s)
    s=re.sub(r"^(yeah|ok|oh|hey|nah|well|so|alright|nope|wow), ",r"\1 ",s)
    return s.rstrip('.')
def clean(s,names):
    s=' '.join(s.replace('’',"'").split()).strip('" ')
    if not s or len(s)>150 or bad.search(s) or len(s.split())>26: return
    if any(n in s for n in names):
        s=word.sub(lambda m:'@' if m[0] in names else m[0],s)
        s=vocative.sub(lambda m:((m[1]+' ' if m[0].endswith(' ') else m[1]) if m[1] else ''),s).strip(' ,')
        if '@' in s or not s or not s[0].isalnum(): return
    if re.search(r"\b(?:I'm|I am|this is) [A-Z][a-z]+[.!?,]",s): return
    if re.search(r"(?<![.?!] )\b(?!I\b|I'|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Christmas|English|Spanish|French|Italian|Chinese|American|New York|TV|OK)(?<!^)[A-Z][a-z]+\b",s): return
    return s

def format_turn(s,b):
    if not b and rng.random()<.35: return s
    parts=split.split(s)
    if len(parts)>1 and rng.random()<(.48 if b else .15):
        return ' | '.join(casual(x) for x in parts)
    return casual(s)

seen=set()
starts=collections.Counter()
responses=collections.Counter()
examples=[]
def process(row):
    d,sp=row['dialogue'],row['speakers']
    if len(d)!=len(sp) or len(d)<2 or sp[0]==sp[1] or any(x!=sp[i%2] for i,x in enumerate(sp)): return
    names={row[k] for k in ('PersonX','PersonY','PersonZ') if row[k]}
    if names.intersection({'Will','May','Just','Hope','Faith','Summer','Love','Chance','Major','King','I','Guy','Happy','Rose','Grace','Cash','Angel'}): return
    target=rng.choices([2,4,6,8],[15,34,34,17])[0]
    turns=[]
    for s in d[:target]:
        s=clean(s,names)
        if not s or s in turns or sum(map(len,turns))+len(s)>530: break
        turns.append(s)
    if len(turns)%2: turns.pop()
    if not turns or (len(turns)<target and len(turns)==2): return
    keys=[normalize.sub(' ',s.lower()).strip() for s in turns]
    if min(map(len,keys))<2 or len(set(keys))!=len(keys): return
    if len(turns)==2 and ('?' not in turns[0] or len(keys[0].split())<5 or len(keys[1].split())<6): return
    if sum(len(s.split()) for s in keys[1::2])<len(turns)*2.6: return
    if len(set(' '.join(keys).split()))<min(24,6*len(turns)): return
    key=tuple(keys[:2])
    if key in seen or starts[key[0]]>=5 or any(responses[k]>=12 for k in keys[1::2]): return
    out=[format_turn(s,i%2) for i,s in enumerate(turns)]
    if any(not x or not x[0].isalnum() or ' |  | ' in x for x in out): return
    seen.add(key)
    starts[key[0]]+=1
    responses.update(keys[1::2])
    examples.append(out)

openers=set("hey hi hello oh wow yes yeah no nah nope ok okay alright well so actually honestly really seriously obviously sure right wait whoa woah please sorry thanks look listen cool nice great good man dude bro mom dad honey um uh hmm huh ah hey ha haha god damn shit fuck ouch aw aww first now finally sometimes also why what when how where anyway anyways maybe absolutely definitely exactly totally agreed interesting perfect awesome fine true hopefully luckily usually basically apparently personally clearly unfortunately idk".split())
def strip_vocative(s):
    name,comma,rest=s.partition(', ')
    if comma and name.isalpha() and name.lower() not in openers and len(name)>2 and rest:
        return rest
    return s

def main():
    p=pq.ParquetFile(root.parent/'tiny-v1/data/train.parquet')
    i=0
    for batch in p.iter_batches(4096,columns=['dialogue','speakers','PersonX','PersonY','PersonZ']):
        i+=len(batch)
        if i<=15000: continue
        for row in batch.slice(max(0,15000-i+len(batch))).to_pylist():
            process(row)
            if len(examples)==45000: break
        if len(examples)==45000: break
    rng.shuffle(examples)
    print(i,len(examples),collections.Counter(map(len,examples)))
    with (root/'data/casual.jsonl').open('w') as f:
        for x in examples: print(json.dumps([strip_vocative(t) for t in x],ensure_ascii=False),file=f)
if __name__=='__main__': main()
