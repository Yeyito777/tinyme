"""Build the original-versus-final choice diagnostic with Python 3."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

OUTPUT = Path(__file__).with_name("cases.jsonl")
COLORS = "blue green red black white orange yellow pink purple gray brown".split()

# Each setup ends with a bot turn. The question fields are original, then final.
# The user introduces each choice in chronological order: x, m, y.
FAMILIES = {
    "walls": (
        (
            "At first I picked {x} for the walls. I switched to {m}, then settled on {y}.",
            "Got it. What would you like to check?",
        ),
        "What color did I pick first?",
        "What color did I settle on?",
    ),
    "scarf": (
        (
            "I ordered the {x} scarf.",
            "Did you keep that order?",
            "No. I changed it to the {m} one, then confirmed the {y} one instead.",
            "Thanks for the update.",
        ),
        "Which color was in my original order?",
        "Which color was in my final order?",
    ),
    "bike": (
        (
            "My bike was going to be {x} until I chose {m} instead. In the end I went with {y}.",
            "Sounds like you gave it some thought.",
        ),
        "What color was the bike going to be at first?",
        "What color did I end up going with?",
    ),
    "ribbon": (
        (
            "For the ribbon, {x} won the first vote and {m} won the second.",
            "Was that the last vote?",
            "No. We voted once more and went with the winner, {y}.",
            "I see.",
        ),
        "Which color won the first vote?",
        "Which color won the last vote?",
    ),
    "logo": (
        (
            "My first choice for the logo was {x}. Next I went with {m}. For the version I approved, I picked {y}.",
            "I'll keep track of those versions.",
        ),
        "What was my first color choice for the logo?",
        "What was my final color choice for the logo?",
    ),
    "frosting": (
        (
            "I asked for {x} frosting on the cake.",
            "How was the cake?",
            "Great! I changed the color to {m}, then to {y}. It came out just right.",
            "Glad you liked it!",
        ),
        "What color frosting did I request first?",
        "What color frosting did I get in the end?",
    ),
    "jerseys": (
        (
            "We picked {x} for our jerseys, then switched to {m}.",
            "Did you order that color?",
            "No, we changed our minds and ordered {y}.",
            "Understood.",
        ),
        "What was our original jersey color choice?",
        "What jersey color did we order?",
    ),
    "phone": (
        (
            "I put the {x} phone case in my cart, replaced it with the {m} one, then swapped that for the {y} one and checked out.",
            "I follow.",
        ),
        "Which color did I add to my cart first?",
        "Which color did I buy?",
    ),
    "snack": (
        (
            "I chose the {x} for a snack.",
            "Is that what you ate?",
            "I traded it for the {m}, then traded again for the {y}. I ate that last one.",
            "Got it.",
        ),
        "Which fruit did I choose to begin with?",
        "Which fruit did I end up eating?",
    ),
    "music": (
        (
            "I signed up for {x} lessons. After switching to {m}, I changed my mind once more and settled on {y} lessons.",
            "Sounds like a big decision.",
        ),
        "Can you remind me which instrument I signed up for first?",
        "Can you remind me which instrument I settled on?",
    ),
    "ride": (
        (
            "We planned to take the {x} into town, then opted for the {m}.",
            "How did you get there?",
            "We switched again and took the {y}.",
            "I see.",
        ),
        "What did we originally plan to take?",
        "What did we actually take?",
    ),
    "drink": (
        (
            "When I ordered lunch, I asked for {x} to drink, changed it to {m} and finally decided on {y}.",
            "That's quite a few changes!",
        ),
        "Which drink did I request at the start?",
        "Which drink was my final choice?",
    ),
    "toy": (
        (
            "I first picked the {x} as a gift.",
            "What did you buy?",
            "I switched to the {m}, then swapped it for the {y} and paid.",
            "Hope they like it!",
        ),
        "Which toy was I going to give at first?",
        "Which toy did I pay for?",
    ),
    "photo": (
        (
            "I chose a photo of a {x} for the cover. I replaced it with one of a {m} before settling on a picture of a {y}.",
            "That sounds like a fun project.",
        ),
        "What animal was in my first choice of photo?",
        "What animal was in my final choice of photo?",
    ),
    "soup": (
        (
            "We planned to serve {x} soup.",
            "Did the menu change?",
            "Twice. We chose {m} soup instead, then settled on {y} soup and served it.",
            "I see.",
        ),
        "What soup did we plan to serve first?",
        "What kind of soup did we serve?",
    ),
    "packing": (
        (
            "I had room for one more thing. I packed my {x}, swapped it for my {m}, then replaced that with my {y} and closed the bag.",
            "All packed, then!",
        ),
        "Which of those items did I pack first?",
        "Which item did I keep in the bag?",
    ),
}

OTHER = {
    "snack": "apple pear peach banana",
    "music": "piano guitar violin flute",
    "ride": "bus train tram ferry",
    "drink": "water milk juice tea",
    "toy": "doll truck robot kite",
    "photo": "cat dog bird horse",
    "soup": "tomato chicken potato mushroom",
    "packing": "sweater scarf jacket hat",
}


def choices(name, index):
    if name in OTHER:
        words = OTHER[name].split()
        offsets = (0, 1, 3) if index % 2 else (0, 3, 2)
        return "other", [tuple(words[(i + j) % 4] for j in offsets) for i in range(4)]
    # Walk the palette with different steps for different stories.
    return "colors", [
        tuple(COLORS[(4 * index + i + j * (index + 1)) % len(COLORS)] for j in range(3))
        for i in range(4)
    ]


def generate():
    for index, (name, (setup, first, last)) in enumerate(FAMILIES.items()):
        group, triples = choices(name, index)
        for i, (x, m, y) in enumerate(triples):
            turns = [s.format(x=x, m=m, y=y) for s in setup]
            versions = [(first, x, y), (last, y, x)]
            if (i + index) % 2:
                versions.reverse()
            for question, answer, foil in versions:
                yield dict(pair=f"{name}-{i + 1}", family=name, group=group,
                           context=turns + [question], accept=[answer], reject=[foil])


def words(text):
    return re.findall(r"[a-z]+", text.lower())


def check(rows):
    assert len(rows) == 128
    assert len(FAMILIES) == 16 and len(OTHER) == 8 and OTHER.keys() <= FAMILIES.keys()
    assert Counter(r["group"] for r in rows) == {"colors": 64, "other": 64}
    assert Counter(r["family"] for r in rows) == {name: 8 for name in FAMILIES}
    assert len({tuple(r["context"]) for r in rows}) == 128
    pairs = set()
    first_rows = defaultdict(Counter)
    lengths = []
    for a, b in zip(rows[::2], rows[1::2]):
        assert a["pair"] not in pairs
        pairs.add(a["pair"])
        assert all(a[k] == b[k] for k in ("pair", "family", "group"))
        name = a["family"]
        setup, original, final = FAMILIES[name]
        assert a["group"] == ("other" if name in OTHER else "colors")
        candidates = set(OTHER[name].split() if name in OTHER else COLORS)
        assert a["context"][:-1] == b["context"][:-1]
        assert {a["context"][-1], b["context"][-1]} == {original, final}
        assert original != final
        assert a["accept"] == b["reject"] and b["accept"] == a["reject"]
        first_rows[name][a["context"][-1] == original] += 1
        for row in (a, b):
            assert set(row) == {"pair", "family", "group", "context", "accept", "reject"}
            assert all(isinstance(row[k], str) and row[k] for k in ("pair", "family", "group"))
            for key in ("accept", "reject"):
                assert isinstance(row[key], list) and len(row[key]) == 1
                assert re.fullmatch("[a-z]+", row[key][0])
            c = row["context"]
            assert isinstance(c, list) and len(c) in (3, 5) and len(c) == len(setup) + 1
            assert all(isinstance(s, str) and s.isascii() and s.isprintable()
                       and s[0].isupper() and s[-1] in ".!?" for s in c)
            assert c[-1].endswith("?")
            lengths.append(sum(len(s) + 5 for s in c))
            assert lengths[-1] <= 220, (name, lengths[-1])
            assert not candidates.intersection(words(" ".join(c[1::2] + [c[-1]])))
            tokens = words(" ".join(c))
            ordered = [t for t in tokens if t in candidates]
            assert len(ordered) == len(set(ordered)) == 3
            x, m, y = ordered
            assert c[:-1] == [s.format(x=x, m=m, y=y) for s in setup]
            assert all(tokens.count(w) == 1 for w in (x, m, y))
            expected = (x, y) if c[-1] == original else (y, x)
            assert (row["accept"][0], row["reject"][0]) == expected
    assert len(pairs) == 64
    assert all(first_rows[name] == {True: 2, False: 2} for name in FAMILIES)
    print(f"Passed: {len(rows)} rows, {len(pairs)} pairs, {len(first_rows)} families, "
          f"maximum length {max(lengths)} including overhead.")


if __name__ == "__main__":
    data = "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in generate())
    check([json.loads(line) for line in data.splitlines()])
    OUTPUT.write_text(data, encoding="ascii")
    assert OUTPUT.read_bytes() == data.encode("ascii")
