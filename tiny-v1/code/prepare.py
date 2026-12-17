import os,sys,hashlib,collections
from pathlib import Path
from multiprocessing import get_context
from itertools import islice
from array import array
import pyarrow.parquet as pq
sys.path.insert(0,'weights')
from tok import BPE
tok=BPE.load('weights/tokenizer.json')
e=tok.encode
def docs(name):
    if name=='stories':
        with open('data/TinyStoriesV2-GPT4-train.txt') as f:
            doc=[]
            for line in f:
                if '<|endoftext|>' in line:
                    doc.append(line.partition('<|endoftext|>')[0]); x=''.join(doc).strip()
                    if x:yield x
                    doc=[]
                else:doc.append(line)
    else:
        soda=name=='soda'
        source='train' if soda else '000_00000'
        col='dialogue' if soda else 'text'
        for batch in pq.ParquetFile('data/'+source+'.parquet').iter_batches(2048,columns=[col]):
            for x in batch.column(0).to_pylist():
                if soda:
                    if x and len(x)>=2: yield x
                elif x and 350<len(x)<8000 and x.isascii() and len(x.split())>70:yield x.strip()
def blocks(name):
    seen=set()
    chunk=[]
    for x in docs(name):
        key=hashlib.blake2s(str(x).encode(),digest_size=12).digest()
        if key in seen:continue
        seen.add(key)
        chunk.append(x)
        if len(chunk)==256:
            yield chunk;chunk=[]
    if chunk:yield chunk
def encode(chunk):
    buf=array('H')
    for item in chunk:
        if isinstance(item,list):
            buf.append(8191+32768)
            for i,msg in enumerate(item):
                a=e(('B:' if i%2 else 'A:'))
                b=e(' '+' '.join(msg.split())+'\n')
                buf.extend(z+32768 for z in a)
                buf.extend(b if i%2 else (z+32768 for z in b))
        else:
            buf.append(8191)
            buf.extend(e(item))
    return buf.tobytes()
def run(name,goal):
    size=0;nextlog=0
    with get_context('fork').Pool(7) as pool, open('data/'+name+'.bin.tmp','wb') as f:
        for buf in pool.imap(encode,blocks(name)):
            f.write(buf);size+=len(buf)//2
            if size>=nextlog: print(name,size,flush=True);nextlog+=10000000
            if size>=goal:break
    print('finished',name,size,goal,flush=True)
    os.replace(f.name,'data/'+name+'.bin')
if __name__=='__main__':
    for name,goal in [('soda',152000000),('stories',91000000),('web',61000000)]:
        if not Path('data/'+name+'.bin').exists():run(name,goal)
