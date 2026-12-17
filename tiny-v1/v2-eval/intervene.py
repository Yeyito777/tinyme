from binding import *
m=Tiny(str(bot/'me.safetensors')).eval()
def evaluate(bank):
 z=[]
 for title,x,opts in bank:
  logits=forward(m,x)
  p=logits.log_softmax(-1)[:,opts].diag()
  z.append(torch.stack([p,(logits.argmax(-1)==opts).float(),(logits.topk(40).indices==opts[:,None]).any(1).float()]))
 return torch.cat(z,1)
def hook(l,h,factor):
 def alter(mod,ins):
  y=ins[0].clone()
  y[:,-1,h*64:(h+1)*64]*=factor
  return (y,)
 return m.blocks[l].attn.proj.register_forward_pre_hook(alter)
for stem in [True,False]:
 train=list(data(stem,0,groups[::2]))
 valid=list(data(stem,0,groups[1::2]))
 base=evaluate(train)
 held=evaluate(valid)
 print('stem',stem,'base',base.mean(1).tolist(),'held',held.mean(1).tolist())
 trials=[]
 for l in range(6):
  for h in range(5):
   for f in [0,2]:
    handle=hook(l,h,f)
    train_result=evaluate(train)
    trials.append((float(train_result[0].mean()),l,h,f))
    handle.remove()
 for _,l,h,f in [max(trials),min(trials)]:
  handle=hook(l,h,f)
  print(l,h,f,'train',evaluate(train).mean(1).tolist(),'held',evaluate(valid).mean(1).tolist())
  handle.remove()
 if stem:
  print('ablation scan, sorted by train log probability',sorted(t for t in trials if t[-1]==0)[:3])
