"""Programmatic training examples. No private text."""
from random import Random
from pathlib import Path
import json
r=Random(1234);pick=r.choice
def choose(s):return pick(s.split('/'))
def words(s):return s.split()
groups=[
('dog cat turtle rabbit fish bird frog hamster snake pony lizard gecko dragon kitten puppy parrot bunny monkey fox dinosaur','my pet is a @/i just got a @/i adopted a @ today/i have a @ at home','what animal did i get/what pet do i have/what do i have again/remember my pet/what kind of pet was it','a @/you got a @/a @ right'),
('red green yellow orange black blue white pink purple brown silver teal gray gold violet navy cyan turquoise crimson beige','my favorite color is @/i love @ the most/i like the color @/my favourite colour is @/im going with @ for the color','whats my favorite color/what color did i say/which color do i like/remember what colour i picked/what was my favourite colour','@/you said @/@ right'),
('sunday monday tuesday wednesday thursday friday saturday tomorrow tonight noon midnight 2pm 5pm 9am 8pm 7 8 9 10','lets meet @/im free @/see you @/we play @/the meeting is @/can we do @ instead','when are we meeting/when is it/when am i free/what time did i say/when are we playing/what did we agree on','@/@ right/you said @'),
('pizza tacos pasta soup chicken noodles curry sushi steak rice ice_cream bread ramen fish burgers spaghetti chocolate cake pancakes dumplings fries cookies eggs avocado_toast cereal popcorn croissants shrimp mango pie','i just ordered @/i got @ for dinner/i ate @ today/i had @ for lunch/guess who just got @','what did i get/what was the food/what food did i mention/remember what i had/what was i eating','@/you said @/@ lol'),
('park store mall pool beach library zoo airport garden forest lake playground gym museum office cafe station hospital shop bakery mountains theater market river school bank','i went to the @/im at the @/i was at the @/went to the @ today/guess who made it to the @','where did i go/where was i/what place was it/where did i say i was/where did i end up','the @/at the @/the @ right'),
('car boat bike cup chair lamp guitar book phone ball shirt keyboard camera computer microphone piano clock tablet hat flower notebook ticket ring painting plant mouse box brush game pen couch','i bought a @/i finally got a @/i just picked up a @/guess who got a new @/i have a new @','what did i buy/what did i get/remember what i bought/what was the thing i got/what do i have','a @/you got a @/a @ right'),
('minecraft chess soccer tennis baseball fortnite terraria roblox basketball volleyball golf celeste mario stardew_valley portal league hollow_knight valorant overwatch factorio tetris osu poker','im playing @/i just played @/my favorite game is @/i play a lot of @/been playing @ lately','what game did i mention/what do i play/whats the game/which game was i playing/what was i playing','@/@ right/you said @'),
('ruby python rust lua zig java go javascript c++ kotlin swift elixir typescript haskell c#','i code in @/im learning @/my favorite language is @/my project is written in @/im using @ for my game','what language did i mention/what do i code in/what am i using/what programming language was it','@/you said @/@ right'),
('london paris tokyo panama boston madrid berlin chicago dublin seattle miami toronto rome italy japan france canada mexico norway sweden argentina spain australia brazil iceland peru new_york','im going to @/i live in @/i just got back from @/i flew to @/im in @ now','where was it/what place did i mention/where did i say/what was the place called','@/you said @/@ right')]
names=words('sam max lily leo zoe ben rex luna mango lily lucky toby james frank bella milo jack rose dan anna molly oliver casper cookie peanut bean nova bear rocky pip coco pepper charlie ruby mint alex ivy mia echo ash riley penny pancake gizmo mochi blue daisy sage pumpkin jelly moon olive wendy willow snow violet fern')
things=words('cat dog puppy kitten bird hamster fish pet bunny robot frog horse turtle lizard dragon parrot rabbit snake boat server character')
vals=[s.replace('_',' ') for g,*_ in groups for s in words(g)]+names+words('hello watermelon orange purple table keyboard strawberry banana coffee tea yes no hi yo word thunder night happy sleep window love ocean internet apple amazing flower moon rock happy sad bread fire tree river planet mouse house water cake train clouds sunrise rain turtle school dragon tomorrow cheese snow hello potato toast pillow light roast tomato bagel bee cookie duck rocket star cat mother clock marble kiwi sleepy penguin popcorn dolphin')
def val():return pick(vals)
def fresh():return pick(words('sun moon blue sky dog green rain fire star red cat deep nice lemon butter air pink mint dark gold bird soft cool leaf tree')).strip()+pick(words('berry light bird storm pie flower cake stone dust cat corn fish fruit fox moon drop seed star bell water cloud leaf snow head'))
def token():return fresh() if r.random()<.25 else val()
def case(s):
 n=r.random()
 return s.title() if n<.18 else s.upper() if n<.21 else s
def style(s):
 s=s.replace('_',' ')
 return (s[0].upper()+s[1:] if r.random()<.25 else s)
def ask(s):return style(s)+pick(['?','?','?','','','??',' again?'])
def sub(s,v):return choose(s).replace('@',v)
ack='oh nice/okay/ohh/ok/yeah/oh cool/oh really/nice/actually?/oh ok/alright/oh sick/sounds good/ahh/got it/ohhh/wait really/oh wow/hell yeah/thats cool/ok cool'
distract=[['what are you up to','nothing much | you?'],['how was your day','pretty good wbu'],['lol','lmao'],['brb','ok'],['back','welcome back'],['yoo','yo'],['did you eat yet','yeah i just ate'],['im tired','same tbh'],['btw are you free','yeah why'],['lets play later','sure'],['i gotta go','ok see you']]
def recall():
 n=r.random()
 if n<.32:
  thing=pick(things)
  v=case(fresh() if r.random()<.14 else pick(names))
  f=sub('my % is called @/i named my % @/my % is named @/my %s name is @/i have a % called @/i just got a % named @/meet @ my new %/got a % named @ today',v).replace('%',thing)
  q=choose('what did i name it/what is my % called/what did i call my %/what was the name/whats my %s name/what was my % named/do you remember the name/whats their name/what is the name of my %').replace('%',thing)
  a='@/@ i think/you named it @/@ right'
 elif n<.43:
  v=case(pick(names))
  f=sub('my name is @/call me @/hey im @/im @ btw/people call me @',v)
  q=choose('whats my name/what should you call me/what am i called/who am i/what is my name')
  a='@/youre @/@ right'
 elif n<.55:
  v=case(token())
  f=sub('remember @/keep this in mind: @/dont forget the word @/the word is @/remember the word @/my word is @',v)
  q=choose('what was the word/what did i say/what did i tell you to remember/what was it/what word did i give you/which word')
  a='@/you said @/@'
 else:
  g,fs,qs,a=pick(groups)
  v=pick(words(g)).replace('_',' ')
  if v in words('sunday monday tuesday wednesday thursday friday saturday'):v=case(v)
  f=sub(fs,v);q=choose(qs)
 q=ask(q);ans=sub(a if r.random()<.55 else '@',v)
 ans+=pick(['','','','','','?',' lol','!',''])
 if r.random()<.17:return [style(f)+pick(['. ','. ',' | ', ', '])+q,ans]
 ctx=[style(f)+pick(['','','','.','!',' lol']),choose(ack)]
 if r.random()<.25:ctx+=pick(distract)
 return ctx+[q,ans]
def copy():
 v=case(token())
 if r.random()<.19:v+=' '+val()
 a=sub('say @/say @/say the word @/can you say @/repeat @/repeat after me: @/repeat this: @/type @/write @/say "@"/can you repeat @/just say @/echo @/please say @/tell me the word @/say @ back to me/only say @/reply with @/can u say @/say this: @/send me @',v)
 return [style(a)+pick(['','','','','?']),v]
def choice():
 g,*_=pick(groups)
 if r.random()<.32:a,b=r.sample(vals,2)
 else:a,b=[x.replace('_',' ') for x in r.sample(words(g),2)]
 if a==b:return choice()
 opts=a+choose(' or / or / or / vs / or / OR /, or ')+b
 q=sub('@/do you prefer @/would you rather have @/should we get @/pick one: @/which do you like more, @/what do u prefer @/would you choose @/which is better @/which do you prefer, @/pick between @/choose one @/what would you go with @/should i go with @/you like @ more/@ which one/@/which one, @/wanna do @',opts)
 v=pick([a,b])
 return [ask(q),sub('@/probably @/@ for sure/@ obviously/@ tbh/@/i like @ more/@ | wbu/id go with @/definitely @/i think @/@ lol/@ | you?/@/@',v)]
def react():
 g,fs,qs,a=pick(groups);v=pick(words(g)).replace('_',' ')
 comments=['what made you pick @','whats it like having a @','works for me','how was the @','what did you do at the @','what kind of @','wanna play together','how do you like @ so far','whats @ like']
 return [style(sub(fs,v)),choose('oh nice/wait actually/ohh/oh cool/yo/no way/oh really/oh sick')+' | '+comments[groups.index((g,fs,qs,a))].replace('@',v)+'?']
with open('data/skills.jsonl','w') as out:
 seen=set()
 for f,n in [(recall,18000),(copy,5500),(choice,8500),(react,2500)]:
  for _ in range(n):
   row=f()
   if r.random()<.13:row=pick(distract)+row
   k=json.dumps(row)
   if k not in seen:out.write(k+'\n');seen.add(k)
 print(len(seen))
