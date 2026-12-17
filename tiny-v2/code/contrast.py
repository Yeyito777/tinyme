"""Generate short contrastive chats. Run with python3 code/contrast.py."""
import json
import random
from collections import Counter
from pathlib import Path

rng = random.Random(701903)
pick = rng.choice
def alt(s):
    return pick(s.split('/'))

names = """alex sam jay ben mia leo zoe ivy ren max kim eli ava kai noah nina
tess cam ada jo finn omar ian maya ray liv luke amir anna ash mae ty
lena bella ryan theo emma jack riley dan drew syd priya ellie jules
sean abby dev ana will jen ruby jayden hana alexis evan chris
zoey dylan jess cal olivia cole ali natalie jamie andy grace tony
dana marie wes milo harper gwen lily eric jake ari beth rosa
nora neil erin brad lucy paul kate sara nate tom vic dave oscar
bea sofia gabe molly matt june josh emily taylor marc avery""".split()

# Each frame supplies equivalent statements, forward questions, inverse
# questions and a pool of mutually distinguishable values.
frames = [
("{n} ordered {v}/{n} got {v}/{n} went with {v}/{v} for {n}",
 "what did {n} get/what's {n}'s order/what did {n} go with",
 "who got {v}/who ordered {v}/who's {v} for",
 "pizza,tacos,sushi,ramen,fries,pasta,soup,curry,nachos,salad,noodles,wings,dumplings,toast,rice,fish,steak"),
("{n} wants {v}/{n} asked for {v}/{n} would like {v}/{v} for {n}",
 "what does {n} want/what should i grab for {n}/what's {n} having",
 "who wants {v}/who do i get {v} for/who's having {v}",
 "tea,coffee,water,coke,juice,lemonade,iced tea,hot chocolate,milk,sprite,root beer,iced coffee,green tea,apple juice"),
("{n} lives in {v}/{n}'s place is in {v}/{n} is based in {v}",
 "where does {n} live/what city is {n} in/where's {n} based",
 "who lives in {v}/who's based in {v}/which one lives in {v}",
 "london,paris,boston,la,miami,seattle,chicago,austin,rome,tokyo,denver,new york,berlin,dallas,baltimore,portland,toronto,san diego"),
("{n} is coming {v}/{n}'s coming {v}/{n} gets here {v}/{n} arrives {v}",
 "when does {n} get here/what day is {n} coming/when's {n} arriving",
 "who's coming {v}/who gets here {v}/who arrives {v}",
 "monday,tuesday,wednesday,thursday,friday,saturday,sunday"),
("{n} starts at {v}/{n}'s shift starts at {v}/{n} clocks in at {v}",
 "when does {n} start/what time does {n} clock in/when's {n}'s shift",
 "who starts at {v}/who clocks in at {v}/whose shift starts at {v}",
 "6,7,8,9,10,11,noon,2,3,4,5,7:30,8:30,9:15,10:30,4:30"),
("{n} is wearing {v}/{n}'s in {v}/{n} has {v} on",
 "what color is {n} wearing/what color is {n} in/what's {n} wearing",
 "who's wearing {v}/who's in {v}/who has {v} on",
 "red,green,blue,white,black,pink,orange,yellow,purple,brown,gray,navy,teal,gold"),
("{n} has the {v}/the {v} is with {n}/{n}'s got the {v}",
 "what does {n} have/what's {n} got/which thing is with {n}",
 "who has the {v}/who's got the {v}/who's the {v} with",
 "car,key,bag,phone,book,charger,map,ticket,cash,remote,ball,box,card,bike,truck,dog,cat,laptop,camera,food,water,umbrella"),
("{n} is bringing {v}/{n}'s bringing {v}/{n} will bring {v}/{n} is in charge of {v}",
 "what's {n} bringing/what will {n} bring/what's {n} in charge of",
 "who's bringing {v}/who's in charge of {v}/who will bring {v}",
 "ice,cups,plates,drinks,chips,cake,snacks,fruit,bread,beer,water,soda,dessert,napkins,chairs,balloons,flowers,games"),
("{n} plays {v}/{n}'s sport is {v}/{n} is on the {v} team",
 "what sport does {n} play/what does {n} play/which sport is {n} in",
 "who plays {v}/who's on the {v} team/which one plays {v}",
 "soccer,tennis,baseball,basketball,football,hockey,volleyball,golf,rugby,softball"),
("{n} is at the {v}/{n}'s at the {v}/the {v} is where {n} is",
 "where is {n}/where's {n} at/where can i find {n}",
 "who's at the {v}/who is at the {v}/which one is at the {v}",
 "park,store,beach,gym,mall,office,airport,library,station,hotel,bank,pool,cafe,bar,school,hospital,movies"),
("{n}'s dog is named {v}/{n} has a dog called {v}/{v} is {n}'s dog",
 "what's {n}'s dog called/what's the name of {n}'s dog/what did {n} name their dog",
 "whose dog is {v}/who owns {v}/who has a dog named {v}",
 "buddy,spot,lucky,max,rocky,luna,bear,pepper,coco,blue,oreo,mochi,scout,ace,ginger,daisy"),
("{n} is in room {v}/{n}'s room is {v}/room {v} is {n}'s",
 "what room is {n} in/what's {n}'s room number/which room is {n} in",
 "who's in room {v}/who has room {v}/whose room is {v}",
 ",".join(map(str,range(1,121)))),
]
ack = "ok/got it/okay/yeah/alright/ok cool/gotcha/cool/ok got it/sounds good/k"
change_ack = "ok/got it/ah ok/oh okay/ok gotcha/okay/ah got it/oh got it/alright"
def question(q):
    return alt("///so /wait /ok so /and /remind me, /") + q + alt("?/?/?// again?/ then?")

def chat(mode):
    st, forward, inverse, pool = pick(frames)
    people = rng.sample(names,2)
    values = rng.sample([x for x in pool.split(',') if x not in people],4)
    old = values[:2]
    rows = []
    def turn(a,b):
        rows.extend([a,b])
    def fact(i):
        return alt(st).format(n=people[i],v=values[i])
    def query(i,rev):
        return alt(inverse if rev else forward).format(n=people[i],v=values[i])
    def answer(i,rev):
        return people[i] if rev else values[i]
    def ask(i,rev,prefix='',short=False):
        key = answer(i,not rev)
        q = alt("and {}/what about {}/how about {}/{} though/{}").format(key) if short else query(i,rev)
        turn(prefix + (q + alt("?/?//?") if prefix else question(q)),answer(i,rev))
    def both(rev):
        i = rng.randrange(2)
        a,b = answer(i,not rev),answer(1-i,not rev)
        x,y = answer(i,rev),answer(1-i,rev)
        turn(query(i,rev) + alt("? and / and /? what about /? how about ") + b + "?",
             pick([x+" | "+y,x+" and "+y,a+" "+x+" | "+b+" "+y]))
    i = rng.randrange(2)
    rev = rng.randrange(2)
    split = rng.random()<.25
    intro = alt("/////ok so /btw /so /remember this, /just so you know /hey /")
    if split:
        turn(intro+fact(0),alt(ack))
        setup = alt("and //then /also /")+fact(1)
    else:
        setup = intro+fact(0)+alt(" and /, /, and /. / but / while / & / ")+fact(1)
    if mode in [0,1,2,3,5,7,9,11] and rng.random()<.66:
        ask(i,rev,setup+alt(". /, / - / so /.. "))
    else:
        turn(setup,alt(ack))
        if mode not in [4,6,8,10]:
            ask(i,rev)
    if mode in (2,3,5,7,11) and rng.random()<.4:
        # A quick unrelated turn before resuming the original topic.
        a,b=rng.randint(2,15),rng.randint(1,9)
        word=pick("apple orange blue tiger yellow hello house summer rain happy night paper river".split())
        q,r=pick([(f"what's {a} + {b}?",str(a+b)),
                  (f"{a} plus {b}?",str(a+b)),
                  (f"how many letters in {word}?",str(len(word))),
                  (f"what's the first letter of {word}?",word[0]),
                  (f"last letter of {word}?",word[-1])])
        turn(alt("also /quick question, /btw //random but ")+q,r)
        if mode in (2,3):
            ask(1-i,rev,alt("anyway /ok back to that, /and /"))
            ask(i,not rev)
            return rows
    if mode == 0:
        return rows
    if mode in (1,2,3):
        ask(1-i,rev,short=mode!=3)
        if mode==2:
            ask(rng.randrange(2),not rev)
    elif mode in (4,5,6,7,8,9):
        j = i if mode in (5,7) else rng.randrange(2)
        pre = alt("wait /actually /no sorry /oops /my bad /sorry /hold on /nvm /correction, /oh wait /")
        if mode in (4,5,9):
            values[j] = values[2]
            edit = pre+pick([fact(j),fact(j)+" now",fact(j)+", not "+old[j],
                             "make that "+values[j]+" for "+people[j],
                             fact(j)+" instead"])
        else:
            values[0],values[1] = values[1],values[0]
            edit = pre+pick(["swap those two","i got them backwards","other way around",
                             "flip those","they switched","i mixed them up, "+fact(j),
                             fact(j)+alt(" and /, / now and ")+fact(1-j)])
        if rng.random()<.65:
            turn(edit,alt(change_ack))
            if mode==9:
                values[j]=values[3]
                turn(alt("actually /wait sorry /one more change, /")+fact(j),alt(change_ack))
            prefix=''
        else:
            prefix=edit+alt(". /, so / - /.. ")
        k = j if rng.random()<.75 else 1-j
        direction = rev if mode in (5,7) else rng.randrange(2)
        ask(k,direction,prefix)
        if rng.random()<.62:
            ask(1-k,direction,short=rng.random()<.7)
    elif mode==10:
        both(rev)
    else:
        # Check a proposed pairing, sometimes correcting the sender.
        j = rng.randrange(2)
        k = rng.randrange(2)
        claim = alt(st).format(n=people[j],v=values[k])
        turn(alt("so /wait //just checking, /ok so ")+claim+alt(" right?/?/ yeah?/, correct?"),
             alt("yeah/yep/yeah that's right/right/yup/yes") if k==j else alt("no, /nah /nope, /no | ")+fact(j))
        ask(1-j,not rev)
    return rows

actions = [
("called","who called","who got called","who did {} call","who called {}"),
("texted","who sent the text","who got the text","who did {} text","who texted {}"),
("invited","who sent the invite","who got invited","who did {} invite","who invited {}"),
("helped","who helped out","who got help","who did {} help","who helped {}"),
("paid","who paid","who got paid","who did {} pay","who paid {}"),
("picked up","who did the pickup","who got picked up","who did {} pick up","who picked {} up"),
("beat","who won","who lost","who did {} beat","who beat {}"),
("followed","who was following","who got followed","who did {} follow","who followed {}"),
("asked out","who did the asking","who got asked out","who did {} ask out","who asked {} out"),
("taught","who was the teacher","who was the student","who did {} teach","who taught {}"),
("hired","who did the hiring","who got hired","who did {} hire","who hired {}"),
("hugged","who gave the hug","who got the hug","who did {} hug","who hugged {}"),
]
def roles():
    p = rng.sample(names,2)
    verb,agent,target,whom,who=pick(actions)
    rows=[]
    def statement():
        return p[0]+" "+verb+" "+p[1]
    def ask(i,lead="",direct=False):
        q = [agent,target][i] if direct or rng.randrange(2) else [who,whom][i].format(p[1-i])
        rows.extend([lead+question(q),p[i]])
    i=rng.randrange(2)
    first=alt("////so /btw /turns out /guess what, /")+statement()
    if rng.randrange(2):
        rows.extend([first,alt(ack)])
        ask(i)
    else:
        ask(i,first+alt(". /, /.. / - "))
    if rng.random()<.45:
        ask(1-i,direct=True)
    if rng.random()<.6:
        p.reverse()
        rows.extend([alt("oops /wait /sorry /my bad, /actually /")+pick([statement(),"it was the other way around","i got that backwards"]),alt(change_ack)])
        ask(i,direct=True)
        if rng.randrange(2):
            ask(1-i)
    return rows

def main():
    path=Path(__file__).resolve().parents[1]/'data'/'contrast.jsonl'
    seen=set()
    counts=Counter()
    with path.open('w') as out:
        while len(seen)<24000:
            mode=rng.randrange(15)
            row=chat(mode) if mode<12 else roles()
            if sum(map(len,row))+4*len(row)>245 or tuple(row[::2]) in seen:
                continue
            assert len(row)%2==0 and all(x and x==x.strip() and x==x.lower() for x in row)
            seen.add(tuple(row[::2]))
            counts[len(row)//2]+=1
            print(json.dumps(row),file=out)
    print(path,counts)
if __name__=='__main__':
    main()
