"""Mac MLX held-out generation. Only fictional public tests are printed."""
import os,json,re,random,sys,collections
from pathlib import Path
import mlx.core as mx
import numpy as np
from net2 import GPT,KVCache,gate,sample_next,n_params
base=Path(__file__).resolve().parent
os.chdir(base)
sys.path.insert(0,str(base.parent))
from tok import BPE
t=BPE.load('../tokenizer.json')
cfg=json.load(open('../config.json'))
def load(path):
 m=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')})
 if 'blocks.5.attn.volume.weight' in mx.load(path+'.safetensors'):gate(m)
 m.load_weights(path+'.safetensors')
 return m
def batches(m,prompts,temp,cap=48):
 outs=[None]*len(prompts)
 order=sorted(range(len(prompts)),key=lambda i:len(prompts[i]))
 for k in range(0,len(order),24):
  indices=order[k:k+24]
  ps=[prompts[i] for i in indices]
  lens=np.array(list(map(len,ps)))
  lo,hi=int(min(lens)),int(max(lens))
  tokens=np.zeros((len(ps),hi+cap),dtype=np.int32)
  for i,p in enumerate(ps):tokens[i,:len(p)]=p
  done=np.zeros(len(ps),bool)
  x=mx.array(tokens[:,:lo]);cache=[KVCache() for _ in m.blocks]
  for pos in range(lo,hi+cap):
   z=m(x,cache)[:,-1,:]
   nextid=np.array(sample_next(z,temp,40))
   tokens[:,pos]=np.where(lens<=pos,nextid,tokens[:,pos])
   done|=(lens<=pos)&((nextid==10)|(nextid==8191))
   if done.all():break
   x=mx.array(tokens[:,pos:pos+1])
  for ix,row,start in zip(indices,tokens,lens):
   outs[ix]=t.decode(row[start:start+cap].tolist()).split('\n')[0].split('<|endoftext|>')[0].strip().rstrip('\x00')
 return outs
def context(turns):
 text=''.join(('B: ' if i%2 else 'A: ')+s+'\n' for i,s in enumerate(turns))+'B:'
 return [8191]+t.encode(text)[-182:]
def run(ver,temp):
 m=load(ver);mx.random.seed(1758)
 tests=list(map(json.loads,open(os.getenv('PROBES','heldout.jsonl'))))
 prompts=[context(x['context']) for x in tests]
 answers=batches(m,prompts,temp)
 counts=collections.Counter()
 for x,a in zip(tests,answers):
  w=set(re.findall(r"\w+",a.lower()))
  x['hit']=bool(w.intersection(x['accept']) and not w.intersection(x['reject']))
  counts[x['group']]+=int(x['hit'])
  x['response']=a
 print(ver,n_params(m),temp,sum(counts.values()),dict(counts),flush=True)
 with open(os.getenv('TAG','test-')+Path(ver).name+'-'+str(temp)+'.jsonl','w') as f:
  for x in tests:print(json.dumps(x),file=f)
 if os.getenv('SHOW'):
  for g in counts:print(g,[x['response'] for x in tests if x['group']==g][:5])
 if os.getenv('STYLE'):
  raw=np.fromfile('../v1/me-val.u16',dtype='<u2').reshape(-1,257)
  random.Random(15).shuffle(idx:=list(range(len(raw))))
  pp=[]
  for n in idx[:200]:
   row=raw[n];start=int(np.where((row[1:]<32768)&(row[:-1]>=32768))[0][-1]+1)
   a=(row[:start]&8191).tolist()[-182:]
   pp.append(a if a[0]==8191 else [8191]+a)
  arr=batches(m,pp,temp,72)
  print('aggregate style',len(arr),'multi / ? / lc / repeat / words',np.mean([['|' in a,'?' in a,a[:1].islower(),bool(re.search(r'(.)\1{3}',a)),len(re.findall(r'\w+',a))] for a in arr],axis=0),flush=True)
if __name__=='__main__':
 for ver in sys.argv[1:]:run(ver,float(os.getenv('TEMP','.67')))
