"""More diverse spelling, perspective, sentiment and individual style."""
from pathlib import Path
import random, json,re
from random import Random
r=Random(1847)
pick=r.choice
def c(s):return pick(s.split('/'))
# vocabulary is public chat and story text only
import sys
sys.path.insert(0,'../tiny-v1/weights')
from tok import BPE
t=BPE.load('../tiny-v1/weights/tokenizer.json')
from collections import Counter
vocab=Counter()
for i,line in enumerate(open('data/casual.jsonl')):
 if i>15000:break
 vocab.update(re.findall(r'\b[a-z]{3,11}\b',line.lower()))
blocked=set('the you she they there them then than but his him had has its your for and not with too how what which her why may can know that this would was all some more from have out just were sex kill die dead bitch drug rape cock fuck suicide dick murder drugs died shit naked password secret hate sorry like because might man'.split())
vocab=[w for w,n in sorted(vocab.items()) if 3<=n<=250 and w not in blocked]
def word():
 v=pick(vocab)
 if r.random()<.31:
  v=''.join(pick('bcdfghjklmnprstvwz')+pick('aeiou')+pick(['','','','s','n','t','y','l','r']) for _ in range(r.randint(1,3)))
 return v.title() if r.random()<.24 else v
def emit(a):
 if r.random()<.25:a[0]=pick(['hey ','yo ','btw ','wait ','ok ','so ','hmm ','um ','lol '])+a[0]
 if r.random()<.24:a[0]=a[0][:1].upper()+a[0][1:]
 if r.random()<.15:a=pick([['hey','yo'],['yo','whats up'],['haha','lol'],['hi','hey'],['how are you','good wbu']])+a
 k=json.dumps(a)
 if k not in seen:f.write(k+'\n');seen.add(k)
def q(t):return t+pick(['','','?','?','??',' again?'])
def ack():return c('ok/got it/alright/okay/cool/oh nice/ohh/ok cool/ah ok/nice/sounds good/okay nice/oh really/oh ok/i see/yeah/ohh cool')
def fix(x,y):
 return [c('actually i meant /no sorry its /oops i meant /no wait /i changed my mind its /make that /wait change it to /actually /typo i meant /nah its /wait use /sorry i meant /nvm its ')+y+pick(['',' instead','',' lol',', not '+x]),ack()]
def answer(v):return pick([v]*8+[v+' right?',v+' lol','you said '+v])
f=open('data/refine.jsonl','w');seen=set()
for i in range(8200):
 v=word()
 if r.random()<.17:v+=' '+word()
 x=pick([v,v,v,'"'+v+'"'," '"+v+"'",'('+v+')','['+v+']',': '+v])
 emit([c('say /type /repeat /can you say /send /repeat this /echo /write /read this back /just say /only reply with /say the word /literally just say /please repeat /can you type /respond with /copy /can u say /could you repeat /what word is this /spell /repeat after me /say this back ')+x+pick(['','','',' please','?',' and nothing else',' back',' for me',' once']),v])
for i in range(11000):
 x,y=word(),word()
 if x.lower()==y.lower():continue
 a=pick(['dog','puppy','kitten','cat','project','bot','playlist','horse','band','fish','character','hamster','team','boat','friend','city','dragon','lizard','turtle','child','brother','sister','island','game','server','stuffed animal'])
 if i%3==0:
  fact=c('my name is /call me /my nickname is /im /i go by /hey my name is ')+x
  ask=c('what is my name/who am i/what did i say my name was/what do you call me/whats my name/whats my nickname/what should you call me')
 elif i%3==1:
  a=c('word/word/word/color/answer/file name/label/password hint/code name/team name/thing/number/ticket/idea/noun/choice/nickname/favorite/name')
  fact=c('remember @/i picked @/my # is @/the # is @/i chose @/my # was @/remember the # @/i want @/write down @/i said @').replace('#',a).replace('@',x)
  ask=c('what did i say/what was my #/what was it/what was the #/what did i ask you to remember/what did i pick/which # was it/what did i choose/do you remember my #/what did i want/so what is it now/what was that #').replace('#',a)
 else:
  fact=c('i named my # @/my # is called @/i have a # called @/i got a # named @/my #s name is @/my # is named @/i just got a # named @/my # goes by @/i call my # @/my new # is @').replace('#',a).replace('@',x)
  ask=c('what is my # called/what was my #s name/what did i name it/whats the name/what did i call my #/whats my # called/what was it called/what was my # named/do you remember the name/what is the name of my #/whats its name').replace('#',a)
 ctx=[fact,ack()]
 if r.random()<.37:
  ctx+=fix(x,y);x=y
 if r.random()<.32:
  ctx+=pick([['yo','hey'],['you there','yeah'],['lol','haha'],['hows it going','pretty good | wbu'],['im back','wb'],['thanks','ofc'],['nice','yeah'],['ok','ok']])
 if r.random()<.3:ctx=ctx[:-2]+[ctx[-2]+'. '+q(ask)]
 else:ctx+=[q(ask)]
 emit(ctx+[answer(x)])
for i in range(9000):
 a,b=r.sample(vocab,2) if r.random()<.55 else (word(),word())
 if a.lower()==b.lower():continue
 first=r.random()<.5
 v=a if first else b
 if i%2==0:
  opt=a+c(' or / or / vs /, / or / and / or ')+b
  if r.random()<.45:
   qa=opt+c('? /, /. / - ')+c('pick the @ one/say the @/i choose the @ one/give me the @ one/just the @ one please/which was @').replace('@','first' if first else 'second')
   emit([q(qa),v])
  else:
   qa=c('@/pick one: @/which do you prefer @/would you rather have @/choose @/which would you pick @/should i get @/wanna do @/what do you think @/@/which one, @/do you like @ more').replace('@',opt)
   emit([q(qa),pick([v]*4+[v+' tbh',v+' for sure','probably '+v,'i like '+v+' more',v+' | you?'])])
 else:
  verb=c('bought/ordered/chose/got/picked/found/made/wanted/took/ate/brought')
  subject=c('my friend/my sister/my brother/my mom/my dad/sam/max/emma/kate/alex/jack/leo/tom/lucy/mia/zoe')
  qverb={'bought':'buy','ordered':'order','chose':'choose','got':'get','picked':'pick','found':'find','made':'make','wanted':'want','took':'take','ate':'eat','brought':'bring'}[verb]
  st=['i '+verb+' '+a,subject+' '+verb+' '+b]
  r.shuffle(st)
  qa=q('what did '+('i' if first else subject)+' '+qverb)
  intro=c(' and /. /, / but / while ').join(st)
  emit(pick([[intro,ack(),qa,v],[intro+'. '+qa,v],[st[0],ack(),st[1],ack(),qa,v]]))
print(len(seen))
