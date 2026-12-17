from pathlib import Path
import random,sys,json,os
import numpy as np
sys.path.insert(0,'../tiny-v1/weights')
from tok import BPE
tok=BPE.load('../tiny-v1/weights/tokenizer.json')
r=random.Random(1824)
def pack(key,limit):
 arr=[]
 for line in open('data/'+key+'.jsonl'):
  v=json.loads(line)
  assert len(v)%2==0
  tokens=[40959]
  for j in range(0,len(v),2):
   a,b=[' '.join(x.split()) for x in v[j:j+2]]
   if not a or not b:break
   p=[i|32768 for i in tok.encode('A: '+a+'\nB:')]
   y=tok.encode(' '+b+'\n')
   if len(tokens)+len(p)+len(y)>245: break
   tokens.extend(p+y)
  if len(tokens)>1:arr.append(tokens)
 r.shuffle(arr)
 arr=arr[:limit]
 # Pack complete dialogues, keeping 257-token windows. Never split across windows.
 rows=[];pending={}
 for a in arr:
  l=len(a)
  n=next((j for j in range(257-l,0,-1) if pending.get(j)),None)
  if n is None:row=a
  else:row=pending[n].pop()+a
  if len(row)>232:rows.append(row)
  else:pending.setdefault(len(row),[]).append(row)
 for rr in pending.values():rows.extend(rr)
 r.shuffle(rows)
 mat=np.full((len(rows),257),40959,dtype='<u2')
 for i,row in enumerate(rows):mat[i,:len(row)]=row
 print(key,len(arr),len(rows),int((mat!=40959).sum()),int((mat<32768).sum()),flush=True)
 mat.tofile('data/'+key+'.u16')
for key in sys.argv[1:]:
 pack(key,dict(skills=35000,contrast=24000,casual=24000,social=30000,refine=40000,voice=24000,deep=40000)[key])
