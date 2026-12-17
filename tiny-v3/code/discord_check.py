"""Compare fictional v2 greedy replies against the deployed PyTorch network offline."""
import sys,os,json,random,hashlib
from pathlib import Path
import torch
P=Path(__file__).resolve().parents[1]
STAGE=P.parent/'tiny-v2/stage'
sys.path[:0]=[str(STAGE),str(P.parent/'tiny-v1/weights')]
from network import Tiny
from tok import BPE
import messaging,privacy
from torch.nn import functional as F
def read(f):return json.loads(f.read_text())
def rows(f):return [json.loads(line) for line in f.read_text().splitlines()]
@torch.inference_mode()
def main():
    torch.set_num_threads(2)
    tok=BPE.load(P.parent/'tiny-v1/weights/tokenizer.json')
    frozen=read(P/'results/test-v2.json')
    assert hashlib.sha256((STAGE/'me.safetensors').read_bytes()).hexdigest()==frozen['sha']
    m=Tiny(str(STAGE/'me.safetensors')).eval();index=privacy.load()
    assert sum(x.numel() for x in m.parameters())==9999168
    def reply(context):
        pairs=list(zip(context[::2],context[1::2]))
        ps=messaging.prompt_tokens(tok,pairs,context[-1]);out=[]
        for _ in range(72):
            xs=torch.tensor([ps+out])
            z=m.norm(m.blocks(m.emb(xs))[:,-1])
            t=int(F.linear(z,m.emb.weight).argmax())
            if t==8191:break
            out.append(t)
            if messaging.finished(tok.decode(out)):break
        y=messaging.tidy(tok.decode(out))
        return y if privacy.allowed(y,index) else ''
    report={}
    rng=random.Random(99503)
    for key in ['pending','switch','actions','casual']:
        items=rows(P/'sealed'/(key+'.jsonl'))
        maca=frozen['cases'][key]['greedy']['reply'] if key in frozen['cases'] else frozen['social'][key]['greedy']
        selected=rng.sample(range(len(items)),24)
        ok=sum(reply(items[j]['context'])==maca[j] for j in selected)
        print(key,ok,'/',len(selected),flush=True)
        report[key]=dict(same=ok,n=len(selected))
    (P/'results/discord-check.json').write_text(json.dumps(report))
if __name__=='__main__':os.umask(0o077);main()
