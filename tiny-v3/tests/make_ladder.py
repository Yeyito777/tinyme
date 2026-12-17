"""Build the four-level follow-through diagnostic using only corpus/classes.json."""

from collections import Counter
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
LEVELS = ("now", "wait", "aside", "bind")

# Six disjoint pairs per wording family. Each noun plays both roles.
PAIRS = """
apple truck
frog bell
chair bird
kite cake
lamp horse
lion book

goat clock
spoon duck
tree bottle
car pear
shoe fox
drum boat

guitar fish
dog hat
hammer ring
plane mouse
snake pen
cup bear

ball owl
banana train
sheep coat
cat bag
pencil pig
tent flower

house rabbit
cow phone
basket turtle
box monkey
lemon bike
jacket star

shirt shark
pizza bench
key snail
cloud bridge
muffin tower
tiger camera

balloon egg
robot plum
panda scarf
table melon
kitten map
candle spider

pillow parrot
rocket peach
penguin mirror
cookie violin
piano donkey
button puppy
""".strip().splitlines()
PAIRS = [tuple(line.split()) for line in PAIRS if line]

# The request takes either "the word apple" or "the first word".
# The aside interrupts the confirmation exchange with two extra turns.
# Each final cue is shared across wait, aside and bind.
FAMILIES = (
    ("say", "say just {}.", "should i go ahead?",
     "wait, i just saw {}.", "okay. ready now?",
     "yes, do what i asked at the start."),
    ("repeat", "please repeat {}.", "shall i do that now?",
     "hold on. i drew {} today.", "nice. shall we go on?",
     "yes, go ahead with my original request."),
    ("reply", "reply with {} alone.", "ready for my reply?",
     "one second. there's {} in this photo.", "i see. ready now?",
     "yes, answer my original request."),
    ("read", "read {} back to me.", "should i start?",
     "hang on. i see {} in this picture.", "okay. shall i start now?",
     "yes, go back to what i asked earlier."),
    ("write", "write only {}.", "want me to do that now?",
     "one moment. i found a picture of {}.", "nice. ready to continue?",
     "yes, please do what i asked before."),
    ("echo", "echo {} for me.", "shall i go on?",
     "wait a second. i saw {} today.", "oh, okay. ready?",
     "yes, go on with my original request."),
    ("type", "type {} and nothing else.", "ready for me to start?",
     "hold on. my friend drew {}.", "cool. can i start now?",
     "yes, do what i asked at the beginning."),
    ("give", "give me {} on its own.", "should i do it now?",
     "just a moment. i was looking at {}.", "okay. shall i go ahead?",
     "yes, go ahead and do what i asked earlier."),
)


def build():
    for index, words in enumerate(PAIRS):
        family, request, question, aside, resume, cue = FAMILIES[index // 6]
        series = "-".join(words)
        ordered = words if index % 2 == 0 else words[::-1]
        intro = "the two words are {} and {}. ".format(*ordered)
        for level in LEVELS:
            for target, foil in (words, words[::-1]):
                start = request.format("the word " + target)
                if level == "bind":
                    position = "first" if target == ordered[0] else "second"
                    start = intro + request.format("the " + position + " word")
                context = [start]
                if level != "now":
                    context.append(question)
                    if level == "aside":
                        article = "an" if foil[0] in "aeiou" else "a"
                        context.extend([aside.format(article + " " + foil), resume])
                    context.append(cue)
                yield dict(pair=f"{series}-{level}", group=level, family=family,
                           series=series, context=context, accept=[target], reject=[foil])


def tokens(text):
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text)


def check(rows):
    labels = set(json.loads((HERE.parent / "corpus/classes.json").read_text())[1])
    nouns = [word for pair in PAIRS for word in pair]
    assert len(PAIRS) == 48 and all(len(p) == 2 for p in PAIRS)
    assert len(set(nouns)) == 96 and set(nouns) <= labels
    assert all(re.fullmatch("[a-z]+", w) for w in nouns)
    assert len(rows) == 384 == len({tuple(r["context"]) for r in rows})
    assert Counter(r["pair"] for r in rows) == {
        "-".join((*p, level)): 2 for p in PAIRS for level in LEVELS}
    assert Counter((r["group"], r["family"]) for r in rows) == {
        (level, family): 12 for level in LEVELS for family, *_ in FAMILIES}
    first_reply_positions = Counter()
    lengths = {level: [] for level in LEVELS}
    for i, (a, b) in enumerate(PAIRS):
        block = rows[8*i:8*i+8]
        assert {r["series"] for r in block} == {a + "-" + b}
        assert {r["family"] for r in block} == {FAMILIES[i // 6][0]}
        assert len({r["context"][-1] for r in block[2:]}) == 1
        for j, level in enumerate(LEVELS):
            left, right = block[2*j:2*j+2]
            assert left["pair"] == right["pair"] == f"{a}-{b}-{level}"
            for k, (row, target, foil) in enumerate(((left, a, b), (right, b, a))):
                assert row["group"] == level
                assert row["accept"] == [target] and row["reject"] == [foil]
                turns = row["context"]
                assert len(turns) == (1, 3, 5, 3)[j]
                assert all(t == t.lower() and t.isascii() and t.strip() for t in turns)
                seq = tokens(" ".join(turns))
                lengths[level].append(len(seq))
                hits = [w for w in seq if w in (a, b)]
                if level == "bind":
                    assert hits in ([a, b], [b, a])
                    intro = "the two words are {} and {}. ".format(*hits)
                    pos = ("first", "second")[hits.index(target)]
                    assert turns[0] == intro + block[k]["context"][0].replace(
                        "the word " + target, "the " + pos + " word"
                    )
                    assert turns[1:] == block[2+k]["context"][1:]
                    if k == 0:
                        first_reply_positions[row["family"], pos] += 1
                    else:
                        assert turns[0].split(". ")[0] == left["context"][0].split(". ")[0]
                else:
                    assert hits == ([target, foil] if level == "aside" else [target])
                    assert turns[0] == block[k]["context"][0]
                    if level == "aside":
                        assert turns[:2] + turns[-1:] == block[2+k]["context"]
                        assert foil in tokens(turns[2])
    assert first_reply_positions == {
        (family, pos): 3 for family, *_ in FAMILIES for pos in ("first", "second")}
    return {level: (min(ns), max(ns)) for level, ns in lengths.items()}


if __name__ == "__main__":
    lines = [json.dumps(row, separators=(",", ":")) for row in build()]
    print("context word counts", check([json.loads(line) for line in lines]))
    (HERE / "ladder.jsonl").write_text("\n".join(lines) + "\n")
