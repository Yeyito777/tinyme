from pathlib import Path
import torch,sys
root=Path(__file__).resolve().parents[1]
bot=root/'stage'
sys.path.insert(0,str(bot))
from network import Tiny
from tok import BPE
torch.set_num_threads(2)
torch.set_grad_enabled(False)
tok=BPE.load(bot/'tokenizer.json')
groups=[
('color','red green blue purple pink orange yellow brown black white','my favorite color is {}','what is my favorite color?',' your favorite color is'),
('pet','dog cat bird mouse frog horse snake cow turtle fish','my pet is a {}','what pet do i have?',' you have a'),
('name','Lily Ben Lucy Anna Tim Max John Alice Sam Tom','my name is {}','what is my name?',' your name is'),
('food','cake bread pizza milk coffee tea chocolate rice soup chicken','i ordered {}','what did i order?',' you ordered'),
('place','park beach store zoo playground garden library forest mall pool','i went to the {}','where did i go?',' you went to the'),
('object','boat car ball book hat box pen cup phone key','i bought a {}','what did i buy?',' you bought a')]
def pack(prompts):
 x=[[8191]+tok.encode(p) for p in prompts]
 assert len(set(map(len,x)))==1
 return torch.tensor(x)
def data(prefix,pair,items=groups):
 for title,vals,stmt,q,stem in items:
  vals=vals.split()
  opts=[tok.encode(' '+x) for x in vals];assert all(len(t)==1 for t in opts)
  opts=torch.tensor([t[0] for t in opts])
  def ask(f):return f'A: {f}.\nB: okay\nA: {q}\nB:'+(stem if prefix else '')
  if not pair: p=[ask(stmt.format(v)) for v in vals]
  else:
   alt=stmt.replace('my ','your ').replace('i ','you ')
   p=[ask((stmt.format(v)+' and '+alt.format(w)) if pair==1 else (alt.format(w)+' and '+stmt.format(v))) for v in vals for w in vals if w!=v]
  yield title,pack(p),opts
def forward(m,x):
 h=m.blocks(m.emb(x))
 return m.norm(h[:,-1])@m.emb.weight.T
def test(m,items=groups,verbose=False):
 for prefix in (False,True):
  res=[]
  for title,x,opts in data(prefix,0,items):
   z=forward(m,x)
   y=z[:,opts]
   residual=y-y.mean(0)
   rank=(z>y.diagonal()[:,None]).sum(-1)+1
   r=torch.stack([rank==1,rank<=40,y.argmax(1)==torch.arange(10),residual.argmax(1)==torch.arange(10),residual.diag(),rank],1)
   if verbose:print(title,r[:,:4].sum(0).tolist(),r[:,4].mean().item(),r[:,5].median().item())
   res.append(r)
  rr=torch.cat(res)
  print('stem',prefix,'n',len(rr),'top1,top40,choice,centered',rr[:,:4].sum(0).tolist(),'lift',round(rr[:,4].mean().item(),3),'median rank',rr[:,5].median().item())
  for pair in [1,2]:
   rates=[]
   for title,x,opts in data(prefix,pair,items):
    z=forward(m,x)[:,opts]
    matched=[(z[k,i]-z[k,j]).item() for k,(i,j) in enumerate((i,j) for i in range(10) for j in range(10) if i!=j)]
    rates.extend(matched)
   print('target position',pair,'pairwin',round(sum(v>0 for v in rates)/len(rates),3),'margin',round(sum(rates)/len(rates),3))
if __name__=='__main__':
 for checkpoint in (bot/'me.safetensors',root/'out/chat.safetensors',root/'weights/random-step0.safetensors'):
  print(checkpoint.name)
  test(Tiny(str(checkpoint)).eval(),verbose=checkpoint.name=='me.safetensors')
