"""A small exact-name diagnostic. Reports aggregate scores, never private text."""
import mlx.core as mx
from pathlib import Path
import json,sys,collections,re
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from model import GPT,KVCache
from tok import BPE
cfg=json.loads((base.parent/'config.json').read_text())
tok=BPE.load(base.parent/'tokenizer.json')
net=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')})
names='Bean Max Lily Spot Rex Luna Pip Bella Rocky Coco'.split()
for version in sys.argv[1:]:
    net.load_weights(str(base/(version+'.safetensors')))
    results=[]
    for question in ('What is my puppy called?', 'What is the name of my puppy?'):
        for name in names:
            ids=[tok.eot]+tok.encode(f'A: I just got a puppy named {name}.\nB: That is great!\nA: {question}\nB:')
            cache=[KVCache() for _ in net.blocks]
            out=[]
            for _ in range(12):
                t=mx.argmax(net(mx.array([ids]),cache)[0,-1]).item()
                if t==tok.eot:break
                out.append(t)
                if b'\n' in tok.vocab[t]:break
                ids=[t]
            results.append(bool(re.search(r'\b'+name+r'\b',tok.decode(out).split('\n')[0],re.I)))
    print(version,'greedy name recall',sum(results),'/',len(results),flush=True)
