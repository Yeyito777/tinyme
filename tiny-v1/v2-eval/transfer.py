from binding import *
m=Tiny(str(bot/'me.safetensors')).eval()
def amplify(mod,ins):
 y=ins[0].clone()
 y[:,:,64:128]*=2
 return (y,)
def test():
 totals=torch.zeros(7)
 for title,vals,stmt,q,stem in groups:
  vals=vals.split()
  opts=torch.tensor([tok.encode(' '+s)[0] for s in vals])
  idx=torch.arange(10)
  swapped=idx.roll(5)
  def context(f):
   return f'A: {f}.\nB: okay\nA: {q}\nB:'
  x=pack([context(stmt.format(s)) for s in vals])
  words=[]
  for _ in range(18):
   nxt=forward(m,x).argmax(-1)
   words.append(nxt)
   x=torch.cat((x,nxt[:,None]),1)
  hit=0
  import re
  for word,line in zip(vals,torch.stack(words,1).tolist()):
   a=tok.decode(line).split('\n')[0].split('<|endoftext|>')[0]
   hit+=bool(re.search(r'\b'+word+r'\b',a,re.I))
  alt=stmt.replace('my ',"my friend's ").replace('i ','my friend ')
  row=[hit]
  for pos in (0,1):
   x=pack([context('. '.join([stmt.format(s),alt.format(vals[j])][::1 if pos==0 else -1]))+stem for s,j in zip(vals,swapped)])
   z=forward(m,x)
   row.extend([(z[idx,opts]>z[idx,opts[swapped]]).sum().item(),(z.argmax(-1)==opts).sum().item(),(z.argmax(-1)==opts[swapped]).sum().item()])
  print(title,row)
  totals+=torch.tensor(row)
 print('total',totals.tolist())
test()
h=m.blocks[5].attn.proj.register_forward_pre_hook(amplify)
test()
h.remove()
