"""Build two deterministic sets of short, informal dialogues. Run from the project root."""
import json
import random
import re
from collections import Counter
from pathlib import Path

rng = random.Random(7039)
topics = {}


def topic(key, name, lines):
    # Each pair of haiku lines can be swapped independently. Then a rhyme,
    # jokes, questions, guesses about a topic-specific event, stories and tips.
    fields = [x.split("/") for x in lines.strip().splitlines()]
    assert list(map(len, fields)) == [2, 2, 2, 1, 2, 3, 4, 2, 4], key
    a, b, c, rhyme, joke, question, guess, story, advice = fields
    topics[key] = dict(name=name, poem=(a, b, c), rhyme=rhyme, joke=joke,
                       question=question, guess=guess[1:], mystery=guess[0],
                       story=story, advice=advice[1:], problem=advice[0])


topic("rain", "rain", """
rain taps on the glass/gray clouds hug the roofs
the street turns into a stream/each drop wakes a sleeping leaf
wet shoes by the door/small boats made of leaves
rain on my shoes | good day for the blues
the rain got a job in tech. cloud support./why did the drop skip class? it was feeling under the weather.
do you go out when it rains?/what's your favorite rainy day snack?/do you sleep better when it rains?
what i did in the rain/jumped in a puddle?/went for a run anyway?/took photos of the reflections?
it rained for a week. on day eight a tiny boat docked at my door./a kid drew a sun on the sidewalk. the rain went around it.
passing time on a rainy day/make a playlist that fits the rain./build a blanket fort and read in there./race two drops down the window.
""")
topic("cat", "cats", """
soft paws cross my desk/two green eyes blink twice
a tail curls around my wrist/the last patch of sun moves west
keys click on their own/one more nap begins
cat on my chair | guess i'll sit where there's air
my cat knows one keyboard shortcut. delete everything./my cat does code reviews. mostly just pushes stuff off the main branch.
would you get one cat or two?/what would you name a black cat?/are you into chatty cats?
where my cat fell asleep/on your keyboard?/in the laundry basket?/on top of the fridge?
the cat sat on my keys. somehow the build passed./a stray followed me home. by friday i was sleeping on his couch.
keeping my cat busy/hide a few treats in a cardboard box./rotate the toys so they feel new./give them a spot to watch birds from the window.
""")
topic("dog", "dogs", """
four paws hit the path/one ear lifts then drops
a stick flies across the grass/the whole park smells like new friends
mud prints lead us home/two tails wag as one
paws in the mud | there goes my clean little bud
my dog got promoted. he's the branch manager now./my dog ate my todo list. finally got everything done.
big dogs or tiny dogs?/what's the best dog name you've heard?/what trick would you teach a puppy first?
what my dog brought home/a stick twice his size?/someone else's tennis ball?/one very muddy shoe?
the old dog dug up a bone. a tiny dinosaur came looking for it./we taught the dog to fetch. he came back with another dog.
taking better dog photos/get down to their eye level./hold a treat just above the lens./try burst mode while they run toward you.
""")
topic("moon", "the moon", """
moon above the hill/one pale slice of light
the pond holds a second sky/a cloud drifts across the stars
frogs sing in the dark/night folds up the town
moon in the sky | who took a bite of your pie
the moon quit our group chat. said it needed space./the moon keeps changing its profile pic. just a phase.
do you like a full moon or a crescent better?/what would you call a town on the moon?/would you spend a week on the moon?
what i named my moon painting/'night shift'?/'the other side'?/'borrowed light'?
i dropped a coin in the pond. the moon blinked and gave me change./the moon got stuck in a tree. a kid knocked it loose with a kite.
drawing the moon/leave one edge a little blurry./try chalk on dark paper./add a tiny rooftop below it for scale.
""")
topic("coffee", "coffee", """
steam curls from my cup/first sip of the day
the kitchen fills up with dawn/a spoon rings against the rim
warm hands hold the sun/sleep slips out the door
coffee in bed | one more sip clears my head
my coffee filed a bug. too many grounds for complaint./my coffee and i have a deal. it wakes me up and i take it to work.
how do you take your coffee?/what's your ideal coffee shop like?/iced coffee even in winter?
what i put in my coffee/a little cinnamon?/oat milk and honey?/a scoop of ice cream?
my coffee showed me the future. mostly meetings, so i went back to bed./every morning two cups appeared. today the ghost finally sat down.
making my coffee more fun/try a pinch of cinnamon./freeze some coffee into cubes for iced drinks./add a little vanilla to the milk.
""")
topic("snow", "snow", """
snow rests on the fence/white roofs catch the sun
each footstep writes a new line/the whole street forgets to speak
one small trail of paws/fresh tracks by the gate
snow on the ground | the whole town turns down the sound
the snowman skipped our meeting. had a meltdown./my snowman got a summer job. he's water now.
what's the first thing you'd build in snow?/do you like walking in fresh snow?/snow forts or snowball fights?
what i made out of snow/a tiny igloo?/a snow cat with twig whiskers?/a whole row of little snowmen?
we built a snowman facing north. by dawn he'd walked halfway there./a mitten fell in the snow. by spring it had grown a thumb.
making a weird snowman/give it a second head./build it upside down with boots on top./make a tiny one riding on its shoulder.
""")
topic("sea", "the ocean", """
blue waves comb the shore/salt sticks to my skin
the tide rolls under the pier/a gull hangs still in the wind
shells shine in the sand/foam wraps round my toes
waves at my feet | the sea keeps a beat
the ocean never texts me back. just waves./i asked the sea for a raise. it gave me a few cents in sand dollars.
would you live on a boat?/what color would you paint the ocean?/do you like the sea better at dawn or dusk?
what i found by the ocean/a piece of blue sea glass?/a tiny spiral shell?/a message in a bottle?
a wave left a key on the sand. at low tide we found the door./i held a shell to my ear. someone on the other end said hello.
painting the ocean/try a thin line of white along the waves./mix a little green into the shadows./keep the horizon level and let the waves go wild.
""")
topic("train", "trains", """
steel wheels greet the dawn/red lights blink in fog
the fields slide past my window/a small town slips out of sight
rails hum in the dark/one more stop till home
train running late | even the clock has to wait
my train started a podcast. it's already got tracks./why did the train ace the interview? great references and a solid track record.
window or aisle on a long train ride?/where would you take an overnight train?/do you like the sound of trains at night?
what i left on the train/your headphones?/a half finished book?/your favorite hoodie?
the train stopped at my childhood. i got off just long enough for dinner./i missed the last train. the station cat shared his bench with me.
staying busy on a long train ride/sketch a stranger's suitcase and invent its backstory./download a couple of podcast episodes first./make a tiny map of the places you pass.
""")
topic("code", "coding", """
blue light on my face/one last line of code
a cursor blinks in the dark/the fan hums under my desk
green lights all the way/dawn finds one more bug
code through the night | one little fix and it might work right
my code works on my machine. shipping the machine./i renamed the bug to feature and got promoted.
what's the last thing you coded for fun?/do you like coding with music on?/what would you build in a free weekend?
what broke my code/a missing comma?/a variable with a typo?/an off by one error?
i left a todo for tomorrow. tomorrow left a reply asking for help./the bug fixed itself. then it sent me an invoice.
getting back into coding/build a tiny tool you'd actually use./pick an old project and fix one small thing./write a little guessing game tonight.
""")
topic("robot", "robots", """
steel hands hold a rose/blue eyes start to glow
a small gear turns in the chest/a red light begins to blink
one soft beep means yes/sparks light up the room
robot of steel | tell me how love ought to feel
my robot went on a diet. now it only eats bytes./my robot took a day off to recharge. literally.
what chore would you give a robot?/would you let a robot cut your hair?/what voice should a tiny robot have?
what my little robot does/sorts your spare change?/waters a plant?/waves when you walk past?
the robot learned to lie. its first lie was telling me my singing was good./a robot planted a screw. every spring it checked for a bicycle.
naming my robot/i'd call it bolt./maybe pip if it's small./how about gizmo?
""")
topic("bread", "bread", """
warm bread on the sill/both hands dusted white
the crust cracks under the knife/a sweet smell fills the whole house
butter turns to gold/crumbs land on my shirt
bread fresh and hot | one little slice is all that i got
my bread got a raise. it kneaded the dough./i caught my loaf doing nothing again. just loafing around.
what's your favorite kind of bread?/would you eat the heel of a loaf?/what goes on the first slice of fresh bread?
what i put on my toast/peanut butter and banana?/a thick layer of jam?/just butter and salt?
the baker shaped a loaf like a bird. it flew off with the butter./my bread rose so high we had to open the roof.
using up stale bread/cube it and toast it for croutons./turn it into bread pudding./make breadcrumbs for the freezer.
""")
topic("music", "music", """
bass shakes through the floor/soft notes fill the hall
a drumbeat slips through the walls/someone hums along off key
feet tap in the dark/one last note hangs on
bass in my chest | the whole street forgot how to rest
i told my guitar a secret. it went and fretted all night./my playlist got locked out. wrong key.
what song do you keep replaying?/what would you play on a midnight drive?/do you listen to whole albums?
what instrument i'm learning/the bass guitar?/a little keyboard?/the drums?
a busker played my dream from last night. i dropped a wish in his hat./the band stopped playing. the crowd carried the tune all the way home.
finding new music/look up who opened for a band you like./swap playlists with a friend./try a local radio station from another city.
""")
topic("book", "books", """
rain dots the last page/old books line the wall
a small world fits in my hands/the clock slips out of the room
one more page till dawn/my tea has gone cold
books by my bed | a whole little world in my head
my book joined the gym. working on its spine./my bookmark quit. said it was tired of being stuck in the middle.
what book would you love to read again for the first time?/do you ever skip to the last page?/paperbacks or hardcovers?
what i'm using as a bookmark/an old receipt?/a playing card?/a leaf you found outside?
the library book was due yesterday. i opened it and stepped back a day./i found a map in a book. it led to another book.
reading more often/keep a book next to your pillow./read a page while your coffee brews./try short stories on your commute.
""")
topic("game", "video games", """
thumbs dance in the dark/bright dots cross the screen
a small knight runs through the woods/the last boss wakes from a dream
one last life to spare/new worlds wait for me
one more try | this time i'll fly
my save file ghosted me. guess we lost our progress./the final boss hired an assistant. too many people asking for a second phase.
what game would you erase from memory to play again?/do you like games with a time limit?/what's your favorite thing to do in co-op?
what kind of game i'm making/a cozy farming game?/a puzzle platformer?/a tiny dungeon crawler?
the player logged out. the shopkeeper put on armor and beat the game./i lost my last life. a skeleton lent me one of his.
coming up with a game idea/try a platformer where jumping changes gravity./make a tiny cafe game for ghosts./what about a maze that moves when you blink?
""")
topic("plant", "plants", """
green shoots split the dirt/sun warms the clay pot
a new leaf turns to the light/thin roots curl under the soil
spring on my small desk/one more inch of green
leaf by leaf | my desk gets a tiny green reef
my fern just started a blog. it's branching out./my plant got hired immediately. great growth potential.
which plant would you put on your desk?/do you name your plants?/what would you grow in a window box?
what plant i got for my desk/a tiny cactus?/a trailing pothos?/a little basil plant?
my plant leaned toward the window. i moved it outside and it leaned toward me./i planted a button. by summer i had a whole coat.
decorating my plant pots/paint little faces on them./try a band of color around each rim./add handwritten labels on craft sticks.
""")
topic("bike", "bikes", """
wheels spin down the hill/cold wind stings my cheeks
a small bell rings through the park/the road curves around the lake
both feet find the ground/long shadows race home
out on my bike | each road goes wherever i like
my bike won't stand up on its own. it's two tired./my bike started a band. mostly pedal effects.
do you prefer biking in town or on trails?/what color would your dream bike be?/where would you bike on a free morning?
what i added to my bike/a basket for snacks?/a silly little bell?/some bright stickers?
i rode my bike to the end of the rainbow. someone had locked theirs there too./my old bike knew the way home. i just had to pedal.
decorating my bike/try some reflective star stickers./get a bell shaped like a little duck./pick a bright color for the grips.
""")
topic("birds", "birds", """
wings brush past the glass/first light hits the nest
a blackbird tries out a song/two small beaks reach for the sky
dawn begins again/trees shake off their dreams
birds in a row | where does the last one go
a pigeon joined our startup. runs the whole messaging service./my parrot learned to say 'you're muted' and took over my job.
what bird do you hear in the morning?/would you rather fly like a hawk or a hummingbird?/what bird would make a good mascot?
what bird just landed by me/a curious pigeon?/a little sparrow?/a crow looking for snacks?
a crow traded me a button for a crumb. now we do business daily./every dawn a bird sang three notes. today i whistled the fourth.
getting into birdwatching/learn one local bird call at a time./start by watching the same tree each morning./keep a little sketchbook of birds you spot.
""")
topic("pizza", "pizza", """
hot cheese starts to slide/red sauce on my thumb
the last slice sits in the box/a green leaf clings to the crust
two hands reach at once/one more bite for me
late night slice | even cold you're twice as nice
my pizza told a joke. the delivery was great but it was pretty cheesy./how does a pizza say goodbye? slice to meet you.
what's your go to pizza topping?/do you eat the crust first or last?/thin crust or deep dish?
what i ordered on my pizza/mushrooms and olives?/pineapple and jalapeños?/extra cheese?
the last slice disappeared. the dog tried to hide a string of cheese./i ordered a moon shaped pizza. it arrived with a bite missing.
picking a pizza topping/try mushrooms with roasted garlic./go for basil and fresh mozzarella./maybe hot honey over pepperoni.
""")
topic("tea", "tea", """
tea leaves spin and sink/steam floats past my nose
the kettle sings to the rain/a warm cup rests in my hands
time slows to a drip/dusk fills up the room
tea in my cup | give me a minute to warm up
my teapot knows everyone's secrets. can't stop spilling the tea./my tea got a promotion. it's the new brew lead.
what tea do you reach for when it's cold?/do you take honey in your tea?/do you have a favorite mug for tea?
what kind of tea i'm drinking/peppermint?/something floral like jasmine?/black tea with milk?
my tea leaves spelled out 'run'. then i heard the bus pull up./a cloud rose from my cup. it rained for a minute over the sugar bowl.
changing up my tea/try a slice of fresh ginger./add some mint leaves./try it iced with a squeeze of lemon.
""")
topic("stars", "stars", """
stars above the tent/white dots fill the sky
the dark lake gathers them all/a thin cloud drifts through the night
one falls out of sight/wishes come and go
stars overhead | who spilled the salt on my bed
the stars formed a band. every single one wanted top billing./my favorite star quit acting. too much pressure to shine.
would you go camping just to see the stars?/what would you name a new constellation?/have you ever wished on a shooting star?
where i went to watch the stars/up on the roof?/a field outside town?/down to the beach?
a star fell into my yard. i kept it warm until the sky came looking./the stars went out. a kid put a fresh battery in the night.
planning a night of stargazing/pick a spot away from city lights./bring a blanket so you can lie back./check the cloud forecast before you head out.
""")

# Hand-scanned readings for this small vocabulary. Every unlisted word
# in the 120 verse fragments is read as one beat (including 'pier', 'soil').
two = set("""above across again against along around begins blackbird butter cursor
drumbeat dusted footstep forgets gathers into kettle kitchen second shadows sleeping
someone under window wishes""".split())
for key, t in topics.items():
    for lines, meter in zip(t["poem"], [5, 7, 5]):
        for line in lines:
            assert sum(1 + (w in two) for w in line.split()) == meter, (key, line)

# The last three frames of each set are reserved for validation.
frames = {
    "poem": [
        "write a haiku about {}", "can i get a haiku on {}?", "{} haiku pls",
        "make me a tiny haiku about {}", "got a haiku about {}?",
        "do {} in haiku form", "let's hear a haiku about {}",
        "could you write me a haiku? theme is {}", "gimme a quick haiku on {}",
        "write about {}, haiku style", "three short lines about {} please",
        "i'm in the mood for a haiku about {}",
        "turn {} into a haiku for me", "haiku time, your subject is {}",
        "would you put together a haiku on {}?",
    ],
    "rhyme": [
        "make a rhyme about {}", "give me two rhyming lines on {}",
        "a little rhyme about {} please", "can you rhyme something about {}?",
        "write a couplet about {}", "make up a rhyme on {}",
        "let's hear a rhyme about {}", "got any rhymes about {}?",
        "write about {} but make it rhyme", "two lines on {} that rhyme pls",
        "could you do a short rhyme about {}?", "give me a rhyming poem on {}",
        "i'd like a tiny verse on {} with a rhyme", "rhyme time, the topic is {}",
        "can i hear a rhyming couplet about {}?",
    ],
    "joke": [
        "tell me a joke about {}", "can you make a joke about {}?",
        "got any jokes about {}?", "make me laugh with something about {}",
        "one quick joke on {} pls", "say something funny about {}",
        "let's hear your best joke about {}", "i need a dumb joke about {}",
        "give me a silly one liner about {}", "know a good joke about {}?",
        "i could use a joke about {}", "hit me with a joke about {}",
        "try to crack me up with a joke on {}", "time for a bad joke about {}",
        "do you have anything funny about {} for me?",
    ],
    "question": [
        "ask me a question about {}", "ask me something about {}",
        "give me a question on {}", "what would you ask me about {}?",
        "can you ask me about {}?", "ask me one thing about {}",
        "got a question for me about {}?", "interview me about {}",
        "your turn to ask me something on {}", "hit me with a question about {}",
        "pick a question about {} for me", "let's talk about {}, you ask first",
        "come up with something to ask me about {}", "ask away, the topic is {}",
        "i'll answer a question from you on {}",
    ],
    "guess": [
        "guess {}", "take a guess at {}", "can you guess {}?",
        "try to guess {}", "wanna guess {}?", "bet you can't guess {}",
        "any guesses about {}?", "see if you can guess {}",
        "wild guess, {}?", "go on, guess {}", "what's your guess about {}?",
        "i want you to guess {}", "take a stab at {}", "hazard a guess about {}?",
        "let's see you try guessing {}",
    ],
    "story": [
        "tell me a story about {}", "make up a story about {}",
        "got a short story about {}?", "can you tell me a tiny story about {}?",
        "write a mini story on {}", "i want a little story about {}",
        "tell me a bedtime story about {}", "let's hear a tale about {}",
        "give me a two sentence story about {}", "story time, something about {}",
        "invent a quick story with {}", "i'm bored, tell me a story about {}",
        "spin me a little tale about {}", "could i hear some flash fiction about {}?",
        "dream up a tiny story featuring {}",
    ],
    "advice": [
        "any tips for {}?", "give me an idea for {}", "i need help with {}",
        "got any advice on {}?", "what would you suggest for {}?",
        "one quick tip for {} pls", "help me out with {}",
        "what's your advice for {}?", "suggest something for {}",
        "can i get a suggestion for {}?", "i could use an idea for {}",
        "got a trick for {}?", "what's one thing i could try for {}?",
        "throw me a suggestion on {}", "any pointers when it comes to {}?",
    ],
}
# Each pair is a reply to the request, then the user's go-ahead.
bridges = [
    ("want me to give it a shot?", "go for it"),
    ("right now?", "yeah"),
    ("i've got one", "let's hear it"),
    ("can i try?", "of course"),
    ("i can do that", "then do it"),
    ("give me a sec", "ok i'm listening"),
    ("i might have something", "what is it?"),
    ("you want the first thing that comes to mind?", "sure"),
    ("hmm let me think", "anything yet?"),
    ("i've got an idea", "tell me"),
    ("should i keep it short?", "yeah please"),
    ("i'll try", "ok go"),
    ("can i just wing it?", "yep"),
    ("let me think for a bit", "ready?"),
    ("you want one now?", "please"),
    ("i can try if you want", "i do"),
    ("hm", "well?"),
    ("ok give me a minute", "how about now"),
    ("i have something in mind", "out with it"),
    ("i'm down", "all yours"),
    ("i think i can do that", "show me"),
    ("want my first idea?", "that works"),
    ("i can give it a go", "please do"),
    ("i think i've got it", "so?"),
]
long_bridges = [
    ("i can try", "wait a sec", "sure", "ok now"),
    ("got a preference?", "up to you", "first thing i think of?", "yeah"),
    ("sure", "hang on", "what's up?", "nothing, go ahead"),
    ("ok", "you got time?", "yeah", "then let's do it"),
    ("any other details?", "nah", "ready?", "yep"),
    ("one sec", "no rush", "ok i've got one", "let's hear it"),
    ("i'm thinking", "hard one?", "a little", "give it a shot anyway"),
    ("sure thing", "brb", "take your time", "back, go for it"),
]
dev_bridges = [
    ("shall i?", "you bet"), ("i've got something for you", "lay it on me"),
    ("you want me to take a shot?", "absolutely"), ("one moment", "got something yet?"),
    ("i'll think about it", "what did you come up with?"),
    ("may i improvise?", "be my guest"),
]
dev_long = [
    ("give me a moment", "okie", "think i'm ready", "i'm all ears"),
    ("sure i can", "one minute", "ok i'll wait", "alright carry on"),
]
keys = list(topics)
kinds = list(frames)
rows = [[], []]
seen = set()


def emit(dev, turns, reply, act, focus, source):
    context = [x.strip().lower() for x in turns]
    answer = reply.strip().lower()
    assert tuple(context) not in seen, context
    seen.add(tuple(context))
    assert len(context) % 2 and all(context) and answer
    assert sum(map(len, context)) + len(context) - 1 < 200, context
    assert re.fullmatch("[a-z]+", focus)
    assert not any("yes really try" in x for x in context + [answer])
    rows[dev].append(dict(context=context, answer=answer, act=act, focus=focus,
                          family=("dev" if dev else "train") + "-" + source))


def request(kind, key, idx, dev):
    t = topics[key]
    feature = {"guess": "mystery", "advice": "problem"}.get(kind, "name")
    return frames[kind][idx % 3 - 3 if dev else idx % 12].format(t[feature])


def respond(kind, key, i, dev):
    t = topics[key]
    if kind == "poem":
        i = 6 + i % 2 if dev else i % 6
        return " | ".join(lines[(i >> n) % 2] for n, lines in enumerate(t["poem"]))
    if dev:
        return extra[key][kind]
    choices = t[kind]
    core = choices[i % len(choices)]
    # Keep many bare answers alongside a few conversational variations.
    variant = i // len(choices) % 8
    if kind == "guess":
        return ["", "hmm, ", "i'm guessing ", "", "let me guess, ",
                "maybe ", "wild guess, ", ""][variant] + core
    if kind == "question":
        return ["", "ok, ", "", "just curious, ", "so ", "", "hmm, ", ""][variant] + core
    if kind == "joke":
        return ["", "", "ok, ", "", "", "alright, ", "", ""][variant] + core
    return core


def creative(dev):
    for k, key in enumerate(keys):
        for j, kind in enumerate(kinds):
            count = (1 if kind == "rhyme" else 2) if dev else (12 if kind == "rhyme" else 44)
            offset = (k * 7 + j * 5) % 12
            for i in range(count):
                # Independent frame, pattern and answer offsets prevent a
                # single shared continuation from predicting the intended act.
                n = i + offset
                idx = n % (3 if dev else 12)
                ask = request(kind, key, idx, dev)
                other = keys[(k + 1 + (i * 3 + j) % (len(keys) - 1)) % len(keys)]
                prev = kinds[(j + 1 + i % (len(kinds) - 1)) % len(kinds)]
                style = ((k + j + i * 3) % 7 if dev else
                         (i * 7 % 12 if kind == "rhyme" else i))
                if dev:
                    style = [0, 12, 13, 14, 30, 36, 41][style]
                elif kind == "rhyme":
                    style = [0, 1, 2, 12, 13, 14, 15, 16, 30, 31, 36, 41][style]
                if style < 12:
                    turns = [ask]
                elif style < 30:
                    pool = dev_bridges if dev else bridges
                    turns = [ask, *pool[(i + k + j) % len(pool)]]
                elif style < 36:
                    pool = dev_long if dev else long_bridges
                    turns = [ask, *pool[(i + k + j) % len(pool)]]
                elif style < 40:
                    # Switch task, sometimes keeping the same subject.
                    first = request(prev, key if i % 2 else other, n + 1, dev)
                    if dev:
                        turns = [first, "let me see", "new plan, " + ask]
                    elif style % 2:
                        turns = [first, "sure", "actually scratch that, " + ask,
                                 "you got it", "go ahead"]
                    else:
                        turns = [first, "ok", ("wait, " if style == 36 else "instead, ") + ask]
                else:
                    first = request(kind, other, n + 1, dev)
                    if kind in ("guess", "advice"):
                        update = ("change of plans, " if dev else "actually, ") + ask
                    else:
                        update = ("swap the topic to " if dev else
                                  ["make it about ", "wait, do ", "actually let's do ",
                                   "same thing but about "][style - 40]) + topics[key]["name"] + " instead"
                    turns = [first, "right then" if dev else "sure thing", update]
                    if style % 2:
                        turns.extend(["alright then" if dev else "ok", "whenever you're ready" if dev else "go on"])
                source = f"{kind}-{idx}"
                answer_id = i + k * 3 + j + i // 12
                emit(dev, turns, respond(kind, key, answer_id, dev),
                     kind, key, source)



# A situation and several replies which still make sense after a pause.
social = {}


def situations(act, lines):
    data = [line.split("/") for line in lines.strip().splitlines()]
    assert len(data) == 10 and all(len(row) == 5 for row in data), act
    social[act] = data


situations("comfort", """
cat/my cat went missing/i'm so sorry. i hope your cat comes home soon./that's scary. i'm here if you want company while you wait./i know how much that little furball means to you. sending a hug.
friend/my friend moved away/it hurts when someone you love moves away. want to talk about them?/wish i could give you a hug. missing them makes sense./that's a big change. it's okay to feel sad about it.
work/i didn't get the job/i'm sorry. rejection stings, especially when you cared about it./that sucks. one no doesn't decide how good you are./i'm sorry it didn't work out. wanna vent for a bit?
school/i failed my exam/that's rough. one grade doesn't define you./i'm sorry. you're allowed to be upset about it./wish i could give you a hug. i'm here if you wanna talk.
code/i lost a day of coding to a crash/ugh, losing all that work hurts. i'm sorry./that's so frustrating. take a minute if you need it./a whole day gone like that sucks. i'm here if you need to vent.
alone/i've been feeling really lonely/i'm here with you. what's been on your mind?/i'm glad you told me. we can hang out here for a while./that sounds lonely as hell. sending you a big hug.
sleep/i barely slept last night/that sounds exhausting. go easy on yourself today./i'm sorry, running on no sleep is brutal./hope you get a quiet moment to rest today.
art/i ruined a drawing i spent hours on/that hurts after so much work. i'm sorry./ugh, that's such a letdown. i get why you're upset./those hours still count. you put a lot into it.
day/today was awful/i'm sorry. wanna tell me what happened?/sounds like you could use a hug. i'm here./rough day huh. you can vent here if you want.
friend/i had a fight with my best friend/that really hurts when it's someone close. wanna talk?/i'm sorry. fights with friends can weigh on you./i hope you two work it out. i'm here in the meantime.
""")
situations("praise", """
code/i fixed that bug/you got it working! what was the fix?/hell yeah, bug squashed./good debugging! that must feel so good.
run/i ran my first 5k/your first 5k! that's huge, congrats./you did it! how'd the finish feel?/five whole kilometers, well done!
school/i passed the exam/congrats, you made it through!/you passed! go celebrate a bit./hell yeah, proud of you for getting through it.
game/i shipped my first game/you shipped a whole game! congrats./that's awesome, what's it called?/first game out in the world! proud of you.
art/i finished my painting/you did it! what did you paint?/love that you stuck with it to the end./congrats on finishing! how do you feel about it?
music/i learned a whole song on guitar/a whole song! which one?/that's awesome. your practice is paying off./way to go! bet that last chord felt good.
bread/i baked my first loaf/first loaf! how'd it turn out?/fresh bread from scratch, well done!/you did it! enjoy that first slice.
work/i got the job/congrats! when do you start?/you got it!! so happy for you./that's big news, you deserve to celebrate.
room/i finally cleaned my room/good work! bet it feels lighter in there./you got it done! enjoy the clean space./proud of you. getting started can be the hardest part.
book/i finished writing my first story/your first story! what's it about?/you wrote a whole story, congrats!/first story in the bag! that's worth celebrating.
""")
situations("encourage", """
talk/giving my first talk/take it one sentence at a time. you've got this./you know your stuff. take a breath and start slow./i'm rooting for you! just focus on that first line.
code/learning to code/it's fine to start tiny. every little program counts./you can do this. one line at a time./getting stuck is part of learning. keep at it!
work/my interview/you got the interview for a reason. rooting for you!/breathe and take the questions one at a time. you've got this./you've got something to offer. go show them.
run/running my first race/your pace is enough. i'm cheering for you!/one step at a time. you've got this./showing up is already a win. enjoy the run!
art/sharing my art/putting your work out there takes guts. i'm rooting for you./your art deserves to be seen. you've got this./start with one piece you like. i believe in you.
music/playing guitar on stage/start with that first chord. you can do it./you've got this! let yourself enjoy the song./even if you miss a note, keep going. i'm cheering for you.
school/my exam/one question at a time. you can do this./rooting for you! take a breath before you start./you've got this. start with the bits you know.
friend/making new friends/one hello is a good start. you've got this./you don't have to impress everyone. just be yourself./it takes time to find your people. keep showing up.
game/entering a game jam/start small and have fun with it. you can do this./i'm rooting for you! even a tiny game counts./pick one fun idea and run with it. you've got this.
book/writing my first chapter/let the first draft be messy. you've got this./one paragraph is a great start. keep going!/that story's worth telling. i believe in you.
""")
situations("thanks", """
code/helping me debug/glad we found that bug!/anytime, happy it's working now./you're welcome! happy coding.
book/the book rec/anytime! let me know how you like it./hope you enjoy the read!/you're welcome, curious what you'll think.
music/the playlist/glad to share! enjoy the tunes./anytime, tell me which track you like best./you're welcome! happy listening.
day/listening/anytime, i'm glad you told me./of course. i'm here if you need to talk more./you're welcome. glad i could be here.
game/playing with me/that was fun! thanks for the game./anytime, i'm down for a rematch./glad we got to play!
school/helping me study/anytime, good luck with it!/glad i could help you study./you're welcome! you put in the work.
art/the feedback on my drawing/happy to help, keep drawing!/anytime, thanks for showing me your work./you're welcome! looking forward to your next piece.
story/the story/glad i could tell you one!/anytime, that was fun to write./you're welcome! thanks for listening.
food/the recipe/hope it turns out great!/you're welcome! tell me how it tastes./happy to share. enjoy!
none/being patient/of course, take all the time you need./anytime. there's no rush./you're welcome, happy to wait.
""")
situations("forgive", """
time/the late reply/no worries, reply whenever you can./all good, glad you're back./you're fine, there's no rush.
time/keeping you waiting/no problem, i've got time./all good, i'm here./no worries, we can pick up now.
chat/interrupting/it's okay, go ahead./all good, what were you gonna say?/no worries, i'm listening.
chat/rambling/you're good, i'm happy to listen./no need to apologize. take your time./i don't mind at all, keep going.
chat/asking so many questions/ask away, i'm happy to help./you're fine! questions are welcome./no worries, what's next?
chat/the typo/no worries, i got what you meant./all good, happens to everyone./you're fine, i could read it.
chat/snapping at you/thanks for saying that. we're good./it's okay. wanna start over?/i appreciate the apology. we're cool.
game/missing our game/no hard feelings. we can play another time./it's alright, we'll catch another one./all good, there's always next time.
chat/changing the subject/no worries, what do you wanna talk about?/all good, we can switch topics./that's fine, i'm listening.
chat/sending that twice/you're good, happens all the time./no worries, i got it./all good, no harm done.
""")
situations("apology", """
chat/you interrupted me/sorry, i cut you off. go ahead./my bad, finish what you were saying./sorry about that. i'm listening.
chat/you ignored my question/sorry, i missed it. could you ask again?/my bad, i should've answered you./sorry for skipping your question.
chat/that came off kinda rude/i'm sorry, that was rude of me./my bad. i'll be more thoughtful./sorry, i could've said that more kindly.
chat/you kept repeating yourself/sorry, i got stuck on repeat./my bad, i'll stop repeating it./sorry about that. i'll keep it brief.
book/you spoiled the ending/i'm sorry, i should've checked first./my bad, no more spoilers./sorry for giving away the ending.
chat/you got my name wrong/sorry, what should i call you?/my bad, i mixed up your name./sorry about that. i'll be more careful.
story/you made the story way too long/sorry, i got carried away./my bad, i'll keep it short next time./sorry, you asked for something shorter.
code/your code example had a typo/sorry, i missed that typo./my bad, thanks for catching it./sorry about the typo. i'll check more carefully.
chat/you misunderstood me/sorry, what did you mean?/my bad, i read that wrong./sorry i got the wrong idea. i'm listening.
chat/you made a joke when i was serious/sorry, i should've taken that seriously./my bad, that was a bad time for a joke./i'm sorry. i'm listening now.
""")
situations("birthday", """
birthday/it's my birthday/happy birthday! doing anything fun?/happy birthday, hope you get your favorite cake!/happy birthday! glad i get to celebrate with you.
birthday/i'm a year older today/happy birthday! here's to a good year./happy birthday! got any plans?/another trip around the sun! happy birthday.
birthday/today's my birthday/happy birthday! hope today treats you well./happy birthday, sending you a big hug!/happy birthday! what's the plan for today?
birthday/i just turned 20/happy 20th! welcome to your twenties./happy birthday! how's 20 feel?/happy 20th, hope it's a fun one!
birthday/it's my birthday and i have no plans/happy birthday! maybe treat yourself to something tasty./happy birthday, want some company here?/happy birthday! hope you get a little time just for you.
birthday/i'm celebrating my birthday today/happy birthday! how are you celebrating?/happy birthday! have a great time./happy birthday, save me a slice!
birthday/i turned 21 today/happy 21st! how's it going so far?/happy birthday! enjoy being 21./happy 21st, hope you have a great day!
birthday/it's my birthday but everyone forgot/happy birthday. i'm so sorry they forgot, you matter./happy birthday! that hurts. want some company?/i'm sorry, that's a lonely feeling. happy birthday, big hug.
birthday/today i turn 25/happy 25th! here's to a great year./happy birthday! a whole quarter century./happy 25th, hope you do something fun!
birthday/my birthday just started/happy birthday! hope it's a good one./happy birthday! got a wish ready?/happy birthday! glad i caught the start of it.
""")
situations("greet", """
none/hey/hey, how's it going?/hey! what's up?/heya, how are you?
morning/good morning/morning! sleep well?/good morning, how's your day starting?/morning! what's on for today?
none/yo/yo! what's up?/hey, how's life?/yo, how's it going?
none/hi there/hey there, how are you?/hi! what's new?/hey, good to see you.
none/i'm back/welcome back! how'd it go?/hey, welcome back!/there you are! what's up?
evening/good evening/evening! how was your day?/hey, how's your evening going?/good evening! what's up?
none/hello/hello! how's it going?/hey! good to see you./hi, what's on your mind?
none/long time no see/hey! how've you been?/it's been a while! what's new?/hey, good to see you again!
none/hey how are you/doing good, how about you?/hey, i'm good! how are you?/pretty good, what's up with you?
none/hi again/hey again! what's up?/hi, good to see you back!/hi again! how are things?
""")

# Two final forms per category appear only in dev.
social_frames = {
    "comfort": [
        "{}", "man, {}", "{} and i'm sad", "kinda down rn, {}", "just wanted to say {}",
        "{} :(", "i feel awful, {}", "{} and i could use a hug", "ugh {}", "{}. can you comfort me?",
        "i'm having a hard time because {}", "could use a kind word, {}",
    ],
    "praise": [
        "{}", "guess what, {}", "{}!", "finally, {}", "i'm so happy, {}",
        "small win, {}", "good news, {}", "yo {}", "pretty proud of myself, {}", "{}. hype me up?",
        "little victory to share, {}", "i'm excited to tell you {}",
    ],
    "encourage": [
        "i'm nervous about {}", "kinda scared about {}", "i need a pep talk for {}",
        "i'm worried about {}", "hype me up for {}", "could use some encouragement for {}",
        "got any encouraging words for {}?", "i'm stressing over {}", "i'm anxious about {}",
        "wish me luck with {}", "cheer me on for {}", "i've got butterflies about {}",
    ],
    "thanks": [
        "thanks for {}", "ty for {}", "thank you for {}", "hey, thanks for {}",
        "thanks a ton for {}", "thx for {}",
        "big thanks for {}", "thanks again for {}", "thanks so much for {}", "thank u for {}",
        "many thanks for {}", "just wanted to say thank you for {}",
    ],
    "forgive": [
        "sorry for {}", "sorry about {}", "my bad about {}", "hey i'm sorry for {}",
        "apologies for {}", "i'm really sorry about {}", "my bad for {}", "so sorry about {}",
        "i apologize for {}", "sorry again for {}", "hope you can forgive me for {}",
        "i owe you an apology for {}",
    ],
    "apology": [
        "{}", "hey, {}", "{}. can you apologize?", "dude, {}", "that wasn't cool, {}",
        "{}. say sorry?", "i'm a bit annoyed, {}", "just so you know, {}",
        "um {}", "{} and it bothered me", "i'd appreciate an apology, {}",
        "i need to point out that {}",
    ],
    "birthday": [
        "{}", "guess what, {}", "{}!", "hey {}", "btw {}", "fun fact, {}",
        "so {}", "little update, {}", "yo {}", "{}. wish me a happy birthday?",
        "in case you didn't know, {}", "special day for me, {}",
    ],
    "greet": [
        "{}", "{}!", "{} :)", "{} dude", "{} friend", "{} 👋", "{}!!",
        "{} tinyme", "{} buddy", "{} mate",
        "{} stranger", "{} good to see you",
    ],
}
openers = [
    ("hey can we talk", "sure, what's up?"),
    ("you around?", "yeah, i'm here"),
    ("hey", "hey, what's up?"),
    ("got a sec?", "of course"),
    ("i wanna tell you something", "i'm listening"),
    ("can i say something?", "go ahead"),
    ("hi", "hey, how's it going?"),
    ("you busy?", "nah, what's up?"),
    ("can we chat?", "yeah, what's on your mind?"),
    ("yo", "hey!"),
]

# Social requests can also remain pending over a neutral acknowledgement.
pending = {
    "comfort": ("can you say something comforting?", "could i get some comfort?",
                "say something kind please", "i could use a little support"),
    "encourage": ("give me a pep talk?", "can you cheer me on?", "encourage me please",
                  "i could use a little push"),
    "praise": ("can you hype me up?", "say something nice about that?", "congratulate me?",
               "celebrate with me?"),
    "apology": ("can you say sorry?", "could you apologize?", "i'd like an apology",
                "are you gonna apologize?"),
    "forgive": ("we good?", "are we cool?", "can you forgive me?", "are we ok?"),
    "thanks": ("just wanted you to know", "that meant a lot", "seriously, thank you",
               "i mean it"),
}


def interpersonal(dev):
    for act, data in social.items():
        forms = social_frames[act]
        for n, (focus, event, *answers) in enumerate(data):
            size = {"greet": 10, "birthday": 18}.get(act, 28)
            for i in range(2 if dev else size):
                idx = 10 + i if dev else (i + n) % 10
                msg = forms[idx].format(event)
                if dev:
                    ctx = [msg] if i == 0 or act == "greet" else [
                        "mind if i share something?", "by all means", msg]
                elif i < 10:
                    ctx = [msg]
                elif i < 20:
                    ctx = [*openers[(i + n * 3) % 10], msg]
                else:
                    # Use the simple statement rather than repeating an explicit request.
                    statement = forms[0].format(event)
                    tail = pending[act][i % 4]
                    if act in ("thanks", "forgive"):
                        reply = "you got it" if act == "thanks" else "no problem"
                        ctx = [statement, reply, tail] if i < 24 else [
                            *openers[i % 10], statement, reply, tail]
                    else:
                        ctx = [statement, "i'm listening", tail] if i < 24 else [
                            statement + ". " + tail, "of course", ["go on", "please", "ok", "yeah"][i % 4]]
                emit(dev, ctx, answers[2 if dev else (i + n + i // 10) % 2], act, focus, f"{act}-{idx}")


def cancellation(dev):
    endings = [
        "never mind", "nvm", "forget it", "actually don't", "wait no, skip it",
        "nah i'm good", "don't bother", "changed my mind", "let's drop it",
        "scratch that", "no thanks", "not anymore", "actually let's not",
    ]
    acknowledgements = [
        "no worries", "all good", "ok, i'll skip it", "sure, we can drop it",
        "alright, no problem", "sure, i'll leave it", "gotcha, i'll leave it there",
    ]
    for k, key in enumerate(keys):
        for i in range(1 if dev else len(endings)):
            kind = kinds[(i + k) % len(kinds)]
            ask = request(kind, key, k + i, dev)
            if dev:
                stop = ["let's leave that alone", "on second thought, pass", "cancel that please"][k % 3]
                ctx = [ask, "i've got something for you", stop]
            else:
                ctx = [ask, bridges[(k + i * 5) % len(bridges)][0], endings[i]]
                if (i + k) % 3 == 0:
                    ctx = [ask, "sure", "hold on", "ok", endings[i]]
            emit(dev, ctx, rng.choice(["sure, consider it dropped", "ok, we can move on", "fine by me, skipping it"] if dev else acknowledgements), "cancel", "none", f"cancel-{i}")


# Open requests have no user-specified topic. Give an actual example
# instead of asking the user to choose a subject for it.
open_requests = {
    "poem": [
        "write a haiku", "can you do a haiku?", "haiku please", "make me a short haiku",
        "let's hear a haiku", "i'd love a haiku", "can i get a haiku?",
        "give me a haiku about anything", "i'm in the mood for a haiku",
        "got a haiku for me?", "come up with a haiku", "a haiku if you don't mind",
    ],
    "joke": [
        "tell me a joke", "make me laugh", "know any jokes?", "got a funny joke?",
        "tell me something funny", "give me a bad joke", "joke please",
        "what's your best joke?", "cheer me up with a joke", "one quick joke pls",
        "i could do with a laugh", "let me hear one of your jokes",
    ],
    "question": [
        "ask me a question", "ask me something", "ask me anything", "got a question for me?",
        "it's your turn to ask", "give me a random question", "what do you want to ask me?",
        "interview me", "ask me something fun", "you ask the next question",
        "what's one thing you'd ask me?", "pick something to ask me about",
    ],
    "story": [
        "tell me a story", "make up a short story", "got a story for me?",
        "i want a bedtime story", "tell me a little tale", "give me a tiny story",
        "write a short story about anything", "invent a story", "story time pls",
        "tell me something made up", "could you spin me a tale?", "let's have a little story",
    ],
    "guess": [
        "guess what i drew", "can you guess what i'm thinking of?", "guess what i just saw",
        "take a guess at what i'm drawing", "guess what i'm looking at",
        "guess what's on my screen", "what do you think i'm sketching?",
        "guess what my wallpaper is", "guess what's in my photo", "try guessing what i painted",
        "take a shot at what's in my picture", "wanna guess what's on my poster?",
    ],
}


def unbound(dev):
    for j, (kind, forms) in enumerate(open_requests.items()):
        for i in range(4 if dev else 52):
            key = keys[(i * 7 + j) % len(keys)]
            idx = (10 + i % 2) if dev else i % 10
            msg = forms[idx]
            if dev:
                ctx = [msg] if i < 2 else [msg, *dev_bridges[(i + j) % len(dev_bridges)]]
            elif i < 10:
                ctx = [msg]
            elif i < 42:
                ctx = [msg, *bridges[(i + j) % len(bridges)]]
            else:
                ctx = [msg, *long_bridges[(i + j) % len(long_bridges)]]
            if kind == "guess":
                obj = topics[key]["name"]
                answer = ("could it be {}?" if dev else ["is it {}?", "maybe {}?", "i'm guessing {}", "hmm, {}?"][i % 4]).format(obj)
            else:
                answer = respond(kind, key, i + j, dev)
            emit(dev, ctx, answer, kind, "none", f"open-{kind}-{idx}")



# A separate set of completions for the held-out request forms. Keep each
# subject's rhyme, joke, question, guess, story and tip in the same order.
extra = {}
for line in """
rain/rain on the street | little drums under my feet/my umbrella and i broke up. too many issues opening up./what does rain sound like from your room?/danced in it a bit?/a cloud followed me home. i let it water my plants./draw the view through the wet glass.
cat/cat on my lap | there goes my plan for a nap/what's a cat's favorite key? paws./would you let a cat sleep on your pillow?/in a shoebox?/my cat learned to text. all he sent was a photo of his empty bowl./put a crumpled paper ball in a box for them to bat around.
dog/dog at the door | begging to run just once more/my dog learned to shake. now he thinks every treat is a business deal./do you like floppy ears or pointy ones?/a soggy newspaper?/the puppy barked at his reflection. it wagged back a second too late./take shots in soft light near a window.
moon/moon shining bright | save me a spot up there tonight/the moon applied to be a lamp. only took night shifts./what do you think the moon would sound like if it sang?/'midnight glow'?/the moon sent me a postcard. the stamp was a tiny blue earth./use a soft pencil to shade the craters.
coffee/coffee at dawn | where has my sleep gone/my mug joined a dating app. looking for a strong brew./what's the best coffee you've ever had?/a splash of caramel?/i ordered a black coffee. the barista poured me a cup of midnight./try a dusting of cocoa on top.
snow/soft flakes in flight | the road disappears into white/my snowman moved into the freezer. rent was pretty chill./what's your favorite thing about a snow day?/a miniature castle?/a snowflake landed on my nose. for a second i could hear the clouds./give it a crown made of twigs.
sea/sea turning gray | take all my worries away/the ocean's got a great memory. it never forgets to wave back./what would you pack for a day by the ocean?/a smooth pebble shaped like a heart?/the tide went out and forgot to come back. a crab went to fetch it./use a dry brush for the sea foam.
train/through wind and rain | home on the midnight train/my train tried standup. nobody liked the long stops between jokes./which snack belongs on every train ride?/a water bottle?/a passenger stepped off at spring. i stayed on until autumn./pick a window seat and write down the funniest town names.
code/code in my head | bugs in my bed/my loop started a podcast. every episode is the same./what language do you reach for first?/a sneaky extra space?/i ran the script twice. the second time it asked how my day was./make a tiny timer for your desktop.
robot/robot so small | still you can carry it all/my robot's favorite meal is a microchip sandwich./would you trust a robot to pick your outfits?/draws little circles?/the robot dreamed of sheep. in the morning its charger was covered in wool./what about naming it pixel?
bread/crumbs on the floor | i'm going back for some more/my loaf keeps winning at poker. always has plenty of dough./do you like a crunchy crust?/avocado and pepper?/i cut open a loaf and found a room. a mouse was setting the table./try making french toast with it.
music/notes in the air | my feet dance under the chair/my drum kit keeps getting into trouble. can't stop hitting things./what instrument would you put in every song?/a ukulele?/a tune slipped out of my headphones. everyone on the bus started humming./check the credits on a song you like and follow the producer.
book/page after page | a whole world fits on a stage/my novel took a vacation. it needed a break between chapters./what kind of book keeps you up late?/a train ticket?/the last page was blank. when i closed the book my story began./set aside ten minutes before bed for a chapter.
game/one last round | feet barely touching the ground/my game asked if i wanted to save. i said yes and it opened a bank account./what game has the best soundtrack?/a rhythm game?/the final boss put down his sword. we played cards until sunrise./how about a game where you deliver mail to space stations?
plant/roots in the ground | leaves reaching all around/my plant joined a chat room. all it does is lurk and leaf./what's the coolest leaf shape you've seen?/a little succulent?/a vine snuck under my door. by morning it had left a flower on my desk./paint a different moon phase on each pot.
bike/wheels spinning fast | goodbye to the hill at last/my bike hates gossip. it always gets passed down the chain./do you like riding around at sunset?/a bright new seat cover?/i followed a trail of tire marks. at the end a bicycle was drawing circles./add colored beads to the spokes.
birds/high in the blue | two wings carry you/the bird choir broke up. too many tweets about it./what's the funniest bird sound you know?/a robin?/a bird dropped a seed in my pocket. i grew a tree for its next nest./try keeping a list of what you see on one short walk.
pizza/slice on my plate | too good to wait/my pizza started a band. the crust plays bass and the sauce jams./would you ever put fruit on a pizza?/peppers and onions?/the pizza arrived still singing. the delivery guy said it was an extra topping./try caramelized onions with goat cheese.
tea/tea after three | save a warm cup for me/my tea bag asked for a break. the working conditions were steep./what tea smells best to you?/a cup of earl grey?/i stirred my tea the wrong way. the morning started over./try a twist of orange peel.
stars/stars burning white | little pinholes in the night/the stars opened a hotel. the reviews were stellar./where's the clearest night sky you've seen?/a hill overlooking town?/i connected the stars with a pencil. the sky drew a line back to me./pick a night with very little moonlight.
""".strip().splitlines():
    subject, *values = line.split("/")
    assert len(values) == 6
    extra[subject] = dict(zip(("rhyme", "joke", "question", "guess", "story", "advice"), values))
assert extra.keys() == topics.keys()


def generate():
    for dev in (False, True):
        creative(dev)
        interpersonal(dev)
        cancellation(dev)
        unbound(dev)


for line in """
rain/my weather app just says 'look outside'. finally an accurate forecast./the rain spelled my name on the glass. i waved and the sun came out.
cat/my cat joined a startup. he's head of purrformance./my cat stole a sock each night. i found her kittens tucked inside them.
dog/my dog thinks i'm a genius. i keep finding the ball he just lost./my dog hid a bone in the garden. a tree grew there and barked all night.
moon/the moon's a terrible roommate. always out all night./someone left the moon on all day. the stars sent a bill.
coffee/my coffee tried standup. it was a pretty dark roast./i spilled coffee on a map. a sleepy village woke up.
snow/my snow shovel quit. said it was buried in work./i left a trail in the snow. by morning it led somewhere new.
sea/the sea opened a bakery. sells nothing but rolls./the sea returned my lost hat. a little fish had sewn up the hole.
train/trains hate arguments. everything goes off the rails./we took a train to nowhere. it was lovely there.
code/i wrote a function to find my keys. it returned null./the program asked for a name. i typed mine and it said 'same'.
robot/i told my robot to clean up my files. it brought a sponge./a robot learned to laugh. the factory had to stop making jokes.
bread/i asked for a bread pun. the baker said he'd have to roll one out./i baked a loaf for my neighbor. she returned the pan full of stars.
music/my phone learned the drums. now every call starts with a solo./i followed the music upstairs. the old piano was teaching itself a song.
book/my book got arrested. too many shady characters./i checked out a book about birds. it flew home on its own.
game/i asked my game for a hint. it said 'try winning'./the game asked me to name my rival. i typed monday.
plant/i asked my plant for advice. it told me to put down roots./my fern grew a new leaf every time i sang. i started a band.
bike/my bike wrote a memoir. it's all about the ups and downs./my bike bell rang by itself. a squirrel was asking for a ride.
birds/my bird learned to code. now all it does is tweet error messages./two birds made a nest in a clock. every hour they sang a duet.
pizza/my pizza has commitment issues. it keeps getting cold feet in the freezer./i baked a pizza for a ghost. only the crust was left by morning.
tea/my tea started a gossip column. it's always got something brewing./the kettle whistled a tune. my grandmother used to sing it.
stars/the stars threw a party. the sun showed up and everyone left./the stars shuffled into a question mark. i waved back just in case.
""".strip().splitlines():
    subject, joke, story = line.split("/")
    topics[subject]["joke"].append(joke)
    topics[subject]["story"].append(story)


def validate():
    train, dev = rows
    assert (len(train), len(dev)) == (8000, 460)
    for field in ("answer", "family"):
        assert {r[field] for r in train}.isdisjoint(r[field] for r in dev)
    assert {x for r in train for x in r["context"]}.isdisjoint(
        x for r in dev for x in r["context"])
    assert len({r["act"] for r in train + dev}) <= 20
    for row in train + dev:
        reply = row["answer"]
        assert re.fullmatch("[a-z]+", row["act"])
        if row["act"] in ("poem","rhyme"):
            assert reply.count(" | ") == (1 if "-rhyme-" in row["family"] else 2)
        assert len(reply) < 110


def main():
    generate()
    validate()
    for directory, data in zip(("corpus", "dev"), rows):
        path = Path(directory) / "acts.jsonl"
        path.parent.mkdir(exist_ok=True)
        rng.shuffle(data)
        with path.open("w", encoding="utf-8") as out:
            for row in data:
                print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=out)
        print(path, len(data), dict(Counter(r["act"] for r in data)))


if __name__ == "__main__":
    main()
