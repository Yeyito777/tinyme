"""Deterministic, hand-authored synthetic chat probes. Run with Python 3."""
from collections import Counter
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parents[1] / "eval" / "heldout.jsonl"
rows = []


def add(group, context, accept, reject):
    rows.append(dict(group=group, context=context, accept=accept.split(), reject=reject.split()))


# Each pair contrasts two plausible answers. Rotate the requested position.
pairs = [
    ("kiwi", "mango"), ("silver", "gold"), ("tulip", "rose"), ("jazz", "rock"),
    ("lemon", "lime"), ("cricket", "tennis"), ("maple", "pine"), ("violet", "teal"),
    ("piano", "flute"), ("mint", "ginger"), ("canvas", "silk"), ("train", "ferry"),
    ("copper", "steel"), ("salsa", "tango"), ("peach", "plum"), ("soup", "salad"),
    ("cedar", "oak"), ("thunder", "rain"), ("otter", "rabbit"), ("ruby", "opal"),
    ("chess", "poker"), ("honey", "sugar"), ("eagle", "raven"), ("beach", "forest"),
]

for i, (left, right) in enumerate(pairs):
    a, b = (left, right) if i % 4 in (0, 3) else (right, left)
    # Vary the target within each pair across tasks.
    a, b = (left, right) if i % 4 in (1, 2) else (right, left)
    position = "first" if left == a else "second"
    add("copy", [
        [f"send me just the bit in brackets [{a}]"],
        ["mic check?", "ready", f"echo this word exactly please: {a}"],
        [f"my test string is '{a}'. can you type it back?"],
        [f"copy the uppercase word from this line: {a.upper()} {b}"],
        ["can we try a quick repeat game?", "sure, go ahead", f"say {a} back to me"],
        [f"i need a plain text copy of the word between the stars: *{a}*"],
    ][i // 4], a, b)

    add("choices", [
        [f"{left} or {right}? reply with the {position} one"],
        [f"options are {left} and {right}.", "which should i go with?", f"pick the {position} option and tell me its name"],
        [f"the list goes {left}, {right}. what's item {'one' if left == a else 'two'}?"],
        [f"choose between {left} and {right}. skip {b}. which one stays?"],
        [f"left button says {left}, right button says {right}. read the {'left' if left == a else 'right'} button to me"],
        [f"we can have {left} or {right}", "any preference?", f"anything except {b}. what's left?"],
    ][i // 4], a, b)

    a, b = (left, right) if i % 4 in (0, 2) else (right, left)
    add("recall", [
        [f"my locker label is {a}", "got it", "i'm at the gym now", "have fun!", "what label do i look for again?"],
        [f"i named my playlist {a}", "nice name", f"my album is called {b}", "cool", "what was my playlist called?"],
        [f"remember {a} for later", "okay", "you still there?", "yep", "what word did i ask you to remember?"],
        [f"i wrote {b} on the box and {a} on the bag", "okay", "what did i write on the bag?"],
        [f"our team name is {a}", "sounds good", "we play at noon", "good luck", "remind me of our team name?"],
        [f"today's secret word is {a}", "i'll remember", f"yesterday it was {b}", "right", "tell me today's word"],
    ][i // 4], a, b)

    a, b = b, a
    add("corrections", [
        [f"put me down for {b}", "done", f"wait i meant {a}", "updated", "what am i down for now?"],
        [f"my nickname is {b}. sorry typo, it's {a}. what's my nickname?"],
        [f"let's call the file {b}", "okay", f"rename it to {a} please", "sure", "what's the current file name?"],
        [f"we picked {b} at first", "and now?", f"we switched to {a}. what did we end up picking?"],
        [f"the answer is {a}, not {b}. just give me the correct answer"],
        [f"i thought the sign said {b}", "did you check?", f"yeah it actually says {a}", "ah okay", "what does the sign really say?"],
    ][i // 4], a, b)

    first, second = [
        ("maya", "leo"), ("finn", "zoe"), ("iris", "ben"), ("omar", "nia")
    ][i % 4]
    a, b = (left, right) if (i + i // 4) % 2 else (right, left)
    who = first if left == a else second
    add("two_people", [
        [f"{first} likes {left} and {second} likes {right}. what does {who} like?"],
        [f"{first} picked {left}", "and the other person?", f"{second} picked {right}", "got it", f"what did {who} pick?"],
        [f"{left} belongs to {first}. {right} belongs to {second}. which one belongs to {who}?"],
        [f"{first} wrote {left} on a card", "okay", f"{second} wrote {right} on another card. what did {who} write?"],
        [f"the votes were {first} for {left} and {second} for {right}", "a tie then", f"which option did {who} vote for?"],
        [f"{first} has the code word {left}", "gotcha", f"{second} has the code word {right}", "all set", f"what's the code word for {who}?"],
    ][i // 4], a, b)


for prompt, accept, reject in [
    ("hey there!", "hey hi hello yo howdy", "bye goodbye"),
    ("good morning!", "morning hey hello hi", "night goodbye"),
    ("okay i'm heading to bed, goodnight", "night goodnight sleep dreams rest", "morning"),
    ("gotta run, see you later", "bye goodbye later see care cya", "hello morning"),
    ("thanks so much for helping me out", "welcome problem worries anytime pleasure glad course happy", "sorry condolences"),
    ("sorry i'm a bit late", "okay ok fine worries problem good alright cool", "congratulations"),
    ("how are you doing today?", "good great fine well okay ok alright pretty doing happy", "bye"),
    ("what's up?", "much nothing hey hi chilling just up", "goodbye"),
    ("it's my birthday today!", "happy birthday congrats congratulations enjoy", "sorry condolences"),
    ("i finally passed my driving test!", "congrats congratulations awesome amazing nice great yay proud well fantastic", "sorry condolences failed"),
    ("my dog passed away yesterday", "sorry sad condolences loss heartbreaking awful heart hugs", "congrats congratulations awesome"),
    ("i lost my wallet on the bus :(", "sorry sucks awful oh hope frustrating rough lost", "congrats awesome"),
    ("i'm exhausted and can barely keep my eyes open. any advice?", "sleep nap rest bed break", "run sprint"),
    ("i'm really thirsty, what should i do?", "water drink hydrate sip", "sleep nap"),
    ("i'm starving. any ideas?", "eat food snack lunch dinner breakfast sandwich pizza cook meal", "sleep nap"),
    ("it's pouring out, what should i bring to stay dry?", "umbrella raincoat jacket poncho", "sunscreen sunglasses"),
    ("my hands are freezing outside, what should i wear on them?", "gloves mittens", "sandals shoes"),
    ("what sound does a cat make?", "meow meows miaow purr purrs", "woof bark"),
    ("what does a dog say?", "woof bark barks arf ruff", "meow miaow"),
    ("quick, what color is a clear daytime sky?", "blue", "green red"),
    ("what's the day after friday?", "saturday sat", "thursday sunday"),
    ("what's the opposite of hot?", "cold cool", "warm heat"),
    ("hey, is two plus two four?", "yes yeah yep correct right sure absolutely four true", "no nope false"),
    ("can a penguin fly through the air like a sparrow?", "no nope cannot flightless unable not", "yes yep yeah"),
]:
    add("casual", [prompt], accept, reject)


def main():
    assert len(rows) == 144 and set(Counter(r["group"] for r in rows).values()) == {24}
    assert len({tuple(r["context"]) for r in rows}) == len(rows)
    for row in rows:
        assert len(row["context"]) % 2 and all(row["context"])
        good, bad = row["accept"], row["reject"]
        assert good and bad and set(good).isdisjoint(bad)
        assert all(re.fullmatch(r"[a-z]+", word) for word in good + bad)
    OUT.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    main()
