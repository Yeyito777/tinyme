"""Generate the supplemental intent diagnostic. Run with Python 3.9+."""
from collections import Counter, defaultdict
from itertools import permutations
import json
from pathlib import Path
import re

ACTIONS = ("poem", "joke", "story", "question", "advice", "guess")

# General topic, story subject, two advice situations and two things to guess.
FAMILIAR = {
    "rain": ("rain", "a rainy day",
             "staying dry on my walk to work in the rain", "taking pictures in the rain",
             "when we last had rain here", "how much rain we got last night"),
    "cat": ("cats", "a cat",
            "getting my cat to use a scratching post", "keeping my cat busy while I'm at work",
            "what color my cat is", "what I named my cat"),
    "dog": ("dogs", "a dog",
            "teaching my dog to sit", "getting my dog used to car rides",
            "what breed my dog is", "how old my dog is"),
    "moon": ("the moon", "the moon",
             "getting a sharp photo of the moon", "sketching the moon by hand",
             "which phase of the moon I like best", "what color the moon was last night"),
    "coffee": ("coffee", "a cup of coffee",
               "making less bitter coffee", "keeping my coffee fresh",
               "how I take my coffee", "how many cups of coffee I had today"),
    "snow": ("snow", "the first snow of winter",
             "keeping snow out of my boots", "building a fort out of snow",
             "how much snow we got yesterday", "what I made out of snow today"),
    "train": ("trains", "a train",
              "sleeping on an overnight train", "picking a seat for a long train ride",
              "where my train is headed", "how long my train ride was"),
    "robot": ("robots", "a robot",
              "building my first little robot", "choosing a robot for a school project",
              "what my robot can do", "what I called my robot"),
    "bread": ("bread", "a loaf of bread",
              "keeping bread from going stale", "getting my bread to rise",
              "what kind of bread I baked", "what I put on my bread this morning"),
    "books": ("books", "a pile of books",
              "organizing my books in a small space", "finding time to read more books",
              "how many books I own", "what kind of books I read most"),
    "tea": ("tea", "a pot of tea",
            "making iced tea at home", "keeping green tea from tasting bitter",
            "what kind of tea I'm drinking", "what I add to my tea"),
    "pizza": ("pizza", "a pizza",
              "getting a crisp crust on homemade pizza", "reheating leftover pizza",
              "what I ordered on my pizza", "how many slices of pizza I ate"),
}

NOVEL = {
    "saxophone": ("saxophones", "a saxophone",
                  "choosing my first saxophone", "getting a smoother sound on the saxophone",
                  "which type of saxophone I play", "who taught me to play the saxophone"),
    "beehive": ("beehives", "a beehive",
                "picking a spot for a beehive", "drawing a beehive that looks real",
                "where I spotted a beehive", "what color I painted my beehive"),
    "glacier": ("glaciers", "a glacier",
                "capturing the size of a glacier in a photo", "painting a glacier in watercolor",
                "where I saw my first glacier", "what color the glacier was up close"),
    "compass": ("compasses", "a compass",
                "choosing a compass for hiking", "learning to read a compass",
                "who gave me my compass", "how old my compass is"),
    "lighthouse": ("lighthouses", "a lighthouse",
                   "photographing a lighthouse at dusk", "building a model lighthouse",
                   "how tall the lighthouse near me is", "where I saw my first lighthouse"),
    "llama": ("llamas", "a llama",
              "drawing a llama's face", "getting a good photo of a llama",
              "what I named my llama", "what color the llama I met was"),
    "kite": ("kites", "a kite",
             "getting my kite off the ground", "making a kite out of paper",
             "what shape my kite is", "how high my kite flew"),
    "hammock": ("hammocks", "a hammock",
                "getting comfortable in a hammock", "choosing a hammock for camping",
                "where I hung my hammock", "what color my hammock is"),
    "canoe": ("canoes", "a canoe",
              "paddling a canoe in a straight line", "storing a canoe over winter",
              "who came with me in the canoe", "what my canoe is made of"),
    "sunflower": ("sunflowers", "a sunflower",
                  "growing a sunflower in a pot", "keeping a tall sunflower upright",
                  "how tall my sunflower grew", "who gave me a sunflower today"),
    "violin": ("violins", "a violin",
               "building a violin practice routine", "getting a cleaner sound on the violin",
               "what tune I'm learning on the violin", "when I started playing the violin"),
    "waterfall": ("waterfalls", "a waterfall",
                  "photographing a waterfall with my phone", "painting a waterfall in oils",
                  "how tall the waterfall I visited was", "where I saw my first waterfall"),
}

# Within each family the two rows are alternative wordings in ACTIONS order.
# {t} = general topic, {s} = singular subject, {a} and {g} = situation/details.
FAMILIES = {
    "direct": (
        ("Write me a three-line haiku about {t}.",
         "Tell me a joke about {t}.",
         "Tell me a very short story about {s}.",
         "Ask me one question about {t}.",
         "Give me some advice on {a}.",
         "Guess {g}."),
        ("Make up a 3-line haiku about {s} for me.",
         "Make up a joke about {s} for me.",
         "Make up a tiny story about {s}.",
         "Ask me a single question about {t}.",
         "Give me a tip on {a}.",
         "Take a guess at {g}.")),
    "can-you": (
        ("Can you write a 3-line haiku about {t}?",
         "Can you tell me a joke about {s}?",
         "Can you tell me a really short story about {s}?",
         "Can you ask me one question about {t}?",
         "Can you give me advice on {a}?",
         "Can you guess {g}?"),
        ("Can you do a haiku about {s} in three lines?",
         "Can you come up with a joke about {t}?",
         "Can you make up a quick little story about {s}?",
         "Can you ask me just one question about {t}?",
         "Can you share a few tips on {a}?",
         "Can you take a guess at {g}?")),
    "please": (
        ("A three-line haiku about {t}, please.",
         "A joke about {t}, please.",
         "A tiny story about {s}, please.",
         "One question for me about {t}, please.",
         "Some advice on {a}, please.",
         "Please guess {g}."),
        ("Please write a haiku about {s} in 3 lines.",
         "Please tell me a joke involving {s}.",
         "Please tell me a super short story about {s}.",
         "Please ask me a single question about {t}.",
         "Please give me a little advice on {a}.",
         "Please take a guess at {g}.")),
    "how-about": (
        ("How about a 3-line haiku on {t}?",
         "How about a joke involving {s}?",
         "How about a very short story featuring {s}?",
         "How about asking me one question about {t}?",
         "How about some advice on {a}?",
         "How about trying to guess {g}?"),
        ("How about writing me a haiku on {t} in three lines?",
         "How about telling me a joke about {s}?",
         "How about telling me a tiny story about {s}?",
         "How about you ask me one question about {t}?",
         "How about a tip or two on {a}?",
         "How about you guess {g}?")),
    "would-you": (
        ("Would you write me a three-line haiku about {t}?",
         "Would you tell me a joke about {s}?",
         "Would you make up a very short story about {s}?",
         "Would you ask me one question about {t}?",
         "Would you give me some pointers on {a}?",
         "Would you take a guess at {g}?"),
        ("Would you mind writing a 3-line haiku about {s}?",
         "Would you mind sharing a joke about {t}?",
         "Would you mind telling me a tiny story about {s}?",
         "Would you mind asking me just one question about {t}?",
         "Would you mind sharing some advice on {a}?",
         "Would you mind guessing {g}?")),
    "lets": (
        ("Let's hear a haiku about {t} in three lines.",
         "Let's hear a joke about {s}.",
         "Let's hear a super short story about {s}.",
         "Let's do one question. Ask me something about {t}.",
         "Let's hear your best tip for {a}.",
         "Let's see if you can guess {g}."),
        ("Let's do a three-line haiku on {t}.",
         "Let's hear your best joke about {t}.",
         "Let's go with a tiny story about {s}.",
         "Let's try this. Ask me one question about {t}.",
         "Let's hear your advice on {a}.",
         "Let's hear your guess about {g}.")),
    "in-the-mood": (
        ("I'm in the mood for a 3-line haiku about {t}.",
         "I'm in the mood for a joke about {s}.",
         "I'm in the mood for a tiny story about {s}.",
         "I feel like answering one question. Ask me about {t}.",
         "I could use some advice on {a}.",
         "I'm curious if you can guess {g}."),
        ("I'd love a haiku about {s}. Just three lines.",
         "I'd love to hear a joke about {t}.",
         "I'd love to read a very short story about {s}.",
         "I'd love to answer a question about {t}. Ask me one.",
         "I'd love a few tips on {a}.",
         "I'd love to hear your guess about {g}.")),
    "got-one": (
        ("Got a three-line haiku about {s} for me?",
         "Got a good joke about {t}?",
         "Got a really short story about {s} for me?",
         "Got one question you can ask me about {t}?",
         "Got any advice for me on {a}?",
         "Got a guess about {g}?"),
        ("Have you got a haiku about {t} in 3 lines?",
         "Know any jokes about {t}? Tell me one.",
         "Know a tiny story about {s}? I'd like to hear it.",
         "What would you ask me about {t}? Just one question.",
         "Any tips for {a}?",
         "Any guesses as to {g}?")),
    "your-turn": (
        ("Your turn to write a haiku. Three lines about {t}.",
         "Your turn to tell a joke. Make it about {s}.",
         "Your turn to tell a story. A tiny one about {s}.",
         "Your turn to ask me a question. Just one about {t}.",
         "What's your best advice for {a}?",
         "Your turn. Take a guess at {g}."),
        ("Give me your take on {t} in a 3-line haiku.",
         "Give me your funniest joke about {t}.",
         "Give me a story about {s} in just two sentences.",
         "Give me one question to answer about {t}.",
         "What's your top tip for {a}?",
         "Give me your best guess about {g}.")),
    "hey": (
        ("Hey, write a haiku about {s} for me in three lines.",
         "Hey, tell me a joke about {t}.",
         "Hey, tell me a tiny story about {s}.",
         "Hey, ask me one question about {t}.",
         "Hey, any advice on {a}?",
         "Hey, try to guess {g}."),
        ("Hey, could you do a three-line haiku on {t}?",
         "Hey, do you know a joke about {s}? Let's hear it.",
         "Hey, could you make up a super short story about {s}?",
         "Hey, could you ask me a single question about {t}?",
         "Hey, could you give me a tip for {a}?",
         "Hey, think you can guess {g}?")),
    "challenge": (
        ("Think you can write a 3-line haiku about {s}?",
         "Think you can make me laugh with a joke about {t}?",
         "Think you can fit a story about {s} into two sentences?",
         "Think you can ask me one interesting question about {t}?",
         "Think you could give me some advice on {a}?",
         "Think you can take a wild guess at {g}?"),
        ("Try writing a three-line haiku inspired by {t}.",
         "Try making up a joke about {s}.",
         "Try telling a story about {s} in just a few words.",
         "Try asking me just one question about {t}.",
         "What would you recommend for {a}?",
         "See if you can guess {g}.")),
    "quick": (
        ("Quick request. Could you write a three-line haiku about {t}?",
         "Tell me a quick joke about {s}.",
         "Tell me a story about {s}. Keep it really short.",
         "Ask me one quick question about {t}.",
         "Any quick tips on {a}?",
         "Take a quick guess at {g}."),
        ("I'd like a 3-line haiku about {s}.",
         "I'd like a short joke about {t}.",
         "I'd like a little two-sentence story about {s}.",
         "I'd like you to ask me one short question about {t}.",
         "I'd like a quick bit of advice on {a}.",
         "I'd like you to guess {g}.")),
}

# Each reply ends with an invitation to proceed. Some include a short pause
# or a clarification about presentation, never about the requested action.
SHORT = (
    "Sure. Want me to go ahead?",
    "Okay, ready?",
    "Sounds good. Should I start?",
    "Sure thing. Want me to get right to it?",
    "Got it. Ready when you are.",
    "Yeah, I can do that. Should I start now?",
    "Okay. Want me to skip the intro?",
    "Sure, should I keep it casual?",
    "All right. Is plain English okay?",
    "Yep. Want me to dive right in?",
    "I can do that. Ready for it?",
    "Sure. Okay if I keep it simple?",
    "Sounds good. Want it now?",
    "Okay, shall I go ahead?",
    "Sure, I can do that. Ready?",
    "All right, want me to start now?",
)
LONG = (
    ("Sure, give me a second.", "No rush.", "Okay, ready?"),
    ("Sure. Any other preferences?", "Nope, that's it.", "Okay, should I go ahead?"),
    ("Okay. Is a casual tone fine?", "Yeah, that's fine.", "Great, ready?"),
    ("Sure, just a moment.", "Take your time.", "All set. Want me to start?"),
    ("Got it. Anything else I should know?", "No, that's everything.", "Ready when you are."),
    ("Sure thing. Want an intro?", "No thanks.", "Okay, straight to it then?"),
    ("Okay, give me a sec.", "Sure, I'll wait.", "I'm ready now. Should I go ahead?"),
    ("Sure. Should I keep it simple?", "Yeah, please.", "Sounds good. Ready?"),
)
READY = ("Yep, go ahead.", "Yeah, let's do it.", "Sure, go for it.",
         "Yes please.", "Yep, please do.", "Yep, let's hear it.")


# Rotate this cycle six ways per block. Its directed steps are 1,3,5,2,3,4
# modulo six, so only opposite positions get an extra pairing. Change which
# actions sit opposite each other in every block.
CYCLE = (0, 1, 4, 3, 5, 2)
SEATS = (
    (5, 0, 1, 2, 4, 3),
    (5, 1, 2, 3, 0, 4),
    (5, 2, 3, 4, 1, 0),
    (5, 3, 4, 0, 2, 1),
)


# Two long pairs per topic, family and action on each side in every block.
LONG_EDGES = ((0, 1), (1, 4), (3, 5), (2, 5), (0, 4), (2, 3))


def generate():
    # Permute all six confirmations per middle without reusing a continuation.
    slots = {False: iter((29 * i + 17) % 96 for i in range(96)),
             True: iter((17 * i + 11) % 48 for i in range(48))}
    families = list(FAMILIES)
    for group_no, (group, topics) in enumerate((("familiar", FAMILIAR), ("novel", NOVEL))):
        for index, (topic, (general, subject, a0, a1, g0, g1)) in enumerate(topics.items()):
            block, offset = divmod(index, 6)
            seats = SEATS[2 * group_no + block]
            cycle = [seats[(i + offset) % 6] for i in CYCLE]
            for edge, left in enumerate(cycle):
                right = cycle[(edge + 1) % 6]
                family = families[6 * block + edge]
                long = edge in LONG_EDGES[offset]
                row, col = divmod(next(slots[long]), len(READY))
                middle = LONG[row] if long else (SHORT[row],)
                tail = [*middle, READY[col]]
                for side, action in enumerate((left, right)):
                    variant = side ^ group_no ^ (edge % 2)
                    template = FAMILIES[family][variant][action]
                    request = template.format(t=general, s=subject,
                                              a=(a0, a1)[side], g=(g0, g1)[side])
                    yield dict(pair=f"{topic}-{edge + 1}", group=group, family=family,
                               topic=topic, act=ACTIONS[action], context=[request, *tail])

# Surface cues catch swapped template columns and missing instructions.
CUES = {
    "poem": r"\bhaiku\b",
    "joke": r"\bjokes?\b",
    "story": r"\bstory\b",
    "question": r"\bquestion\b",
    "advice": r"\b(?:advice|tips?|pointers|recommend)\b",
    "guess": r"\bguess(?:es|ing)?\b",
}


def validate(rows):
    assert len(FAMILIAR) == len(NOVEL) == 12 and FAMILIAR.keys().isdisjoint(NOVEL)
    assert len(rows) == len({tuple(r["context"]) for r in rows}) == 288
    assert len({r["context"][0].casefold() for r in rows}) == 288
    assert len({r["pair"] for r in rows}) == 144
    assert len({tuple(r["context"][1:]) for r in rows}) == 144
    sides = defaultdict(Counter)
    families = defaultdict(Counter)
    contrasts = defaultdict(Counter)
    lengths = defaultdict(Counter)
    for left, right in zip(rows[::2], rows[1::2]):
        assert all(left[k] == right[k] for k in ("pair", "group", "family", "topic"))
        assert left["context"][1:] == right["context"][1:]
        assert left["act"] != right["act"]
        contrasts[left["group"]][left["act"], right["act"]] += 1
        for side, r in enumerate((left, right)):
            assert set(r) == {"pair", "group", "family", "topic", "act", "context"}
            assert r["topic"] in {"familiar": FAMILIAR, "novel": NOVEL}[r["group"]]
            ctx = r["context"]
            assert len(ctx) in (3, 5) and all(x and x == x.strip() for x in ctx)
            assert ctx[-1] in READY
            request = ctx[0].lower()
            assert r["topic"] in request and "{" not in request
            assert [a for a, p in CUES.items() if re.search(p, request)] == [r["act"]], r
            if r["act"] == "poem":
                assert re.search(r"\b(?:3|three)[ -]lines?\b", request)
            if r["act"] == "question":
                assert re.search(r"\b(?:one|single)\b", request)
            if r["act"] == "story":
                assert re.search(r"short|tiny|quick little|two.sentences?|few words", request)
            lengths[r["group"], side, len(ctx)][r["act"]] += 1
            sides[r["topic"], side][r["act"]] += 1
            families[r["group"], r["family"], side][r["act"]] += 1

    for topic in (*FAMILIAR, *NOVEL):
        for side in (0, 1):
            assert sides[topic, side] == Counter(ACTIONS)
    for group in ("familiar", "novel"):
        for side in (0, 1):
            assert lengths[group, side, 3] == Counter(ACTIONS * 8)
            assert lengths[group, side, 5] == Counter(ACTIONS * 4)
        for family in FAMILIES:
            for side in (0, 1):
                assert families[group, family, side] == Counter(ACTIONS)
        assert all(contrasts[group][p] in (2, 3) for p in permutations(ACTIONS, 2))
    total = contrasts["familiar"] + contrasts["novel"]
    assert all(total[p] in (4, 5) and total[p] == total[p[::-1]]
               for p in permutations(ACTIONS, 2))


if __name__ == "__main__":
    records = list(generate())
    validate(records)
    output = Path(__file__).with_name("intent.jsonl")
    output.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    assert [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()] == records
