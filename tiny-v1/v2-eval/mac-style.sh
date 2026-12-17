cd ~/.local/share/tiny/v1 && ../env/bin/python - <<'PY'
import sys, json, re
from pathlib import Path
sys.path.insert(0,'..')
import mlx.core as mx
import numpy as np
from model import GPT,KVCache
from tok import BPE
cfg=json.load(open('../config.json'))
t=BPE.load('../tokenizer.json')
m=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')})
from model import sample_next
import random,collections
rows=np.fromfile("me-val.u16",dtype="<u2").reshape(-1,257)
contexts=[]
for row in rows:
 starts=np.where((row[1:]<32768)&(row[:-1]>=32768))[0]+1
 start=int(starts[-1]);end=start
 while end<257 and row[end]<32768:end+=1
 ids=(row&8191).tolist()
 if ids[end-1]!=10:continue
 ctx=ids[max(0,start-182):start]
 if ctx[0]!=8191:ctx=[8191]+ctx
 contexts.append((ctx,t.decode(ids[start:end]).strip()))
random.Random(15).shuffle(contexts)
contexts=contexts[:400]
def stats(outs):
 def words(a):return re.findall(r"\w+",a.lower())
 def frac(fn):return round(sum(bool(fn(a)) for a in outs)/len(outs),3)
 print('n',len(outs),'words median/mean',np.median([len(words(t)) for t in outs]),round(np.mean([len(words(t)) for t in outs]),1),'under3',frac(lambda a:len(words(a))<3),'multimsg',frac(lambda a:'|' in a),'lower start',frac(lambda a:a[:1].islower()),'4repeat',frac(lambda a:re.search(r'(.)\1{3}',a)),'dups',len(outs)-len(set(s.lower() for s in outs)),'ask',frac(lambda a:'?' in a),'laughter',frac(lambda a:re.search(r'lol|lma|hahah',a.lower())), 'any me/I',frac(lambda a:re.search(r"\b(i|me|my)\b",a.lower())),flush=True)
print('reference, same cap')
def cap(text):
 return '|'.join(t.decode(t.encode(' '+text)[:72]).strip().split('|')[:3])
stats([cap(b) for a,b in contexts])
print('real')
stats([b for a,b in contexts])
for ver in ['me']:
 m.load_weights(ver+'.safetensors')
 mx.random.seed(97)
 outs=[]
 for ids,target in contexts:
  cache=[KVCache() for _ in m.blocks]
  generated=[]
  for _ in range(72):
   i=sample_next(m(mx.array([ids]),cache)[:,-1,:],.67,40).item()
   if i==t.eot or i==10:break
   generated.append(i);ids=[i]
   if generated.count(124)>=3:break
  outs.append(t.decode(generated).strip())
 print(ver)
 stats(outs)
PY
