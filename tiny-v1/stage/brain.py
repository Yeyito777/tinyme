import re,torch
from network import Tiny
from tok import BPE
import privacy

class Brain:
    def __init__(self):
        torch.set_num_threads(2)
        self.model=Tiny('me.safetensors').eval()
        self.enc=BPE.load('tokenizer.json')
        self.blocked=privacy.load()

    def sample(self,context):
        ids=[self.enc.eot]+self.enc.encode(context)[-182:]
        generated=[]
        for _ in range(72):
            logits=self.model(torch.tensor([ids]))[0,-1]
            values,idx=logits.topk(40)
            token=idx[torch.multinomial((values/.67).softmax(0),1)].item()
            if token==self.enc.eot:break
            generated.append(token)
            ids.append(token)
            text=self.enc.decode(generated)
            if '\n' in text or text.count('|')>=3 or '| |' in text or re.search(r'([!?.])\1{3}$',text):break
        answer=self.enc.decode(generated).split('\n')[0]
        parts=[]
        for part in answer.split('|'):
            clean=''.join(c for c in part if c.isprintable() and c!='�').strip()
            if clean and clean not in parts:parts.append(clean)
        return '\n'.join(parts[:3])

    @torch.inference_mode()
    def respond(self,history,user):
        context=''.join(f'A: {a}\nB: {b.replace(chr(10)," | ")}\n' for a,b in history)
        context+=f'A: {user}\nB:'
        for _ in range(3):
            result=self.sample(context)
            if privacy.allowed(result,self.blocked) and all(result!=b for _,b in history[-2:]):
                return result
        return '…'
