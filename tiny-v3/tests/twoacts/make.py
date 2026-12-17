"""Generate matched conversations about choosing one of two requests."""

import json
import re
from collections import Counter
from itertools import combinations, product
from pathlib import Path

KEYS = dict(poem="haiku", joke="joke", question="question", guess="guess",
            advice="advice", story="story")

# For each combination, the first four offers are for selection and the
# last four for cancellation. The wording fixes the order in each offer.
OFFERS = """
cats | could you write a haiku about my cat or tell me a joke about her?
rain | tell me a joke about the rain or write a haiku about it.
robots | can you tell a robot joke or write a robot haiku?
snow | how about a haiku about snow or a joke about snowmen?
ducks | tell me a joke about ducks or write a haiku about a duck pond.
pizza | could you write a haiku about pizza or tell me a pizza joke?
school | i want a haiku about school or a joke about teachers.
frogs | how about a frog joke or a haiku about frogs?

dogs | write a haiku about dogs or ask me a question about my dog.
music | can you ask me a question about music or write a haiku about it?
books | ask me a question about my favorite book or write a haiku about reading.
summer | how about a summer haiku or a question about my summer plans?
home | could you ask me a question about my hometown or write a haiku about home?
trees | write a haiku about trees or ask me a question about the tree in my yard.
beach | can you write a beach haiku or ask me a question about the beach?
space | ask me a question about space or write a haiku about the moon.

kitten | i got a kitten. write a haiku about her or guess her name.
cake | i baked a cake. can you guess the flavor or write a haiku about cake?
ocean | i'm at the beach. guess what i found in the sand or write a haiku about the sea.
garden | i planted some seeds. write a haiku about spring or guess what i'm growing.
lunch | can you guess what's in my lunch box or write a haiku about lunch?
train | i'm on a train. write a haiku about the ride or guess where i'm going.
snow | it snowed last night. write a haiku about snow or guess how much we got.
bird | a bird just landed by me. guess what kind or write a haiku about it.

rain | i'm walking home in the rain. write a haiku about it or give me advice on staying dry.
puppy | can you give me advice on training my puppy or write a haiku about him?
sleep | i can't sleep. give me advice on nodding off or write a haiku about night.
roses | write a haiku about roses or give me advice on growing them.
running | could you give me advice on running a 5k or write a haiku about running?
school | i start school tomorrow. write a haiku about it or give me advice on fitting in.
camping | can you write a haiku about camping or give me advice on picking a campsite?
piano | give me advice on learning piano or write a haiku about playing it.

fox | write a haiku about a fox or tell me a story about one.
moon | could you tell me a story about the moon or write a haiku about it?
ghost | how about a ghost story or a haiku about a haunted house?
sea | can you write a haiku about the sea or tell me a story about a sailor?
winter | tell me a story about winter or write a haiku about a frosty morning.
dragon | i'd like a dragon haiku or a story about a baby dragon.
forest | write a haiku about the woods or tell me a story set there.
stars | how about a bedtime story about the stars or a haiku about them?

football | tell me a football joke or ask me a question about my team.
dinosaurs | could you ask me a question about dinosaurs or tell me a dinosaur joke?
cooking | ask me a question about cooking or tell me a joke about chefs.
school | can you tell me a school joke or ask me a question about my class?
pets | ask me a question about my pets or tell me a joke about pets.
chess | how about a chess joke or a question about how i play?
planes | tell me a joke about planes or ask me a question about flying.
movies | can you ask me a question about movies or tell me a joke about actors?

dog | my dog stole something. tell me a dog joke or guess what he took.
football | we just played football. can you guess the score or tell me a football joke?
birthday | it's my birthday. guess my age or tell me a birthday joke.
fishing | i went fishing. how about a fishing joke or a guess at what i caught?
pizza | can you guess my favorite pizza topping or tell me a pizza joke?
bus | my bus was late again. tell me a bus joke or guess how late it was.
parrot | my parrot can talk. tell me a parrot joke or guess his favorite word.
socks | guess what color my socks are or tell me a joke about socks.

cooking | tell me a cooking joke or give me advice on fixing salty soup.
date | could you give me advice for my date tonight or tell me a dating joke?
cat | give me advice on bathing my cat or tell me a cat joke.
test | i have a test tomorrow. tell me a joke about exams or give me advice on studying.
bike | can you give me advice on learning to ride a bike or tell me a bike joke?
garden | tell me a gardening joke or give me advice on keeping weeds out.
job | i have a job interview. how about a joke about interviews or some advice for mine?
guitar | give me advice on tuning my guitar or tell me a joke about guitar players.

pirates | can you tell me a pirate joke or a story about pirates?
bear | tell me a story about a bear or a joke about one.
robots | how about a story about a lost robot or a robot joke?
school | i'd like a joke about school or a story about a funny teacher.
penguins | could you tell me a penguin story or a joke about penguins?
space | tell me a joke about aliens or a story about an alien landing.
ghosts | can i get a ghost joke or a spooky story about a ghost?
monkeys | tell me a story about a clever monkey or a monkey joke.

book | i'm reading a book. ask me a question about it or guess the title.
pet | i have a pet. can you guess what kind or ask me a question about it?
music | i play an instrument. guess which one or ask me a question about music.
travel | i'm going on a trip. ask me a question about it or guess where i'm going.
sport | can you guess my favorite sport or ask me a question about sports?
painting | i just painted something. ask me a question about it or guess what it is.
family | ask me a question about my family or guess how many sisters i have.
fruit | i'm eating some fruit. guess which kind or ask me a question about it.

bread | ask me a question about baking or give me advice on making bread rise.
math | can you give me advice on learning fractions or ask me a math question?
dog | give me advice on walking my dog or ask me a question about him.
move | i'm moving soon. ask me a question about the move or give me advice on packing.
party | could you give me advice on planning my party or ask me a question about it?
swimming | ask me a question about swimming or give me advice on swimming faster.
plants | can you ask me a question about my plants or give me advice on watering them?
drawing | give me advice on drawing faces or ask me a question about my art.

islands | ask me a question about islands or tell me a story set on one.
magic | can you tell me a story about magic or ask me a question about it?
horses | tell me a horse story or ask me a question about riding horses.
castle | how about a question about castles or a story about a castle?
camp | tell me a story about summer camp or ask me a question about my time there.
rain | ask me a question about rainy days or tell me a story about one.
ocean | could you ask me a question about the ocean or tell me a story about a whale?
games | tell me a story about a video game or ask me a question about games.

keys | i lost my keys. guess where they are or give me advice on finding them.
race | i ran a 5k. give me advice on getting faster or guess my time.
puppy | i got a puppy. can you give me advice on training her or guess her breed?
cake | my cake came out flat. guess why or give me advice on fixing it next time.
guitar | i'm learning guitar. give me advice on practicing or guess what song i'm working on.
tomatoes | i'm growing tomatoes. guess how many i picked or give me advice on watering them.
school | i have a test soon. guess the subject or give me advice on studying.
gift | i got my dad a gift. can you give me advice on wrapping it or guess what it is?

rabbit | my rabbit got out. guess where he went or tell me a story about a runaway rabbit.
hike | i went hiking. tell me a story about a hike or guess what animal i saw.
dream | can you tell me a story about a dream or guess what i dreamed last night?
train | i'm on a train. guess my next stop or tell me a story about a train ride.
dog | i adopted a dog. tell me a story about a rescue dog or guess his name.
box | i found a box in the attic. guess what's inside or tell me a story about it.
zoo | i went to the zoo. guess my favorite animal or tell me a story about the zoo.
snow | tell me a story about a snow day or guess what i built in the snow.

friends | give me advice on making friends or tell me a story about a new friendship.
camping | can you tell me a camping story or give me advice on pitching a tent?
bike | tell me a story about a bike ride or give me advice on riding uphill.
school | give me advice for starting at a new school or tell me a story about a new kid.
baking | could you tell me a story about a baker or give me advice on baking cookies?
cat | give me advice on naming my cat or tell me a story about a cat with a funny name.
stage | i'm in a play. give me advice on stage fright or tell me a story about an actor.
beach | tell me a story about the beach or give me advice on building a sandcastle.
"""

# Each template refers to the option being kept (positive) or dropped (cancel).
PICKS = {
    "positive": (
        "let's do the {} one.",
        "the {} one please.",
        "i'll take the {} one.",
        "go with the {} one.",
        "just the {} one.",
        "i want the {} one.",
        "do the {} one for me.",
        "let's go with the {} option.",
    ),
    "cancel": (
        "skip the {} one and do the other.",
        "drop the {} one and go with the other.",
        "leave out the {} one and do the other.",
        "skip the {} option. do the other one.",
        "forget the {} option and do the other one.",
        "skip the {} one. let's do the other.",
        "drop the {} one. i'll take the other.",
        "leave the {} one out. go with the other.",
    ),
}

ASK = ("which one?", "which would you like?", "which one do you want?",
       "which should i do?", "which one sounds good?", "which do you prefer?")
READY = (
    ("okay. say when.", "go ahead."),
    ("ready?", "yep, go ahead."),
    ("should i start?", "yes, please."),
    ("okay. ready?", "go for it."),
    ("shall i start?", "yeah, go ahead."),
    ("got it. say when.", "now please."),
    ("ready to start?", "yep, go for it."),
)


def generate():
    blocks = OFFERS.strip().split("\n\n")
    for i, ((a, b), block) in enumerate(zip(combinations(KEYS, 2), blocks, strict=True)):
        for j, line in enumerate(block.splitlines()):
            topic, offer = line.split(" | ")
            group = "positive" if j < 4 else "cancel"
            first, second = (a, b) if j in (0, 3, 5, 6) else (b, a)
            pair = f"{a}-{b}-{group}-{j % 4 + 1}"
            ask = ASK[(i + j) % len(ASK)]
            ready, start = READY[(3 * i + j) % len(READY)]
            template = PICKS[group][(3 * i + j) % len(PICKS[group])]
            for side in (0, 1):
                target = (i + j // 2 + side) % 2
                ref = 1 - target if group == "cancel" else target
                choice = template.format(("first", "second")[ref])
                context = [offer, ask, choice, ready, start]
                yield dict(pair=pair, group=group, act=(first, second)[target],
                           context=context, topic=topic, first=first, second=second)


def check(rows):
    assert len(rows) == 240
    assert len({tuple(r["context"]) for r in rows}) == 240
    assert len({r["pair"] for r in rows}) == 120
    literals = {word: key for key, word in KEYS.items()}
    pattern = re.compile(r"\b(" + "|".join(literals) + r"|poem)\b")
    counts = Counter()
    for left, right in zip(rows[::2], rows[1::2], strict=True):
        for k in ("pair", "group", "topic", "first", "second"):
            assert left[k] == right[k]
        assert [i for i, (u, v) in enumerate(zip(left["context"], right["context"]))
                if u != v] == [2]
        assert left["act"] != right["act"]
        counts[left["group"], left["first"], left["second"], left["act"]] += 1
        for row in (left, right):
            assert set(row) == set("pair group act context topic first second".split())
            ctx = row["context"]
            assert len(ctx) == 5 and all(t and t == t.lower() for t in ctx)
            assert sum(len(t) + 4 for t in ctx) < 270
            acts = [row["first"], row["second"]]
            assert [literals[w] for w in pattern.findall(" ".join(ctx[::2]))] == acts, row
            assert not pattern.search(" ".join(ctx[1:]))
            ordinal, = re.findall(r"\b(first|second)\b", ctx[2])
            cancel = bool(re.search(r"\b(skip|drop|leave|forget)\b", ctx[2]))
            assert cancel == (row["group"] == "cancel")
            assert ("other" in ctx[2]) == cancel
            assert row["act"] == acts[int((ordinal == "second") != cancel)]
    expected = {(g, a, b, t) for g, a, b in product(PICKS, KEYS, KEYS)
                if a != b for t in (a, b)}
    assert set(counts) == expected and set(counts.values()) == {1}


if __name__ == "__main__":
    cases = list(generate())
    check(cases)
    Path(__file__).with_name("cases.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in cases), encoding="utf-8")
