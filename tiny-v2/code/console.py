#!/usr/bin/env python3
"""Tiny-me v2. Local-only generation."""
import argparse,sys,os,readline,json
from pathlib import Path
import mlx.core as mx
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(base.parent)]
from tok import BPE
from net2 import GPT,KVCache,sample_next
import privacy
from messaging import prompt_tokens,finished,fresh,tidy

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--version',action='store_true')
    cli.add_argument('--seed',type=int)
    cli.add_argument('--temperature',type=float,default=.67)
    cli.add_argument('--complete')
    args=cli.parse_args()
    if args.version:
        print('tiny-me v2 • 9,999,168 parameters')
        return
    if not 0<=args.temperature<=5:cli.error('temperature must be between 0 and 5')
    cfg=json.loads((base.parent/'config.json').read_text())
    enc=BPE.load(base.parent/'tokenizer.json')
    net=GPT(**{k:cfg[k] for k in ('vocab','d','layers','heads','mlp','qk_norm')})
    net.load_weights(str(base/'me.safetensors'))
    blocked=privacy.load()
    if args.seed is not None:mx.random.seed(args.seed)
    def sample(ids,chat=True):
        cache=[KVCache() for _ in net.blocks]
        x=mx.array([ids])
        out=[]
        for _ in range(72 if chat else 128):
            token=sample_next(net(x,cache)[:,-1,:],args.temperature,40).item()
            if token==enc.eot:break
            out.append(token)
            if chat and finished(enc.decode(out)):break
            x=mx.array([[token]])
        text=enc.decode(out)
        return tidy(text) if chat else ''.join(c for c in text if c.isprintable() or c=='\n')
    if args.complete is not None:
        a=sample([enc.eot]+enc.encode(args.complete)[-127:],False)
        print(args.complete+(a if privacy.allowed(a,blocked) else '…'))
        return
    history=[]
    while True:
        try:
            user=input('you   ' if sys.stdin.isatty() else '').strip()
            if user in ('/quit','/exit'):return
            if user in ('/reset','/forget'):
                history.clear()
                continue
            if not user:continue
            single=user.startswith('/ask ')
            if single:user=user[5:].strip()
            h=[] if single else history
            ids=prompt_tokens(enc,h,user)
            for _ in range(3):
                text=sample(ids)
                if fresh(text,h) and privacy.allowed(text,blocked):break
            else:text='…'
            print('tiny  '+text.replace('\n','\n      '),flush=True)
            if not single:history=(history+[(user,text)])[-8:]
        except (KeyboardInterrupt,EOFError):
            if sys.stdin.isatty():print()
            return
if __name__=='__main__':main()
