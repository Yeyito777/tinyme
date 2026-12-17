"""Build and check the paired list-position diagnostic. Run with python3 make.py."""
from collections import Counter
import json
from pathlib import Path
import re

FOOD = set("candy chips toast popcorn cheese fruit bread rice soup salad pizza pasta cake fish apple pear".split())

# Each entry specifies the dialogue and four unordered pairs. The order of
# presentation changes within a pair, while the ordinal stays fixed.
FAMILIES = {
    "food-movie": (
        ["i'm picking a movie snack.",
         "what are the choices?",
         "{a} or {b}. i'll go with the {p} one.",
         "is that your final pick?",
         "yep. what snack did i pick? one word."],
        ["candy popcorn", "chips fruit", "cake candy", "popcorn chips"]),
    "food-breakfast": (
        ["breakfast options: {a}, {b}. i want the {p} one.",
         "made up your mind?",
         "yeah. what am i having for breakfast? one word."],
        ["toast fruit", "apple pear", "bread toast", "fruit bread"]),
    "food-lunch": (
        ["i'm ready to order lunch.",
         "what would you like?",
         "the menu lists {a} and {b}. i'll have the {p} one, please.",
         "sure about your order?",
         "yes. repeat my order in one word."],
        ["soup salad", "pizza pasta", "rice fish", "pasta soup"]),
    "food-side": (
        ["the sides are {a} and {b}, in that order. put me down for the {p} one.",
         "just to check, is that the side you want?",
         "it is. which side did i choose? just the name."],
        ["rice salad", "bread rice", "toast soup", "salad bread"]),
    "food-sweet": (
        ["i feel like something sweet.",
         "what sounds good?",
         "my choices are {a} and {b}. my pick is the {p} one.",
         "sticking with that?",
         "yeah. name my pick in one word."],
        ["cake pear", "apple candy", "pear candy", "fruit cake"]),
    "food-picnic": (
        ["i'm packing a picnic snack. my list is {a}, then {b}. i've picked the {p} item.",
         "is that settled?",
         "yep. what snack am i taking? one word, please."],
        ["cheese apple", "chips cheese", "cheese popcorn", "pear cheese"]),
    "food-dinner": (
        ["let's plan dinner.",
         "what's on the menu?",
         "{a} and {b} are the options. let's go with the {p}.",
         "so we're agreed on that?",
         "we are. what's for dinner? one word."],
        ["fish pasta", "pizza fish", "fish soup", "salad pizza"]),
    "food-hungry": (
        ["i'm hungry. two choices left: {a}, {b}. i'll eat the {p} one.",
         "sure about that?",
         "absolutely. which food did i choose? just one word."],
        ["popcorn cake", "toast pizza", "chips apple", "rice pasta"]),
    "things-drawing": (
        ["i'm about to draw something.",
         "what will you use?",
         "i've got a {a} and a {b}. i choose the {p} one.",
         "happy with that choice?",
         "yes. what will i draw with? one word."],
        ["pen pencil", "crayon marker", "pencil crayon", "marker pen"]),
    "things-walk": (
        ["for my walk i can wear a {a} or a {b}. i'm going with the {p} one.",
         "is that what you want to wear?",
         "yep. what did i choose to wear? just the word."],
        ["coat jacket", "hat scarf", "sweater hoodie", "coat sweater"]),
    "things-room": (
        ["i'm decorating my room.",
         "what are you adding next?",
         "here's my list: {a}, {b}. i'll add the {p} item next.",
         "is that the plan?",
         "that's right. what am i adding next? one word."],
        ["desk chair", "bed couch", "lamp clock", "rug shelf"]),
    "things-borrow": (
        ["i can borrow one of two tools: a {a} or a {b}. i'll take the {p} one.",
         "that's the tool you want?",
         "yes. which tool am i borrowing? just the name."],
        ["hammer drill", "brush roller", "wrench clamp", "rake shovel"]),
    "things-trip": (
        ["i have space for one more thing in my bag.",
         "what could you pack?",
         "a {a} or a {b}. i've decided on the {p} one.",
         "is your mind made up?",
         "yeah. what did i decide to pack? one word."],
        ["book puzzle", "kite ball", "camera notebook", "map compass"]),
    "things-gift": (
        ["i'm buying a toy as a gift. it's down to a {a} or a {b}. i pick the {p} one.",
         "want to stick with that pick?",
         "i do. name the gift in one word."],
        ["doll truck", "train robot", "drum ball", "kite puzzle"]),
    "things-wash": (
        ["i'm doing the dishes.",
         "what's left to wash?",
         "a {a} and a {b}. i'll start with the {p} one.",
         "is that where you want to start?",
         "yes. what am i starting with? just one word."],
        ["mug bowl", "plate cup", "pan pot", "fork spoon"]),
    "things-lost": (
        ["i lost a {a} and a {b}. i'm going to look for the {p} one now.",
         "that's the one you need now?",
         "yep. what am i looking for now? one word."],
        ["sock shoe", "bag hat", "boot glove", "scarf shirt"]),
}


def generate():
    for n, (family, (turns, pairs)) in enumerate(FAMILIES.items()):
        for i, pair in enumerate(pairs):
            position = ("first", "second")[(i + n) % 2]
            x, y = pair.split()
            for a, b in [(x, y), (y, x)]:
                answer, other = (a, b) if position == "first" else (b, a)
                yield dict(pair=f"{family}-{i+1}", family=family,
                           group=family.split("-")[0],
                           context=[t.format(a=a, b=b, p=position) for t in turns],
                           accept=[answer], reject=[other])


def check(rows):
    assert len(rows) == 128
    assert Counter(r["group"] for r in rows) == {"food": 64, "things": 64}
    assert len({tuple(r["context"]) for r in rows}) == len(rows)
    assert len({r["pair"] for r in rows}) == 64
    assert len({r["family"] for r in rows}) == 16
    positions = Counter()
    vocabulary = {r["accept"][0] for r in rows}
    for r in rows:
        assert set(r) == {"pair", "family", "group", "context", "accept", "reject"}
        assert all(type(r[k]) is str and r[k] for k in ("pair", "family", "group"))
        assert r["family"] in FAMILIES and r["family"].startswith(r["group"] + "-")
        assert r["pair"].startswith(r["family"] + "-")
        ctx = r["context"]
        assert type(ctx) is list and len(ctx) in (3, 5)
        assert all(type(t) is str and t and t.isascii() and t.isprintable()
                   and t == t.lower() for t in ctx)
        assert sum(len(t) + 5 for t in ctx) <= 220
        for k in ("accept", "reject"):
            assert type(r[k]) is list and len(r[k]) == 1
            assert re.fullmatch("[a-z]+", r[k][0])
        good, bad = r["accept"][0], r["reject"][0]
        assert good != bad
        assert all((w in FOOD) == (r["group"] == "food") for w in (good, bad))
        words = [re.findall(r"\b\w+\b", t) for t in ctx]
        assert all(not vocabulary.intersection(t) for t in words[1::2])
        # Recover the choice independently from the words in presentation order.
        items = [(j, w) for j, t in enumerate(words) for w in t if w in (good, bad)]
        ordinals = [(j, w) for j, t in enumerate(words) for w in t if w in ("first", "second")]
        assert len(ordinals) == 1
        j, ordinal = ordinals[0]
        assert j == len(ctx) - 3 and j % 2 == 0
        assert Counter(items) == Counter([(j, good), (j, bad)])
        assert items[int(ordinal == "second")][1] == good
        positions[r["family"], ordinal] += 1
    for family in FAMILIES:
        assert positions[family, "first"] == positions[family, "second"] == 4
    for left, right in zip(rows[::2], rows[1::2]):
        assert all(left[k] == right[k] for k in ("pair", "family", "group"))
        assert left["accept"] == right["reject"] and left["reject"] == right["accept"]
        a, b = left["accept"][0], left["reject"][0]
        turns = left["context"].copy()
        turns[-3] = re.sub(rf"\b({a}|{b})\b", lambda m: b if m[0] == a else a, turns[-3])
        assert turns == right["context"]


if __name__ == "__main__":
    path = Path(__file__).with_name("cases.jsonl")
    cases = list(generate())
    check(cases)
    path.write_text("".join(json.dumps(r) + "\n" for r in cases), encoding="ascii")
    saved = [json.loads(line) for line in path.read_text(encoding="ascii").splitlines()]
    assert saved == cases
    check(saved)
    print(len(saved), "rows checked, max length",
          max(sum(len(t) + 5 for t in r["context"]) for r in saved))
