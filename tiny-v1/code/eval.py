import sys
from pathlib import Path
import torch,json
from network import Tiny
sys.path.insert(0,'weights')
from tok import BPE
t=BPE.load('weights/tokenizer.json')
torch.set_num_threads(3)
m=Tiny(sys.argv[1]).eval()
@torch.inference_mode()
def sample(p,steps=55,temp=.75):
    ids=[8191]+t.encode(p)
    out=[]
    for _ in range(steps):
        z=m(torch.tensor([ids]))[0,-1]
        v,k=z.topk(35)
        a=k[torch.multinomial((v/temp).softmax(0),1)].item()
        if a==8191:break
        ids.append(a);out.append(a)
        if '\n' in t.decode(out):break
    return t.decode(out)
torch.manual_seed(12)
for p in ['Once upon a time, there was a little fox who','A: Hey, how are you?\nB:', 'A: I had a rough day.\nB:', 'A: I finally fixed it!\nB: What was wrong?\nA: The cable was backwards.\nB:', 'A: What do you like to do for fun?\nB:', 'A: I just got a puppy named Bean.\nB: That is great!\nA: What is my puppy called?\nB:']:
    print(repr(p),repr(sample(p)),flush=True)
