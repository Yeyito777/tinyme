from pathlib import Path
import random,json
r=random.Random(8027)
pick=r.choice
def c(s):return pick(s.split('/'))
voice=list(map(json.loads,open('data/voice.jsonl')))
social=list(map(json.loads,open('data/social.jsonl')))
refine=list(map(json.loads,open('data/refine.jsonl')))
terms=list(dict.fromkeys(row[-1] for row in refine if row[-1].isalpha() and len(row[-1])>2))
def w():return pick(terms)
def wcase():
 a=w()
 return a.title() if r.random()<.23 else a
def ack():return c('ok/okay/yep/nice/got it/yeah/ahh/all right/oh cool/sounds good/ok cool/interesting/i see/oh nice/oh okay')
def hi():return pick([['hi','hey'],['yo','yo'],['whats up','not much wbu'],['hello','hey'],['you there','yeah'],['hi','hi hi'],['hey','yo'],['lol','lmao'],['cool','yeah']])
seen=set()
def emit(row):
 if r.random()<.22:row=hi()+row
 if r.random()<.1:row[0]=row[0][0].upper()+row[0][1:]
 row[-2]+=pick(['','','','','?','?',' lol'])
 seen.add(tuple(row))
for _ in range(7800):
 n=wcase()
 q=c('my name is @/i go by @/hi im @/call me @/hey my names @/my name is @/hey my name is @/hello i am @/im called @/im @/i am @ nice to meet you').replace('@',n)
 a=c('whats my name/what is my name/what was my name/what do you call me/who am i/remember my name/what am i called/what did i say my name was/what name did i give you/what is my name again/whats my name again')
 b=c('whats your name/what is your name/whats ur name/what should i call you/who are you/and your name/and you/what are you called/what about you')
 me=c('tinyme/im tinyme/tinyme lol/my name is tinyme/tinyme')
 emit(pick([[q,ack(),a,n],[q,'hey '+n,a,n],[q,ack(),b,me],[q+'. '+a,n],[q+', '+b,me],[b,me,q,ack(),a,n],[q,ack(),b,me,a,n]]))
for _ in range(10000):
 a=wcase();b=wcase()
 if a.lower()==b.lower():continue
 noun=c('cat/dog/bird/car/team/horse/phone/pet/flute/school/band/file/character/plant/group/song/boat/game/account/city/flower/fish/project')
 item=c('answer/word/title/name/nickname/number/color/colour/code/choice/key/letter/symbol/word/word')
 subject=c('my friend/my sister/my brother/my dad/max/kate/sam')
 n2=c('frog/turtle/kitty/puppy/baby/doll/bear/lizard/book/album/house/server/robot/club')
 left,right,request=pick([
  ('my '+item+' is '+a,subject+' has '+b,'what was my '+item),
  ('my '+noun+' is called '+a,'my '+n2+' is called '+b,'what is my '+noun+' called'),
  ('i called my '+noun+' '+a,'i named my '+n2+' '+b,'what did i name my '+noun),
  ('i got '+a,subject+' got '+b,'what did i get'),
  ('my '+noun+' is '+a,'my '+n2+' is '+b,'what is my '+noun),
  ('i picked '+a,subject+' picked '+b,'what did i pick'),
  ('i gave '+a+' to '+subject,'i kept '+b,'what did i give '+subject),
  ('my '+item+' is '+a,'your '+item+' is '+b,'whats my '+item),
  ('i chose '+a,subject+' chose '+b,'what did i choose'),
  ('the '+noun+' says '+a,'the '+n2+' says '+b,'what does the '+noun+' say'),
  ('i wrote '+a+' on my '+noun,'i wrote '+b+' on my '+n2,'what did i write on my '+noun)])
 if r.random()<.5:left,right=right,left
 if r.random()<.5:ctx=[left+c(' and /. /, / but / while ')+right,ack()]
 else:ctx=[left,ack(),right,ack()]
 if r.random()<.15:ctx+=pick(distractors:=[['im back','hey'],['cool','yeah'],['ok','ok'],['hold on a sec','sure']])
 if r.random()<.3:ctx=ctx[:-2]+[ctx[-2]+'. '+request,a]
 else:ctx+=[request,a]
 emit(ctx)
for _ in range(7800):
 a=wcase()
 q=c('remember the word @/remember @/my word is @/dont forget @/im picking @/write down @/keep @ in mind/please remember @/i want you to remember @/i need you to remember @/i chose @/save this for later: @/my nickname is @/my teams name is @/i have a dog called @/my dogs name is @/my name is @/i went to @/i think ill go with @/my favorite one is @/i like @').replace('@',a)
 mid=pick([['anyway how are you','pretty good wbu'],['im going to the store','have fun'],['lol','lol'],['brb','ok'],['how was your day','not bad'],['one more thing','what'],['what are you doing','nothing much'],['are you there','yeah'],['ok cool','yeah'],['what about you','idk'],['thats all','alright'],['thanks','no problem'],['wanna play later','yeah sure']])
 emit([q,ack()]+mid+[c('what was it again/what did i tell you/what was the word/what did i just say/whats the name/what did i say earlier/remember what i said/what was my word/what do you remember/what did i pick/what did i say/what was that again/can you repeat it'),a])
for _ in range(6000):
 a=wcase()
 quote=pick(['"@"',"'@'",'(@)','[@]','@','@','@','@',': @']).replace('@',a)
 q=c('repeat /say /type /echo /copy /repeat exactly /can you repeat /tell me the word /send me /please say /give me /print /write /spell out /only say /just reply /respond with /what word is in here /read /repeat the word /the word is /say it back /copy this /your only response should be /write down /say this word /say this /copy that /give this back to me /please repeat the following /say this exactly /repeat what i say /type this /the word i want is /one word /write only /can you say ')+quote+pick(['','','','','',' please',' only',' back',' and nothing else',' exactly',' for me',' once',' back to me'])
 emit([q,a])
for _ in range(2200):
 a,b=r.sample(terms,2)
 emit([pick([a+' or '+b,'which is better '+a+' or '+b,'do you prefer '+a+' or '+b,'which would you pick '+a+' or '+b,'choose one: '+a+' or '+b]),pick([a,b])])
with open('data/deep.jsonl','w') as f:
 for x in sorted(seen):print(json.dumps(x),file=f)
print(len(seen))
