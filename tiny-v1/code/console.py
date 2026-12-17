#!/usr/bin/env python3
"""Tiny v1 terminal. Chat by default or continue a passage with --complete."""
from pathlib import Path
import argparse,json,sys,readline
import mlx.core as mx
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from model import GPT,KVCache,sample_next
from tok import BPE
name=Path(sys.argv[0]).name.removeprefix('tiny-')
cli=argparse.ArgumentParser()
cli.add_argument('--model',default=name if name in ('english','chat','me') else 'chat',choices=['english','chat','me'])
cli.add_argument('--seed',type=int)
cli.add_argument('--complete')
cli.add_argument('--temperature',type=float,default=None)
args=cli.parse_args()
if args.temperature is None:args.temperature=.67 if args.model=='me' else .78
cfg=json.loads((base.parent/'config.json').read_text())
tok=BPE.load(base.parent/'tokenizer.json')
net=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')})
net.load_weights(str(base/(args.model+'.safetensors')))
if args.seed is not None:mx.random.seed(args.seed)
def generate(ids,cap,dialogue):
    cache=[KVCache() for _ in net.blocks]
    new=ids[-(256-cap):]
    out=[]
    for _ in range(cap):
        logits=net(mx.array([new]),cache)[:,-1,:]
        t=sample_next(logits,args.temperature,40).item()
        if t==tok.eot:break
        new=[t];out.append(t)
        if dialogue and b'\n' in tok.vocab[t]:break
        if dialogue and args.model=='me':
            tail=tok.decode(out)
            if tail.count('|')>=3 or '| |' in tail or tail.startswith(' |'):
                break
            if len(tail)>=4 and tail[-1] in '!?.' and tail.endswith(tail[-1]*4):break
    text=tok.decode(out)
    if dialogue:
        text=text.partition('\n')[0]
        if args.model=='me':
            text=' | '.join(part.strip() for part in text.split('|') if part.strip())
    return ''.join(c for c in text if c.isprintable() or c=='\n')
def chat():
    history=[]
    while True:
        try:msg=input('you   ' if sys.stdin.isatty() else '').strip()
        except (EOFError,KeyboardInterrupt):
            if sys.stdin.isatty():print()
            return
        if msg in ('/quit','/exit'):return
        if msg=='/reset':
            history.clear()
            continue
        if not msg:continue
        current=tok.encode('A: '+msg+'\nB:')
        if len(current)>182:
            current=tok.encode('A: ...')+current[-176:]
        while history and len(current)+sum(map(len,history))>182:
            history.pop(0)
        prompt=[tok.eot]+sum(history,[])+current
        try:
            answer=generate(prompt,72,True).strip()
            if not answer:answer=generate(prompt,72,True).strip()
        except KeyboardInterrupt:
            print()
            continue
        print('tiny  '+(answer or '…').replace(' | ','\n      '),flush=True)
        history.append(current+tok.encode(' '+answer+'\n'))
if args.complete is not None:
    print(args.complete+generate([tok.eot]+tok.encode(args.complete),128,False))
else:chat()
