"""Build private, session-disjoint reply-only examples. Run only with local, permissioned data."""
import os,json,sys,re,random,collections,datetime
from pathlib import Path
import numpy as np
os.umask(0o077)
sys.path.insert(0,'weights')
from tok import BPE
tok=BPE.load('weights/tokenizer.json')
src=Path(os.environ['TINYME_MESSAGES'])
owner=os.environ['TINYME_OWNER']
partner=os.environ['TINYME_PARTNER']
if not owner or not partner or owner==partner:
    raise ValueError('Provide two distinct usernames')
Path('private').mkdir(mode=0o700, exist_ok=True)
sensitive=re.compile(r'(?i)(?:https?://|www\.|discord\.gg/|(?:\w[\w.-]*@\w+\.\w+)|<[@#:]|\b\d{5,}\b|(?:\d[().+ -]*){7}|\b(?:passw(?:or)?d|passwd|secret|auth(?:entication)? code|2fa|otp|token|bank|ssn|pin code|api.key|my address|phone number|credit card|private key|my email|sensitive)\b|[a-z0-9_-]{28,}|\x60\x60\x60)')
sessions=[];session=[];last=0;stats=collections.Counter()
for line in src.open():
    m=json.loads(line);who=m['author']['username']
    if who not in (owner,partner) or m['type'] not in [0,19]: continue
    ts=datetime.datetime.fromisoformat(m['timestamp']).timestamp()
    msg=' '.join(m['content'].split())
    if ts-last>1800 or not msg or sensitive.search(msg) or len(msg)>640:
        if session:sessions.append(session)
        session=[]
    if not msg or sensitive.search(msg) or len(msg)>640:continue
    b=who==owner
    if session and session[-1][0]==b:
        session[-1][1].append(msg)
    else:
        session.append((b,[msg]))
    last=ts
if session:sessions.append(session)
random.Random(20261215).shuffle(sessions)
def build(items,tag):
    pairs=[];seen=set()
    for turns in items:
        row=[32768+8191]
        for i,(b,msgs) in enumerate(turns):
            text=(' | ' if b else ' ').join(msgs)
            part=tok.encode(' '+text+'\n')
            prefix=tok.encode('B:' if b else 'A:')
            if b and i==0:continue
            if not b:
                row.extend(32768+t for t in (prefix+part))
            elif len(part)<=130:
                full=(tuple(row[-80:]),text)
                if full in seen:continue
                seen.add(full)
                block=[*row,*[32768+t for t in prefix],*part]
                # If this answer would be truncated, save previous targets first.
                if len(block)>257:
                    if min(row)<32768:pairs.append(row[:257])
                    row=[x|32768 for x in row[-(257-len(prefix)-len(part)):]]
                row.extend(32768+t for t in prefix)
                row.extend(part)
            else:
                if min(row)<32768:pairs.append(row[:257])
                row=[32768+8191]
        if min(row)<32768:pairs.append(row[:257])
    data=np.full((len(pairs),257),32768+8191,dtype='<u2')
    for j,p in enumerate(pairs):data[j,:len(p)]=p
    assert (data[:,1:]<32768).any(1).all()
    data.tofile('private/'+tag+'.u16')
    print(tag,'sessions',len(items),'blocks',len(data),'targets',int((data<32768).sum()))
cut=max(1,len(sessions)//10)
build(sessions[:cut],'me-val')
build(sessions[cut:],'me')
