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
for ver in ['english','chat','me-67','me-134','me-200','me']:
 m.load_weights(ver+'.safetensors')
 for cat,values,question in [
 ('name','Bean Max Lily Spot Rex Luna Pip Bella Rocky Coco','A: I just got a puppy named {}.\nB: That is great!\nA: What is my puppy called?\nB:'),
 ('color','red green blue orange purple pink white black yellow brown','A: my favorite color is {}\nB: okay\nA: what was my favorite color again?\nB:'),
 ('copy','banana pizza dog coffee sun blue moon hello red bread','A: say the word {}\nB:'),
 ('pick','coffee/tea red/blue sushi/pizza beach/mountains summer/winter dogs/cats day/night books/movies apple/orange rain/snow','A: which do you prefer, {}?\nB:')]:
  outs=[]
  for val in values.split():
   prompt=question.format(val.replace('/',' or '))
   ids=[t.eot]+t.encode(prompt)
   cache=[KVCache() for _ in m.blocks]
   out=[]
   for _ in range(24):
    i=mx.argmax(m(mx.array([ids]),cache)[0,-1]).item()
    if i==t.eot or i==10:break
    out.append(i)
    ids=[i]
   outs.append(t.decode(out).strip())
  correct=sum(any(re.search(r'\b'+k+r'\b',a,re.I) for k in val.split('/')) for val,a in zip(values.split(),outs))
  print(ver,cat,correct,'distinct',len(set(outs)),flush=True)
PY
