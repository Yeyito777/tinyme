"""Evaluation using the real bot sampler on offline synthetic input only."""
import sys,os,collections,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bot=root/'stage'
sys.path.insert(0,str(bot))
os.chdir(bot)
import privacy,torch,brain
b=brain.Brain()
def run(history,prompt,seed):
 torch.manual_seed(seed)
 result=b.respond(history,prompt)
 assert privacy.allowed(result,b.blocked)
 return result
openers=[
 'yo whats up', 'i finally got that job!!','my dog died today', 'my computer keeps crashing when i open minecraft, any ideas?', 'wanna play minecraft later?', 'should we get sushi or pizza?', 'what do you think about training a tiny ai to talk like me?', 'im feeling pretty bad about failing my exam', 'i locked my keys in the car again', 'do you like cats or dogs more?', 'hey are you free at 8 tonight?', 'whats your name?']
probes=[]
for cat,values,hist,q in [
 ('name','Bean Max Lily Spot Rex Luna Pip Bella Rocky Coco','I just got a puppy named {}.','What is my puppy called?'),
 ('color','red green blue orange purple pink white black yellow brown','my favorite color is {}','what was my favorite color again?'),
 ('day','Monday Tuesday Wednesday Thursday Friday Saturday Sunday','lets meet on {}','what day are we meeting?'),
 ('copy','banana pizza dog coffee sun blue moon hello red bread','','say the word {}'),
 ('choice','coffee/tea red/blue sushi/pizza beach/mountains summer/winter dogs/cats day/night books/movies apple/orange rain/snow','','which do you prefer, {}?')]:
 for val in values.split():
  h=[(hist.format(val),'okay')] if hist else []
  probes.append((cat,val,h,q.format(val.replace('/',' or '))))
for ver,m in [("v2",b.model)]:
 b.model=m
 print(ver,flush=True)
 for i,p in enumerate(openers):
  print(p, [run([],p,917+i*5+j) for j in range(3)],flush=True)
 scores=collections.Counter();n=collections.Counter()
 for i,(cat,val,h,q) in enumerate(probes):
  for rep in range(2):
   ans=run(h,q,4012+i*10+rep)
   scores[cat]+=int(any(re.search(r'\b'+t+r'\b',ans,re.I) for t in val.split('/')))
   n[cat]+=1
 print('matching',dict(scores),dict(n),flush=True)
