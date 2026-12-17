import torch
from network import Tiny
from tok import BPE
import privacy
from messaging import prompt_tokens,finished,tidy,fresh

class Brain:
    def __init__(self):
        torch.set_num_threads(2)
        self.model=Tiny('me.safetensors').eval()
        self.enc=BPE.load('tokenizer.json')
        self.blocked=privacy.load()

    def sample(self,context):
        ids=context.copy()
        generated=[]
        for _ in range(72):
            logits=self.model(torch.tensor([ids]))[0,-1]
            values,idx=logits.topk(40)
            token=idx[torch.multinomial((values/.67).softmax(0),1)].item()
            if token==self.enc.eot:break
            generated.append(token)
            ids.append(token)
            if finished(self.enc.decode(generated)):break
        return tidy(self.enc.decode(generated))

    @torch.inference_mode()
    def respond(self,history,user):
        context=prompt_tokens(self.enc,history,user)
        for _ in range(3):
            result=self.sample(context)
            if fresh(result,history) and privacy.allowed(result,self.blocked):
                return result
        return '…'
