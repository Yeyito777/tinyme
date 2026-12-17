"""Build the sealed paired continuation set with Python 3 and no dependencies.

Score each reply by case-insensitive whole-word membership: require any accept
and no reject. For a paired hit require both replies to pass independently.
"""
from collections import Counter, defaultdict
from pathlib import Path
import json
import random
import re

cases = []

# Three lexical trials per situation. The two members of a trial share every
# choice except <left|right> and the linked x/y slots. Square brackets change
# the question's target across trials, never between members. The key gives
# the answer on the left side with the first target. a/b stay in place, x/y
# trade places. A tilde gives three phrasings, one per trial.
def case(key, chat, words=None, props=None):
    cases.append((group, key, chat, words, props))

names = """Nina Max Leo Zoe Sam Ivy Kim Ted Mia Rob Ava Ben
Lily Jack Eli Ruth Jake Ella Luke Tess Rose Nick Nora Finn
Amy Tom Jay Beth Kate Dean Gus Lisa Alex Erin Theo Grace
Lola Hugo Kai Jade Josh Ruby Sara Paul Emma Hank Joe Anna
Noah Lucy Omar June Ryan Clara Gina Drew Eric Leah Pete Molly
Seth Alice Cody Pam Henry Meg Ian Eva Carl Joy Dave Maya""".split()
def casts(rng):
    batch = names.copy()
    while True:
        rng.shuffle(batch)
        yield from zip(batch[::2], batch[1::2])

group = "followthrough"
case("x", "hey can you tell me who should get the tip? {x} drove the delivery van, {y} just took the order. tip goes to the driver / are you sure you want me to pick? / yeah go ahead~yep, give me the name~sure, who?")
case("a", "i need a name for my @. my picks are {a} and {b}. can you say the <first|second> one back to me? / um, you sure? / yep~go for it~yeah please",
     "pepper bean comet rocket honey cookie", "kitten|boat|puppy")
case("y", "quick quiz. {x} has the keys, {y} has the tickets / got it / name the one with the [tickets|keys], just the name / i might get it wrong / that's fine, try~ok just try~go on then")
case("b", "can you put these in <reverse|the same> order and only send me the first word of the result? {a} {b} / that sounds a little tricky / give it a shot~go on~you can do it",
     "rain snow drums guitar peach apple")
case("x", "help me pick a color for the @. i like {x} best but everyone else likes {y}. go with [my pick|the crowd's pick] / maybe you should decide / nah, you tell me~come on, pick one~it's fine, go ahead",
     "blue pink green black purple red", "poster|van|rug")
case("b", "my @ goes by {a} at home and {b} at work. say their <work|home> name for me / wouldn't that be weird? / nah, do it~it's ok, go on~just this once",
     None, "cousin|friend|partner")
case("y", "pick a snack for me? / depends what you've got / there's {x} and {y}. get me the [second|first] one. just say which / i dunno, are you sure? / yeah~yep go on~sure am",
     "popcorn toast cheese fruit chips candy")
case("a", "i have a silly request. when i say go, type the word next to the <star|heart> / ok / star means {a}, heart means {b} / do we really have to? / go~haha yeah, go~please. go",
     "frog duck ring bell sun moon")
case("x", "{x} is only free friday and {y} is only free sunday. can you tell me who to invite for [friday|sunday]? / i don't wanna leave anyone out / that's ok, just one name~no worries, go ahead~it's fine, pick")
case("b", "will you read the <bottom|top> label out loud? / what do they say? / top says {a} and bottom says {b} / i'm not great at this / try anyway~go ahead and try~ok give it a go",
     "salt sugar forks knives tea coffee")
case("y", "i'm doing a sound check. [say {y} instead of {x}|skip {y} and say {x}] when i ask if you're there / uh, seriously? / yeah. you there?~yep, are you there?~hey, you there?",
     "hello bingo ready testing echo signal")
case("a", "who should i put on the @? pick the person who <won|lost> / who's playing? / {a} beat {b} / are you sure i should choose? / yeah go on~yep, name one~sure, go ahead",
     None, "cover|poster|front page")

group = "corrections"
case("x", "i thought {y} was bringing the cake and {x} the drinks / sounds good / wait i got those backwards / thanks for the heads up / who's bringing the [cake|drinks]?~who's on [cake|drinks] duty now?~so who's got the [cake|drinks]?")
case("b", "i put {a} on the guest list and left {b} off / ok / wait, <switch those names|keep those names as is>. the party moved to saturday / got it / who's on the list?~who's coming then?~which name stays on there?")
case("y", "we're meeting at the {x} / what time? / six. sorry, i meant the {y}, not the {x} / six works / where are we meeting?~what's the meeting spot again?~remind me where to go?",
     "park library cafe mall station beach")
case("a", "i wrote down {a} for monday and {b} for tuesday / right / small fix, we're only doing one meal now. keep <monday's|tuesday's> dish for both days / easy / what are we eating on tuesday?~what's for dinner monday?~which dish did we keep?",
     "pizza pasta soup chicken rice fish")
case("y", "the walls in my room are {x} and the door is {y} / nice / scratch that, the colors go the other way round / ah ok / what color did i say the [walls were|door was]?~so the [walls are|door is] what color?~remind me of the [wall|door] color?",
     "white red yellow blue pink green")
case("b", "the @ was supposed to go to {a}, then {b} / yep / change of plan. skip the <first|second> person entirely / ok / who gets it now?~so who do i hand it to?~who's left to give it to?",
     None, "parcel|camera|trophy")
case("x", "i think the password in the game was {y} / did it work? / nope. {x} worked. i must've mixed it up with the other game / glad you got in / what word [worked|failed]?~which password [got me in|didn't work]?~what did i try [last|first]?",
     "dragon castle magic wizard tiger monkey")
case("a", "the old schedule has {a} opening the shop and {b} closing / what's changed? / now the <opener|closer> does both shifts / long day / who's closing now?~who opens now?~who's working all day?")
case("x", "put the {x} on the left and the {y} on the right / ok / my bad, i was facing the wrong way. swap left and right / done / what's on the [right|left] now?~what ended up on the [right|left]?~which thing goes on the [right|left]?",
     "lamp clock desk bed chair sofa")
case("b", "the bus goes to the {a} then the {b} / gotcha / sorry, i read the <route backwards|time wrong>. it leaves at noon / ok / which stop comes first?~where does it go first?~what's the first stop?",
     "airport museum zoo stadium school hospital")
case("y", "my @'s name is {x} / cute / autocorrect! it's {y}. {x} was my old one / oh haha / what's my [current|old] @ called?~which name is for my [new|previous] @?~remind me of my [new|old] @'s name?",
     "lucky rusty spot dash shadow storm", "dog|horse|cat")
case("a", "i booked {a} for the morning and {b} for the afternoon / all set? / no, one cancellation. the <afternoon|morning> appointment fell through / that's a shame / who's still coming?~who do i still have booked?~so who didn't cancel?")

group = "ownership"
case("x", "i borrowed a @ from {x} and lent my own to {y} / how come? / long story / fair enough / whose @ did i borrow?~whose @ did i get?~who lent me their @?",
     None, "bike|coat|guitar")
case("b", "{a} owns the red @ and {b} owns the blue one / ok / i found the <blue|red> one outside / good thing you saw it / who should i return it to?~who owns the one outside?~whose did i find?",
     None, "bag|hat|phone")
case("y", "the {x} belongs to my mom. the {y} belongs to my dad / lucky them / which one's my [dad's|mom's]?~what does my [father|mother] own?~what belongs to my [dad|mom]?",
     "truck car piano guitar cabin boat")
case("a", "we're splitting the stuff in the garage. {a} gets the tools, {b} gets the boxes / sure / found another <hammer|box> / oh nice / who gets that?~who do i give it to?~whose pile does that go in?")
case("x", "{y} is looking after {x}'s @ this week / that's nice / yeah, just till the weekend / cool / who [owns|is looking after] the @?~who's the [owner|sitter]?~give me the [owner's|sitter's] name?",
     None, "dog|cat|rabbit")
case("b", "i share a room with my sister. my side has the {a}, hers has the {b} / cozy / i'm putting a poster on <her|my> side / fun / what's on the same side as the poster?~what's already on that side?~which thing is on the side i picked?",
     "mirror shelf plant lamp desk window")
case("y", "{y} and {x} are our two bands. the first one is mine and the other one's my friend's / sweet / which band is [mine|my friend's]?~what's [my|my friend's] band called?~which band belongs to [me|my friend]?",
     "thunder frost rocket ghost fire ice")
case("a", "the @ was a gift from {b} to {a} / how nice / yeah i wanna thank the <recipient|giver> for coming to the party / makes sense / whose name goes on my thank you note?~who am i thanking?~what name do i write?",
     None, "watch|scarf|painting")
case("x", "these two @ look the same. mine says {x} inside and yours says {y} / good way to tell / can you read me the word inside [mine|yours]?~what's the word inside [mine|yours]?~what's written in [mine|yours]?",
     "oak pine sky sea gold silver", "jackets|notebooks|caps")
case("b", "the @ is registered to {a} but {b} uses it every day / oh ok / i need the <daily user's|registered owner's> name for this form / sure / who do i put?~which name goes there?~who's that again?",
     None, "van|car|truck")
case("y", "the {x} is yours to keep, the {y} is just on loan from me / thanks / which one do you [have to return|get to keep]?~what's [still mine|yours now]?~which one [do i get back|can you keep]?",
     "book pen game puzzle shirt jacket")
case("a", "i picked up two @. the bigger one is {a}'s and the smaller one is {b}'s / ok / the <little|big> one broke / oh no / whose is the one that's still fine?~who has the unbroken one?~whose survived?",
     None, "cups|plates|chairs")

group = "actions"
case("y", "{x} got a ride home from {y} after the @ / that was nice / who [gave the ride|got the ride]?~who was the [driver|passenger]?~who [drove|got a lift]?",
     None, "show|game|party")
case("a", "{a} <sent a postcard to|got a postcard from> {b} while i was away / nice / it had a picture of the @ / sounds cool / who sent it?~who mailed the card?~who was the sender?",
     None, "sea|city|lake")
case("x", "{x} took the photo of {y} by the @ / how'd it turn out? / a bit dark / too bad / who [took the picture|was in the picture]?~who was [behind|in front of] the camera?~who's the [photographer|subject]?",
     None, "river|bridge|pool")
case("b", "{a} did the cooking and {b} did the washing up / good team / the person who <cleaned up|cooked> also made the coffee / yum / who made coffee?~who did the coffee?~who made that last drink?")
case("y", "i asked {x} to @ but {y} ended up doing it instead / at least it got done / [who actually did it|who did i ask]?~who [ended up doing the job|got asked first]?~[who got the job done|who did i originally ask]?",
     None, "feed the fish|take out the trash|water the plants")
case("a", "it was {a} against {b} in the final. the <first|second> player won by a point / close one / yeah everyone was yelling / i bet / who won?~who got the win?~name the winner?")
case("x", "the @ was written by {y} and read aloud by {x} / how was it? / pretty good / cool / who [read|wrote] it?~who was the [reader|writer]?~who [read it out|wrote it down]?",
     None, "poem|story|letter")
case("a", "at the @, {a} <introduced|was introduced by> {b} / gotcha / which person did the introduction?~who introduced the other one?~who did the introducing?",
     None, "meeting|dinner|concert")
case("y", "{y} called {x} back after missing a call from them / busy day? / yeah / figures / who [called back|called first]?~who made the [second|first] call?~who [missed a call|tried calling first]?")
case("a", "the @ got fixed by {a} with parts from {b} / nice / i'm gonna pay the person who <fixed it|supplied the parts> today / sounds fair / who gets paid today?~who am i paying?~who do i owe today?",
     None, "bike|radio|clock")
case("x", "during the @, {x} sang while {y} danced / fun / who was [singing|dancing]?~who [sang|danced]?~who was the [singer|dancer]?",
     None, "show|rehearsal|festival")
case("b", "{a} taught {b} how to @ / how'd it go? / only the <student|teacher> had fun / glad to hear it / who had fun?~who had a great time?~who was enjoying it?",
     None, "skate|swim|bake")

group = "digression"
case("x", "[i hid the @ under the {x}, far from the {y}|the @ isn't by the {x}. i hid it under the {y}] / sneaky / hey is it still raining there? / just a bit / might go for a walk later / take a coat / anyway where did i hide the @?~back to the @, under what?~where'd i put the @ again?",
     "bench desk rug couch table chair", "gift|key|box")
case("b", "i can take the {a} or the {b} to work. i usually take the <second|first> one / right / also how do you spell friend? / f r i e n d / thanks / no problem / how do i usually get to work?~what do i normally take to work?~what's my usual ride to work?",
     "bus train bike car subway ferry")
case("y", "i ordered {x} for lunch and {y} for dinner / nice / unrelated but my phone died / got a charger? / found one in my bag / good / what did i order for [dinner|lunch]?~what was my [evening|midday] meal?~back to food. what's for [dinner|lunch]?",
     "tacos pizza pasta soup chicken salad")
case("a", "there's a game at {a} and another at {b}. we're playing in the <first|second> one / got it / did you like my joke yesterday? / yeah, made me laugh / good haha / got any more? / later. when's the game?~hang on, what time's the game?~first remind me what time we play?",
     "ten three nine two eleven four")
case("x", "my @ is called {x}. {y} is the one next door / cute / oh did i tell you i got a new job? / no, congrats! / thanks, i start soon / excited for you / btw what's [my|the neighbor's] @ called?~anyway what's the name of [my|the neighbor's] @?~do you remember [my|the neighbor's] @'s name?",
     "buddy milo coco bella lucky sunny", "dog|cat|puppy")
case("b", "our team wears {a} at home and {b} away. today we're playing <away|at home> / good luck / do you know a good way to relax? / try some slow breaths / that helped / glad it did / so what color are we wearing today?~what color's today's kit?~what color do we play in today?",
     "blue white red black green yellow")
case("y", "the locker word is {y}. the wifi word is {x} / ok / my lunch smells amazing / what did you bring? / leftover noodles / sounds good / anyway what's the [locker|wifi] word?~what do i type for the [locker|wifi]?~remind me of the word for the [locker|wifi]?",
     "river forest yellow purple monkey rabbit")
case("a", "{a} lives upstairs and {b} lives downstairs. i'm visiting the <upstairs|downstairs> neighbor / nice / hey what rhymes with moon? / spoon / perfect thanks / anytime / now who am i visiting?~back to my plans, who am i seeing?~which neighbor am i going to see?")
case("x", "save {y} for tomorrow. we're doing {x} today / sounds good / just a sec, doorbell / sure / back. it was just the mail / anything good? / nope. what's the plan for [today|tomorrow]?~nah. what are we doing [today|tomorrow]?~just bills. which activity is [today|tomorrow]?",
     "swimming fishing painting reading skating dancing")
case("b", "my @ is in the <small|big> box. big box says {a}, small box says {b} / noted / my headphones are acting up / both sides? / only the left / that's annoying / anyway what does my box say?~which label do i look for to find my @?~what word is on the box with my @?",
     "books games tools clothes toys shoes", "journal|camera|watch")
case("y", "we start in {x} and end in {y} on our trip / exciting / just heard the funniest noise / was it the dog? / yeah he's snoring / haha / back to the trip. what's the [last|first] city?~anyway where do we [finish|start]?~which city do we visit [last|first]?",
     "paris rome boston chicago london berlin")
case("a", "i'm free on {a} and {b}. let's meet on the <first|second> day i mentioned / works for me / wait what's half of twelve? / six / thanks, doing some homework / good luck / so which day did we pick?~anyway when are we meeting?~what's the day we agreed on?",
     "monday friday tuesday sunday saturday wednesday")

group = "instructions"
case("x", "let's try a signal. if i say @, reply {x}. if i say stop, reply {y} / i'm ready / @~ok, @~here goes. @",
     "rock leaf king queen fire water", "start|play|run")
case("b", "the @ needs someone who can <draw|write>. {a} can only write and {b} can only draw / got it / give me one name for the job~who fits the job?~who do we hire?",
     None, "magazine|comic|school paper")
case("y", "for this word game, take the [last|first] word of my next message and repeat it / ready / {x} @ {y} / got it / now say the word~what's your answer?~ok repeat it",
     "ocean sun music snow morning light", "air sky|rain wind|dark night")
case("a", "if i ask about food say {a}, if i ask about sports say {b}. just one word / sure / <what's for dinner?|who won the game?> / i'm supposed to use your code, right? / yes, what do you say?~yeah, answer in code~right, go ahead",
     "cat bear bread butter star cloud")
case("x", "i'm making a team. {y} is fast and {x} is strong / what do you need? / pick the [strong|fast] one for me / ok / name only please~who's your pick?~which person?")
case("b", "i'll give you two words. print the one <after|before> the slash and nothing else / ok / {a}/{b} / ready / print it now~go ahead and print it~ok send it",
     "blue orange east west summer winter")
case("y", "we need a @ for tonight. {x} can only do mornings, {y} can only do nights / makes sense / who should we call?~give me a name for tonight~who can do it?",
     "Jill Tim Matt Sue Sarah Mike", "sitter|driver|cook")
case("a", "use my tiny dictionary. {b} means no and {a} means yes / sure / translate <yes|no> into my language / just the word? / just the word~go on, translate it~one word please",
     "fish bird stone sand rain cloud")
case("x", "we're playing opposites. for @ use {y}, for the opposite of @ use {x} / gotcha / what word do i use for [the opposite of @|@]?~say the code for [the opposite of @|@]~give me the word for [the opposite of @|@]",
     "apple pear mouse duck clock bell", "hot|up|day")
case("b", "our @ has to be the <younger|older> one. {a} is older than {b} / fair enough / tell me who to pick~who should i choose?~who gets the role?",
     "Ben Clare John Sue Laura Max", "captain|leader|judge")
case("y", "use the [middle|first] word as the title. the three words are {x} {y} @ / do you want quotes? / no, just type the title~nope, title only~nah, just give me the word",
     "happy tree silent sky bright sun", "house|blue|light")
case("a", "only repeat the word next to the <animal|color> / give me the pairs / dog goes with {a}, red goes with {b} / ok / what's the word?~say it now~just the word please",
     "sock coat glass bowl train boat")

def resolve(s, pattern, side):
    return re.sub(pattern, lambda m: m.group(1+side), s)

def render(chat, a, b, prop, trial, target, side):
    # Split first so that a slash inside a puzzle is literal.
    turns = []
    for field in chat.split(" / "):
        options = field.split("~")
        assert len(options) in (1, 3)
        s = options[trial % len(options)]
        s = resolve(s, r"\[([^\[\]|]+)\|([^\[\]|]+)\]", target)
        s = resolve(s, r"<([^<>|]+)\|([^<>|]+)>", side)
        x, y = (b, a) if side else (a, b)
        turns.append(s.replace("@", prop).format(a=a, b=b, x=x, y=y))
    return turns

def build():
    rng = random.Random(492305)
    people = casts(rng)
    pairs = []
    # Which of the two targets to ask about on the third trial. Across
    # each group, first and second mentions are equally often correct.
    alternate = {5, 9, 13, 17, 19, 33, 41, 45, 53, 57, 65, 69}
    for i, (group, key, chat, words, props) in enumerate(cases, 1):
        assert key in ('a','b','x','y')
        assert ('<' in chat) == (key in 'ab')
        assert ('{x}' in chat and '{y}' in chat) == (key in 'xy')
        assert ('@' in chat) == bool(props)
        if words:
            choices = words.split()
            assert len(choices) == 6
        attributes = props.split('|') if props else [''] * 3
        assert len(attributes) == 3
        for j, prop in enumerate(attributes):
            a, b = choices[2*j:2*j+2] if words else next(people)
            target = int('[' in chat and (j == 1 or j == 2 and i in alternate))
            pair = []
            for side in range(2):
                context = render(chat, a, b, prop, j, target, side)
                answer = int(key in 'by') ^ target ^ side
                pair.append(dict(family=f"template-{i:02}", group=group,
                                 context=context, accept=[(a,b)[answer].lower()],
                                 reject=[(b,a)[answer].lower()]))
            rng.shuffle(pair)
            pairs.append(pair)
    rng.shuffle(pairs)
    return [dict(pair=f'pending-{i:03}', **row)
            for i, pair in enumerate(pairs, 1) for row in pair]

def validate(rows):
    pairs = defaultdict(list)
    seen = set()
    for row in rows:
        pairs[row['pair']].append(row)
        ctx = row['context']
        assert len(ctx) in (3,5,7) and all(t and t == t.strip() for t in ctx)
        assert not re.search(r'[{}<>@~|\[\]]', ''.join(ctx))
        assert len('\n'.join(ctx)) <= 300
        assert tuple(ctx) not in seen
        seen.add(tuple(ctx))
        tokens = [set(re.findall('[a-z]+', t.lower())) for t in ctx]
        for k in ('accept', 'reject'):
            word, = row[k]
            assert re.fullmatch('[a-z]+', word)
            assert word not in ctx[-1].lower() and any(word in t for t in tokens[:-1])
    assert len(pairs) == 216
    assert len({r["context"][-1] for r in rows}) == len(pairs)
    assert len({frozenset(r["accept"]+r["reject"]) for r in rows}) == len(pairs)
    position = Counter()
    for row in rows:
        tokens = re.findall('[a-z]+', ' '.join(row['context']).lower())
        earlier = tokens.index(row['accept'][0]) < tokens.index(row['reject'][0])
        position[row['group'], earlier] += 1
    assert len(position) == 12 and set(position.values()) == {36}
    assert Counter(r['group'] for r in rows) == {g:72 for g, *_ in cases}
    assert Counter(r['family'] for r in rows) == {f'template-{i:02}':6 for i in range(1,73)}
    for u, v in pairs.values():
        assert u['family'] == v['family'] and u['group'] == v['group']
        assert u['accept'] == v['reject'] != v['accept'] == u['reject']
        assert u['context'][-1] == v['context'][-1]
        assert u['context'][1::2] == v['context'][1::2]
        assert sum(a!=b for a,b in zip(u["context"],v["context"])) in (1,2)

if __name__ == '__main__':
    rows = build()
    validate(rows)
    dest = Path(__file__).with_name("pending.jsonl")
    dest.write_text(''.join(json.dumps(row, separators=(',',':')) + '\n' for row in rows),
                    encoding='utf-8')
    print(f'{len(rows)//2} pairs, {len(cases)} templates')
