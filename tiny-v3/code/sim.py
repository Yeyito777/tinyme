"""A small conversation simulator that knows the pending action and its argument.

Paired worlds share surface details wherever possible. Context contains roles A,B,
...,A. The only token-supervised part is the last answer. We never output the
clean description into the prompt.
"""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import json, re, sys
ROOT=Path(__file__).resolve().parents[1]
NAMES="""alice amy anna alex ash ben bob dan dana dave eli eric emma eva finn frank freya grace hannah harry ivy jack jane jake jay jesse jim joel john josie julia kate kay leo lily luca lucy luke mark max mia maya mike mina molly nick nina nora oliver pat paul peter rachel ravi robin rose ruby ryan sam sara sasha simon sophie theo tom toby vera will zack zoe"""
# Plain topic names for semantic roles, all human readable.
VALUES={
'color':"black white blue red orange green purple gray brown yellow pink silver gold teal navy violet coral lime indigo turquoise beige lavender maroon crimson ivory peach mint amber magenta cyan",
'pet':"cat dog turtle rabbit dinosaur shark fox frog kitten puppy horse bear mouse bee rat hamster bird owl parrot lion fish goat dolphin donkey lamb panda cow duck gecko bunny monkey tiger spider pony sheep penguin snail dragon elephant otter chicken snake pig",
'place':"school office park museum theater library store restaurant hotel zoo bakery pharmacy hospital farm river beach garden bridge lake gym forest hotel mall airport playground pool mountain cafe pier market pond church station tower garage kitchen harbor",
'food':"bread pizza pasta rice fish steak chicken potatoes cheese bacon cake icecream fruit soup salad cereal pancakes eggs candy toast fries pie coffee tea pudding tacos sushi kebabs dumplings cookies chocolate chips lasagna chicken ramen curry noodles vegetables popcorn spaghetti chicken yogurt meatballs muffins",
'fruit':"apple banana pear strawberry peach pineapple plum apricot cherry grape lemon mango blueberry kiwi lime orange coconut watermelon melon raspberry blackberry papaya fig avocado raisin grapefruit",
'drink':"water coffee tea juice milk lemonade soda cola cocoa smoothie cider espresso milkshake punch latte champagne smoothie coffee",
'game':"chess football baseball basketball soccer tennis hockey golf poker hideout minecraft tetris terraria roblox volleyball badminton sudoku fortnite darts factorio racing tag swimming pool go curling mario archery rugby cycling",
'gear':"flute guitar computer phone camera brush notebook ruler bike piano bag pen car boat plane keyboard book chair hammer table hat jacket cup ring tablet clock pillow shirt dress toy lamp ticket tent ball map mirror watch wallet robot scooter kite guitar violin trumpet drum pencil box blanket spoon suitcase backpack baseball painting key coat flower shoe shirt balloon basket truck bottle scarf skateboard",
'day':"monday tuesday wednesday thursday friday saturday sunday",
'city':"london paris boston denver toronto chicago sydney tokyo berlin rome madrid miami cairo dublin seattle portland lisbon prague vegas vienna osaka milan shanghai birmingham athens brussels barcelona panama",
'hobby':"art dancing writing music drawing piano swimming coding math reading skating painting singing running climbing knitting chess soccer programming cooking photography gardening surfing gaming tennis basketball racing cycling yoga baking",
'tag':"luna buddy comet maple amber hazel lightning bean sam max sunny cookie shadow coco rocky penny leo star sky pepper lucky moss spot joy daisy violet snow milo zelda muffin honey ghost rain rose blue ruby basil echoes fish ziggy jack spark willow scout cloud ivy bolt mint jazz iris sage panda nova toast luna pearl rocket pepper tango river moss fern ash windy mabel cherry mocha biscuit june summer atlas pixel magic mochi pepper peach ember chip socks sleepy silver gray sun cinnamon thomas blossom otto happy captain misty lucky rex echo pip storm clover midnight moon batman merlin blossom becky milky sugar",
}
VALUES['word']=' '.join(VALUES.values())+' '+'''emerald wave car cold dear now bench phone world today toad house candle word ball spoon shadow magic sky ocean sand waterfall space velvet circus puzzle bottle galaxy winter button spring envelope cliff love ring wind stone violin tomorrow sky lamp happiness sleep morning fog tiger sea sticker tree hill hummingbird candy sunrise summer oak sand night school photo book lamp river bell apple balloon word toy dream friend hello paper light pumpkin pine lemon song duck rain dew creek canyon bubble bamboo ghost drum anchor sun flower guitar stone stone tram sand bird town compass coral violet park ruby luck whisper flower frame magnet silence star bottle fire blanket bright egg stone name sleep river shoe weekend cake blue peach jacket school hay creek one two three four five six seven eight nine ten eleven twelve'''
VALUES={k:list(dict.fromkeys(v.split())) for k,v in VALUES.items()}
NAMES=NAMES.split()
# Some test vocabularies consist of novel combinations of common subwords.
DEV_NAMES="mia vera penny fiona steve eden reed april andy owen noel mika jasmine dana victor".split()
def choose(x):return rng.choice(x)
def c(s):return choose(s.split('/'))
def coin(p=.5):return rng.random()<p
def pick2(group):
 return rng.sample(VALUES[group],2)
def alt(train,dev):return c(dev if is_dev else train)
def name(n):return n.capitalize() if coin(.16) else n
def who():return rng.sample(DEV_NAMES if is_dev else NAMES,2)
def caps(x):return x[:1].upper()+x[1:] if coin(.22) else x
def tone(s):
 if coin(.23):s=c('hey /yo /ok /okay so /btw /uh /wait /so /actually /quick question /hmm /lol /dude /um ')+s
 return caps(s)+choose(['','','','','?','?','!','.',' lol',' btw',''])
def ack():return c('ok/okay/sure/got it/alright/yep/ok cool/ohh/ah i see/gotcha/okay cool/ah ok/oh really/ok i got it/ahh/sounds good')
def easy():return c('hey/yo/hello/hi/ok/haha/ohh/aha/lol/all good')
def confirm():return alt('yes/yeah/yep/ok/yes please/yeah do it/please/go ahead/give it a try/just do it/ok go/yeah try/try/go on/lets do it/yes do that/yea please/sure/yes go ahead/please do/yeah go for it/yes you can/ok go ahead/do it then/okay please/ok sure/now please', 'mhmm go/absolutely go on/yeah lets hear it/yea do that now/give it a shot/okay do that for me/just go for it/please try it/yes if you can/now then')
def unsure():return alt('are you sure?/right now?/want me to try?/i can try/should i go ahead?/you really want me to?/do you mean right now?/shall i?/should i try?/you want that now?/ready?/me?/wait really?/give it a go?/im not sure i can/now?/are you serious?/really?', 'you really mean that?/im kind of unsure/you sure about that?/take a shot at it?/let me try then?/you want me to do it now?')
def filler():
 return list(choose([('how are you','pretty good'),('you still there','yeah'),('hold on','ok'),('oh one sec','sure'),('back','wb'),('ok hi','hey'),('i need to go soon','oh okay'),('im back','welcome back'),('hey','hey'),('lol','lmao'),('give me a sec','ok'),('cool','yeah'),('hows it going','good wbu'),('sorry my internet died','no problem'),('got a minute','yeah'),('lemme think','ok'),('you free?','yeah'),('its raining here','oh wow'),('thank you','np'),('nice','yep')]))
def say(v):
 return choose([v,v,v,v,v,v,v,v,v,v,v+'!',v+' lol',v+' right?',v+' i think','pretty sure its '+v])
def frame(ctx):
 if coin(.18):ctx=filler()+ctx
 delay=coin(.24)
 if delay:ctx=ctx+[unsure(),confirm()]
 return ctx
def pair(rows):
 key=f'{block}-{num}'
 assert len(rows)==2
 for s,(ctx,ans,a,f) in enumerate(rows):
  assert len(ctx)%2==1 and ans.strip() and all(x and '\n' not in x for x in ctx)
  assert f.strip()==f and len(f.split())==1
  d={'context':ctx,'answer':ans,'act':a,'focus':f.lower(),'family':block,'pair':key,'side':s}
  output.append(d)
def ask(ask):return caps(ask)+choose(['?','?','','','?','??',' again?'])
def short_tag():
 if coin(.15):return c('mint/green/fluffy/dark/moon/little/old/fairy/blue/white/rain/star/sweet/gray/sky/fast/pine')+c('cat/bird/dog/star/light/berry/fox/rock/leaf/cake/dust/snow/drop/sun/ray')
 return choose(VALUES['tag'])
def memory():
 mode=rng.randrange(6)
 group=choose(['pet','color','food','game','hobby','fruit','drink','city','day'])
 x,y=pick2(group)
 if mode==0:
  x,y=who()
  statement=alt('my name is */you can call me */hi im */i go by */im * nice to meet you/people call me */my nickname is *','the name i use here is */my friends call me *')
  q=alt('whats my name/what am i called/what do you call me/what was my name again/remember my name/what is my name/who am i/whats my nickname','what name did i use/so whats my name on here')
 elif mode==1:
  x,y=pick2('tag')
  noun=c('dog/kitten/rabbit/turtle/puppy/cat/robot/bot/boat/fish/horse/team/character/band/game/hamster/dragon')
  statement=alt('my # is called */i named my # */i have a # named */my new # is named */meet * my #/i call my # */the name of my # is */my #s name is *','for my # i went with the name */got a # and decided to name it *').replace('#',noun)
  q=alt('whats my # called/what did i name my #/what was the name/what was it called/what is my # named/whats my #s name/do you remember the name/whats the name of my #','what name did i end up picking for my #/do you remember what i called it').replace('#',noun)
 elif mode==2:
  x,y=pick2('word')
  noun=c('word/tag/code name/label/nickname/team name/answer/choice/key/word/title/pick/word')
  statement=alt('the # is */my # is */my # for today is */remember this # */i picked * for the #/keep the # * in mind/remember */save * for later/remember the # */keep * in mind','the # to remember today is */put * down as my #').replace('#',noun)
  q=alt('what was it/what was the #/what did i ask you to remember/what did i say/what was mine/what did i tell you/which # was it again/what was i saying/what did i pick/do you remember what i said','which one did i put down again/blanking on it can you remind me').replace('#',noun)
 elif mode==3:
  x,y=pick2('day')
  statement=alt('lets meet on */im free on */we play */our game is on */i can do */lets hang out */my appointment is */i leave on *','put us down for */our plans are for *')
  q=alt('what day was it/what day did i say/when is it/what day again/when did i say/what day are we doing this','tell me which day that was/remind me of the day')
 elif mode==4:
  group=choose(['food','place','gear','city','game'])
  x,y=pick2(group)
  statement,q={'food':('i ordered */i ate */i had * for lunch','what did i eat/what food did i have/what did i say i got'),'place':('im at the */i went to the */i just got to the *','where did i go/what place did i mention/where am i'),'gear':('i bought a */i got a */i picked up a *','what did i buy/what did i get/what was it'),'city':('i flew to */i live in */im in *','which city did i mention/where did i say/where am i talking about'),'game':('i play */im playing */i love playing *','what do i play/what game was it/which game do i like')}[group]
  statement=c(statement);q=c(q)
  if is_dev:q=c('can you remind me what i mentioned/what was that thing i told you about')
 else:
  group=choose(['color','game','hobby','food','drink','fruit']);x,y=pick2(group)
  statement=alt('my favorite # is */my favourite # is */i like * best/my top # is */i really love *','when it comes to # i prefer */i would go with * as my favorite #').replace('#',group)
  q=alt('what is my favorite #/which # do i like/what did i say i like/which # was it again/what # did i mention/whats my favourite #/what do i like best','which # was my favorite one/what did i tell you i prefer').replace('#',group)
 question=ask(q);prompt=tone(statement);middle=([ack()]+(filler() if coin(.34) else [])+[question]) if coin(.82) else []
 template=frame([prompt]+middle if middle else [prompt+'. '+question])
 pair([([a.replace('*',v) for a in template],say(v),'recall',v) for v in (x,y)])
def update():
 group=choose(['word','tag','color','place','day','food','game','city','gear','drink','fruit'])
 x,y=pick2(group)
 noun={'word':'word','tag':'name','gear':'item'}.get(group,group)
 statement=alt('my # is */i picked */we agreed on */i want */i choose */the # is */put me down for */lets go with */my choice is */i said */i wrote down */the plan is */it was */remember *','the # we settled on was */keep a note that the # is *').replace('#',noun)
 correction=alt('actually make it %/wait no i meant %/i meant %/sorry typo i meant %/no sorry %/change it to %/i changed my mind lets do %/correction its %/new # is % now/scratch that i want %/i switched to %/no wait % instead/its % now/lets go with % instead/actually % not */got it wrong its %/updated it to %/its % not */use % not */no actually %/new plan: %/different idea lets do %/changed it from * to %','cross that out and put % down/oops got it backwards its %/could we do % instead/we ended up changing it to %').replace('#',noun)
 q=ask(alt('what did i end up with/what is it now/whats my #/which # now/what do i want/what did i choose/whats the new #/what is the final choice/which one are we doing now/what did i mean/what was my # again/what did i change it to/what did i pick/which one is correct','where did we land on that/what was the last version/what was the one we ended up choosing').replace('#',noun))
 if coin(.15):
  q=ask(alt('what was it before/which one did i say first/what was the old #/what did i originally say/what did i change it from','what was my initial idea/remind me of the first #').replace('#',noun));act='original'
 else:act='update'
 mid=[tone(statement),ack(),caps(correction)] if coin(.68) else [tone(statement)+'. '+correction]
 if coin(.5):mid+=[ack()]+(filler() if coin(.22) else [])+[q]
 else:mid[-1]+='. '+q
 template=frame(mid)
 pair([([a.replace('*',v).replace('%',w) for a in template],say(v if act=='original' else w),act,v if act=='original' else w) for v,w in [(x,y),(y,x)]])
def resolve():
 p,q=who()
 kind=choose(['eat','pick','bring','buy','visit','live','color','game','pet','order','team','drink','name','food','day'])
 group,verb,askfor,askwho={
 'eat':('food','ate','what did @ eat','who ate *'),
 'pick':('word','chose','what did @ choose','who chose *'),
 'bring':('fruit','brought a','what did @ bring','who brought a *'),
 'buy':('gear','bought a','what did @ buy','who bought a *'),
 'visit':('place','went to the','where did @ go','who went to the *'),
 'live':('city','lives in','where does @ live','who lives in *'),
 'color':('color','likes','what color does @ like','who likes *'),
 'game':('game','plays','what game does @ play','who plays *'),
 'pet':('pet','has a','what pet does @ have','who has a *'),
 'order':('food','ordered','what did @ order','who ordered *'),
 'team':('color','is on team','what team is @ on','who is on team *'),
 'drink':('drink','wants','what does @ want','who wants *'),
 'name':('tag','has a dog named','what is @s dog called','whose dog is called *'),
 'food':('food','got','what did @ get','who got *'),
 'day':('day','is free on','what day is @ free','who is free on *')}[kind]
 x,y=pick2(group)
 if kind!='name' and coin(.17):p,q='i',c('my brother/my mom/my dad/my sister/my friend/you')
 inverse=coin(.35)
 selected=rng.randrange(2)
 if p=='i' and 's dog' in askfor:askfor='what is the name of the dog @ has'
 whois=[p,q][selected]
 question=askwho.replace('*',[x,y][selected]) if inverse else askfor.replace('@',whois)
 if not inverse and whois in ('i','you'):
  question=question.replace('does '+whois,'do '+whois).replace('is i ','am i ').replace('is you ','are you ').replace('i has','i have').replace('you has','you have')
 def claim(s,w):
  v=verb
  if s in ('i','you'):
   first,*rest=v.split()
   first=({'has':'have','is':('am' if s=='i' else 'are')}.get(first,first.removesuffix('s')))
   v=' '.join([first]+rest)
  return s+' '+v+' '+w
 statements=[claim(p,'*'),claim(q,'%')]
 rng.shuffle(statements)
 if is_dev:question=c('can you remind me /forgot already, /any idea /wait so ')+question
 duet=[statements[0],ack(),statements[1]] if coin(.36) else [c(' and /, /. / but / while / | ').join(statements)]
 if coin(.6):duet+=[ack()]+(filler() if coin(.14) else [])+[ask(question)]
 else:duet[-1]+='. '+ask(question)
 if coin(.2):duet[0]=c('ok /remember /so /btw /listen /for later, ')+duet[0]
 template=frame(duet)
 rows=[]
 for a,b in [(x,y),(y,x)]:
  v=([p,q][[a,b].index([x,y][selected])] if inverse else [a,b][selected])
  if v=='i':v='you'
  elif v=='you':v='me'
  if v.startswith('my '):v='your '+v[3:]
  rows.append(([s.replace('*',a).replace('%',b) for s in template],say(v),'person' if inverse else 'object',v.split()[-1]))
 pair(rows)
def copy_or_pick():
 x,y=pick2(choose(['word','tag','food','game','pet','color','gear','place','fruit']))
 if coin(.5):
  quote=c('@/"@"/[@]/@/(@)/@/@/\'@\'')
  q=alt('say @/copy @/repeat @/can you say @/read this back @/the word is @ repeat it/please type @/write @/only say @/tell me the word @/say @ for me/could you repeat @/reply with @/repeat this: @/say the word @/just give me @/type this exactly @/write down @/say @ and nothing else/echo @/repeat after me: @/reply @/mention @/answer with @','read me the following @/plz say @ out loud/only want to see @/print out the word @').replace('@',quote)
  template=frame([tone(q)])
  pair([([s.replace('@',v) for s in template],v,'repeat',v) for v in (x,y)])
  return
 opts=x+c(' or / and /, / or / vs / or ')+y
 m=rng.randrange(4);ctx=tone(c('choose between #/the options are #/we have #/two choices, #/pick one: #/i have #/it is either #/we can do #').replace('#',opts))
 if m==0:qs=[f'i dont want {y}',f'i dont want {x}']
 elif m==1:qs=[f'anything but {y}',f'anything but {x}']
 else:
  template=alt('pick the @ one/just say the @/what was @/i want the @ one/choose the @ option/go with the @ one/give me the @/can we do the @/which came @/what did i say @/use the @','im going with number @/the @ one please')
  qs=[template.replace('@',i) for i in (('first','second') if not is_dev else ('one','two') if 'number' in template else ('first','second'))]
 if m<2:
  qs=[q+' '+choose(['so which one is left?','what do we do?','so whats left?']) for q in qs]
 template=frame([ctx,c('which one?/any preference?/okay/what do you want?'),'#'] if coin() else [ctx+'. #'])
 pair([([s.replace('#',q) for s in template],v,'choose',v) for q,v in zip(qs,[x,y])])
def reconsider():
 x,y=pick2('word')
 base=alt('say @/repeat @/please type @/can you write @/tell me @/can you just say @/say the word @/i want you to say @/reply with @','mind repeating @/i just want you to type @')
 if coin(.5):
  template=[tone(base.replace('@',x)),unsure()]
  pair([(template+[confirm()],x,'repeat',x),(template+[alt('no/nope/dont/never mind/nvm/actually no/forget that/forget it/dont bother/stop/i changed my mind/nah leave it/no thanks/cancel it/nah im good','changed my mind dont/skip it please/lets leave that alone')],c('alright/no worries/ok/ok never mind/okay/ok got it'),'cancel','none')])
 else:
  mid=[tone(base.replace('@','*')),unsure()]
  nextq=c('actually /wait /no /hang on /instead /scratch that, /nvm /sorry /forget that, /different word, ')+base.replace('@','%')
  template=mid+[nextq,unsure(),confirm()]
  pair([([s.replace('*',v).replace('%',w) for s in template],w,'repeat',w) for v,w in ((x,y),(y,x))])
def go(dev):
 global is_dev,block,num,rng,output
 is_dev=dev
 rng=Random(3017 if dev else 3016);output=[]
 for block,count,func in [('memory',4000,memory),('update',3000,update),('roles',4500,resolve),('copy',2500,copy_or_pick),('switch',1500,reconsider)]:
  for num in range(60 if dev else count):func()
 return output
if __name__=='__main__':
 train=go(False);dv=go(True)
 def context(x):return tuple(x['context'])
 valid={context(q) for q in dv}
 path=ROOT/'corpus/sim.jsonl'
 visited=set()
 kept=[]
 for a,b in zip(train[::2],train[1::2]):
  if a['answer']==b['answer'] or context(a)==context(b) or any(context(x) in visited or context(x) in valid for x in [a,b]):continue
  for x in (a,b):visited.add(context(x));kept.append(x)
 for path,items in [(path,kept),(ROOT/'dev/sim.jsonl',dv)]:
  with open(path,'w') as f:
   for x in items:
    print(json.dumps(x,ensure_ascii=False),file=f)
  print(path,len(items),len(set(x['focus'] for x in items)),Counter(x['act'] for x in items))
