from testmodel import *
import random,collections
import mlx.nn as nn
root=Path('../v1')
tok=t
readnet=load
def load(file):
 a=np.fromfile(root/file,dtype='<u2').reshape(-1,257)
 rows=[]
 lengths=[]
 for row in a:
  ids=(row&8191).tolist()
  for start in np.where((row[1:]<32768)&(row[:-1]>=32768))[0]+1:
   end=start
   while end<257 and row[end]<32768:end+=1
   if ids[end-1]!=10:continue
   body=ids[start:end]
   lengths.append(len(body))
   if ids[start-2:start]!=tok.encode('B:'):continue
   context=tok.decode(ids[:start])
   c=context.split('<|endoftext|>')[-1]
   if '\nA: ' in c:hist,ask=c.rsplit('\nA: ',1);hist+='\n';ask='A: '+ask
   elif c.startswith('A: '):hist='';ask=c
   else:continue
   if not ask.endswith('\nB:'):continue
   rows.append((hist,ask,body))
 print(file,'turns',len(lengths),'pct',np.percentile(lengths,[25,50,75,90,99]),'valid prompts',len(rows))
 return rows
def stats(rows):
 x=[tok.decode(b).strip() for _,_,b in rows]
 print('n',len(x),'median words',np.median([len(t.split()) for t in x]),'multimsg',round(np.mean([' | ' in t for t in x]),3),'3+ msgs',round(np.mean([t.count(' | ')>=2 for t in x]),3),'lowercase initial',round(np.mean([t[:1].islower() for t in x]),3),'top10 share',round(sum(v for k,v in collections.Counter(t.lower() for t in x).most_common(10))/len(x),3),'prompt median tokens',np.median([len(tok.encode(a)) for _,a,b in rows]))
def pairset(rows):
 rng=random.Random(712)
 data=[(h,a,b) for h,a,b in rows if 3<=len(b)<=64 and len(tok.encode(a))<=90]
 rng.shuffle(data)
 data=data[:500]
 other=sorted(range(len(data)),key=lambda i:len(tok.encode(data[i][1])))
 neg={j:other[i^1] for i,j in enumerate(other[:len(data)//2*2])}
 paired=[]
 for i,j in neg.items():
  hist,p,b=data[i];otherhist,q,_=data[j]
  if p==q:continue
  def seq(h,p):return ([tok.eot]+tok.encode(h+p)[-182:],b)
  paired.append((seq(hist,p),seq(hist,q),seq('',p),seq('',q)))
 return paired
def score(m,pairs):
 batches=[x for row in pairs for x in row]
 order=sorted(range(len(batches)),key=lambda i:sum(map(len,batches[i])))
 loss=np.zeros(len(batches))
 for k in range(0,len(order),16):
  ix=order[k:k+16]
  a=[batches[i] for i in ix]
  l=max(len(p)+len(b) for p,b in a)
  x=mx.array([p+b+[8191]*(l-len(p)-len(b)) for p,b in a])
  mask=mx.array([[False]*(len(p)-1)+[True]*len(b)+[False]*(l-len(p)-len(b)) for p,b in a])
  ce=nn.losses.cross_entropy(m(x[:,:-1]),x[:,1:])
  loss[ix]=np.array((ce*mask).sum(1)/mask.sum(1))
 losses=loss.reshape(-1,4)
 print(len(pairs),'loss true,swapped,nohist,nohist swapped',losses.mean(0).round(4),'correct prompt preferred',np.mean(losses[:,0]<losses[:,1]).round(3),'nohist',np.mean(losses[:,2]<losses[:,3]).round(3),flush=True)
rows=load('me-val.u16')
pairs=pairset(rows)
for name in sys.argv[1:]:
 print(name,flush=True)
 score(readnet(name),pairs)
