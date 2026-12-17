"""Build switch.jsonl with Python 3, without input files.

Each script has two readings. [x/y] selects x for the answer {a}, y for
{b}. Brackets can move a cue between turns, but never move answer words.
The independent order key below records the intended sequence of eligible
mentions, ignoring distractors. Each family uses four different word pairs.
"""
from collections import Counter
import json
from pathlib import Path
import re

POOLS = {
    'drinks': 'tea juice coffee milk water soda cocoa lemonade',
    'snacks': 'chips grapes cookies apples nuts crackers carrots pretzels',
    'colors': 'green blue yellow red black pink white purple',
    'people': 'Tom Mia Alex Sam Emma Jack Lucy Ben',
    'spots': 'beach library park museum station mall cafe market',
    'rooms': 'kitchen bedroom attic garage basement office bathroom hall',
    'storage': 'desk closet drawer cabinet box trunk cupboard bag',
    'pets': 'dog cat turtle rabbit mouse bird horse fish',
    'cities': 'Rome Boston Paris London Tokyo Berlin Madrid Miami',
    'subjects': 'math music history art science drama geography dance',
    'flowers': 'roses tulips lilies daisies sunflowers orchids poppies violets',
    'soups': 'tomato chicken bean onion mushroom carrot pumpkin potato',
    'fruit': 'apple banana peach pear orange lemon mango plum',
    'gear': 'rope map tent blanket compass flashlight radio jacket',
    'instruments': 'piano guitar flute violin trumpet drum cello harp',
    'words': 'river star moon cloud tree stone fox shell',
    'jobs': 'nurse farmer pilot teacher cook writer driver singer',
    'desserts': 'cake pie pudding yogurt brownies donuts muffins candy',
    'sports': 'tennis soccer baseball hockey golf basketball volleyball rugby',
    'clothes': 'hat coat scarf shirt belt sweater vest tie',
    'materials': 'wood metal glass stone plastic rubber paper clay',
}

SCRIPTS = []


def add(group, family, pool, order, *turns):
    SCRIPTS.append((group, family, pool, order, turns))


# Earlier records and later versions. Some speakers tell the story backwards.
g = 'history'
add(g, 'paint_samples', 'colors', 'ab',
    'I picked {a} for my door at first. Then I tried a little {c} on it.',
    'How did that go?',
    'I ended up painting it {b}. Which color [did I pick first/is on the door now]?')

add(g, 'travel_diary', 'cities', 'ba',
    "I'm in {b} now. I moved here from {a}.",
    'How long were you there?',
    'Just a year. Before that I lived in {c}.',
    'Quite a few moves.',
    'Where [did I live right before this move/do I live now]?')

add(g, 'menu_draft', 'soups', 'ab',
    'The soup on our first menu was {c}. We changed it to {a} for the second draft.',
    'Did you keep that one?',
    'No, we printed a third and final menu with {b} soup.',
    'Okay.',
    'What kind of soup was on the [second draft/final menu]?')

add(g, 'lost_and_found', 'rooms', 'ba',
    'I found my glasses in the {b}. My first guess was the {a}.',
    'Was that the only other room you checked?',
    "No, I tried the {c} too. I'm making a note of [my first guess/where they turned up].",
    'Okay, which part do you need help with?',
    'What room should I write down?')

add(g, 'cast_changes', 'people', 'ab',
    '{a} got the lead in our play.',
    'Did that work out?',
    'Only for a week. Then {b} took over.',
    'Was that the last change?',
    "No, {c} took the part on opening night. I'm putting together a cast list.",
    'Which part do you need?',
    'Who had the lead [originally/right after the first change]?')

add(g, 'music_lessons', 'instruments', 'ba',
    'These days I play the {b}. I used to play the {a} before I switched.',
    'Do you still play both?',
    "No, just the one. I'm filling in [what I used to play/what I play these days] on a form.",
    'Sure.',
    'Which instrument should I put down?')

add(g, 'pet_story', 'pets', 'ab',
    'My story started out with a {a} as the hero.',
    'And then?',
    'I made the hero a {b} in draft two. In draft three I went back to the first animal.',
    'I see.',
    'What animal is the hero in draft [three/two]?')

add(g, 'weekend_class', 'subjects', 'ba',
    'The new Saturday class is {b}. It replaced {a}, which had replaced {c}.',
    'Are you sorting your notes again?',
    "Yeah, I'm labeling the ones from [the class just before the new one/the new class]. What subject should I write?")

# Decide which of the updates actually took effect.
g = 'correction'
add(g, 'lunch_edit', 'drinks', 'ab',
    'I ordered {c}, then changed my drink to {a}.',
    'Anything else?',
    'I asked to switch it to {b} after that. The waiter said [it was too late to change it again/he had made the change].',
    'Okay.',
    'What drink is on my order now?')

add(g, 'meetup_text', 'spots', 'ba',
    "We'd planned to meet at the {c}. Then two texts came in.",
    'What did they say?',
    'Dad said the {b} and Mom said the {a}.',
    'Which one had it right?',
    'I checked. [Dad/Mom] was wrong. The other one was right.',
    'Glad you checked.',
    'Where are we meeting?')

add(g, 'shipment', 'flowers', 'ab',
    'I put in an order for {a}. Then I called to change it to {b}.',
    'Did they get your call?',
    'Yes, they changed it. [Then I had them undo that change./I decided to stick with the change.]',
    'Got it.',
    'Which flowers are they sending?')

add(g, 'address_book', 'cities', 'ba',
    'My address book says Pat lives in {b}. Pat just sent a card saying {a}.',
    'Which one is up to date?',
    'The [card/address book]. The other one is wrong. What city does Pat live in?')

add(g, 'signoff', 'materials', 'ab',
    'We dropped the idea of using {c} for the frame. We settled on {a} instead.',
    'Is that final?',
    'The only later proposal was a switch to {b}. The team [voted it down/approved it].',
    'Thanks.',
    'What material did we finally choose?')

add(g, 'score_sheet', 'people', 'ba',
    'The board lists {b} as the winner. The paper results say {a}.',
    'Do we know why?',
    'There was a typo on the [board/paper]. The other result is right.',
    'Understood.',
    'Who won?')

add(g, 'packing_list', 'gear', 'ab',
    'I put the {a} on my list. Then I replaced it with the {b}.',
    'What happened next?',
    'I hit undo, [so the swap was reversed/then hit redo to put the swap back]. Which item is on my list now?')

add(g, 'costume_note', 'clothes', 'ba',
    'The costume list says to bring a {b}, but my note says to bring a {a}.',
    'Have you checked which is right?',
    'Yes. The director said to ignore [the costume list/my note] and follow the other one.',
    'Okay.',
    'What should I bring?')

# Keep track of which person or object owns which value after changes.
g = 'binding'
add(g, 'traded_bags', 'snacks', 'ab',
    'My bag had {a} in it and my sister had a bag of {b}.',
    'Did you each keep your own bag?',
    'No, we traded bags before lunch. I want to check the bag [she/I] got in the trade.',
    'Sure.',
    'What was in it?')

add(g, 'locker_keys', 'colors', 'ba',
    'My stuff is in the [top/bottom] locker.',
    'Which keys fit?',
    'At first the top took a {b} key and the bottom took a {a} key.',
    'Did you move anything?',
    'I swapped the locks and left my stuff in place.',
    'I see.',
    'What color key do I need now?')

add(g, 'new_jobs', 'jobs', 'ab',
    'Dan used to be a {c}. Now he works as a {a}.',
    'How about his brother?',
    'His brother Will is a {b}. They both started their current jobs this year.',
    'Nice.',
    'What does [Dan/Will] do for work now?')

add(g, 'swapped_routes', 'cities', 'ba',
    "I've got a ticket for the [red/blue] bus today.",
    'Where do those buses usually go?',
    'The red bus usually goes to {b}. The blue bus usually goes to {a}.',
    'And today?',
    'Today the two buses have switched destinations. Which city am I going to?')

add(g, 'club_choices', 'sports', 'ab',
    'Nina and Rick both played {c} last year.',
    'And this year?',
    'Nina switched to {a} and Rick took up {b} instead. I joined [Nina/Rick] on the same team.',
    'Nice.',
    'What sport do I play on that team?')

add(g, 'box_labels', 'words', 'ba',
    'I wrote the word {b} on the small box and {a} on the big one.',
    'Got it.',
    'I gave the big box to Liz and the small one to Ray. Then they traded boxes.',
    'Okay.',
    'What word is on [Ray’s/Liz’s] box now?')

add(g, 'new_tenants', 'people', 'ab',
    'I have mail for the [upstairs/downstairs] tenant.',
    'Who lives in the building now?',
    '{c} moved out of the upstairs flat. {a} moved in there.',
    'And downstairs?',
    '{b} took the downstairs flat last week. Who should get the mail?')

add(g, 'pet_sitting', 'pets', 'ba',
    'Jill was watching a {b} and Rob was watching a {a}.',
    'Were they busy?',
    'Yes, so I took over for [Rob/Jill]. The other sitter stayed on.',
    'That helps.',
    'Which animal am I watching?')

# Update the *request* while the facts themselves stay fixed.
g = 'task_switch'
add(g, 'grocery_question', 'snacks', 'ab',
    'I bought {a} but forgot to buy {b}. Tell me what I forgot.',
    'Want a full sentence?',
    'Just one word. [Actually, tell me what I bought instead./Stick to what I forgot.]')

add(g, 'name_card', 'people', 'ba',
    '{b} is the host and {a} is the guest. I need the name of the host.',
    'For the place card?',
    'Yes. Wait, switch to the guest.',
    'Okay, the guest.',
    '[Keep that change./Undo that change.] Which name should I print?')

add(g, 'recipe_field', 'fruit', 'ab',
    'The juice is made from {a} and the jam from {b}. Fill in the jam field for me.',
    'Sure.',
    'Change that to the juice field.',
    'Got it.',
    '[Use my latest request./Go back to my first request.] What fruit goes in that field?')

add(g, 'ticket_desk', 'cities', 'ba',
    'My ticket is from {b} to {a}. Give me the city I leave from.',
    'For your travel form?',
    'Yeah, but I just saw the heading. It asks where I [arrive/start]. Which city goes on the form?')

add(g, 'print_queue', 'words', 'ab',
    'I need two labels. Put {a} on the front one.',
    'What goes on the back one?',
    'It should say {b}.',
    'Which one first?',
    'Print the front one first. Actually, put the back one first.',
    'Ready to print.',
    'What word should print [last/first]?')

add(g, 'two_lists', 'gear', 'ba',
    'The {b} is packed. The {a} is still on my desk. Name the packed item.',
    'Just the item name?',
    'Yes. Wait, name the one on the desk. [Forget the earlier request./Scratch that last request and use the earlier one.]')

add(g, 'team_board', 'colors', 'ab',
    'The home team wears {a} and the away team wears {b}. Show me the away color.',
    'On the board?',
    'Yes. Switch to the home color instead.',
    'All set.',
    'Now [leave it there/switch back]. What color should be showing?')

add(g, 'course_form', 'subjects', 'ba',
    'My favorite subject is {b}. My hardest one is {a}. Ask me about my favorite.',
    'What do you like about it?',
    'Actually, let’s talk about the hardest one.',
    'Sure.',
    '[Stay on this new topic./Go back to the original topic.] Which subject are we talking about?')

# Apply a local exception, update or rule to the queried day, person or place.
g = 'scope'
add(g, 'daily_special', 'soups', 'ab',
    "I'm going to the diner on [Thursday/Friday].",
    'Do they still serve the same soup every day?',
    'They used to serve {c} every day. Now the regular soup is {a}.',
    'Any exceptions?',
    'On Fridays they serve {b} instead. What soup will I get when I go?')

add(g, 'backup_site', 'spots', 'ba',
    "We switched our meeting from the {c} to the {b}. If it rains we'll meet at the {a} instead.",
    "How's the weather?",
    "It's [raining/dry] and everyone is heading out now. Where should I go for the meeting?")

add(g, 'meal_plan', 'desserts', 'ab',
    'Our dinner comes with {a} for dessert.',
    'Any other options?',
    'Kids get {b} instead. I’m checking the menu for [an adult/a child].',
    'Sure.',
    'What dessert comes with that meal?')

add(g, 'music_rooms', 'instruments', 'ba',
    "I booked the [east/west] studio today.",
    'Bringing an instrument?',
    'No. Both studios used to have a {c}.',
    'What do they have now?',
    'Usually a {b} each, with one exception.',
    "What's that?",
    'The east studio has a {a} instead today. Which instrument is in my studio?')

add(g, 'shift_cover', 'people', 'ab',
    '{a} is on desk duty all week. {b} will cover one shift.',
    'Which shift?',
    '[Tuesday/Wednesday] morning. All other shifts stay the same.',
    'Okay.',
    'Who is on desk duty Wednesday morning?')

add(g, 'camp_rules', 'drinks', 'ba',
    'The camp used to give everyone {c}. The new drink is {b}, except for the hikers, who get {a}.',
    'Which group are you in?',
    'I switched from the [swimmers/hikers] to the [hikers/swimmers].',
    'Okay.',
    'What drink do I get now?')

add(g, 'office_move', 'storage', 'ab',
    'I keep all my files in the {a}. For the weekend I moved just the tax files to the {b}.',
    'What are you looking for?',
    "My [school/tax] files. It's still the weekend. Where are they?")

add(g, 'gift_wrap', 'colors', 'ba',
    "I thought it was for [a wedding/a birthday]. Turns out it's for [a birthday/a wedding].",
    'Are you wrapping it yourself?',
    'Yeah. All our gifts get {b} paper.',
    'Even the birthday ones?',
    'Those are the only exception. They get {a} paper instead. What color paper should I use?')


CHOICE = re.compile(r'\[([^\[\]/]+)/([^\[\]/]+)\]')
TOKEN = re.compile(r"\b[a-z]+\b")


def render(turns, values, side):
    def select(match):
        return match.group(1 if side == 'a' else 2)

    return [CHOICE.sub(select, t).format(**values).replace('’', "'") for t in turns]


def build():
    # Use a hash for stable ordering across Python versions, including when
    # changing the prose of a family. No reliance on process hash seeds.
    from hashlib import sha256

    def rank(*args):
        return sha256(('|'.join(map(str, args))).encode('ascii')).digest()

    blocks = []
    for group, family, pool, order, turns in SCRIPTS:
        words = sorted(POOLS[pool].split(), key=lambda w: rank(family, w))
        assert len(set(words)) == len(words) == 8
        for i in range(4):
            a, b = words[i*2:i*2+2]
            c = words[(i*2+3) % 8]
            values = dict(a=a, b=b, c=c)
            rows = []
            for side in 'ab':
                other = 'b' if side == 'a' else 'a'
                ctx = render(turns, values, side)
                mentions = [w for w in TOKEN.findall(' '.join(ctx).lower())
                            if w in (a.lower(), b.lower())]
                assert mentions == [values[v].lower() for v in order]
                rows.append(dict(pair='', family=family, group=group, context=ctx,
                                 accept=[values[side].lower()], reject=[values[other].lower()]))
            blocks.append((rank('block', family, i), family, rows))

    # Counterbalance which variant comes first even within a family.
    seen = Counter()
    for n, (_, family, rows) in enumerate(sorted(blocks), 1):
        idx = seen[family]
        seen[family] += 1
        if idx in sorted(range(4), key=lambda j: rank('flip', family, j))[:2]:
            rows.reverse()
        for row in rows:
            row['pair'] = f'switch-{n:03d}'
            yield row


def validate(rows):
    assert len(rows) == 320
    orders = {family: order for _, family, _, order, _ in SCRIPTS}
    assert len(orders) == 40
    assert set(orders.values()) == {'ab', 'ba'}
    seen, unique = set(), set()
    groups, families, first, final_change, turns = (Counter() for _ in range(5))
    lengths = []
    for i in range(0, len(rows), 2):
        left, right = rows[i:i+2]
        assert left['pair'] == right['pair'] == f'switch-{1+i//2:03d}'
        assert left['group'] == right['group']
        family = left['family']
        assert family == right['family']
        groups[left['group']] += 1
        families[family] += 1
        assert left['accept'] == right['reject'] and left['reject'] == right['accept']
        x, y = left['accept'][0], right['accept'][0]
        assert x != y and all(re.fullmatch('[a-z]+', w) for w in (x, y))
        assert not seen.intersection({(family, x), (family, y)})
        seen.update({(family, x), (family, y)})
        p, q = left['context'], right['context']
        assert p != q and len(p) == len(q) and len(p) % 2
        assert all(p[t] == q[t] for t in range(1, len(p), 2))
        assert sum(a != b for a, b in zip(p, q)) == 1
        final_change[p[-1] != q[-1]] += 1
        turns[len(p)] += 1
        locations = []
        for ctx in (p, q):
            convo = '\n'.join(ctx)
            assert convo not in unique
            unique.add(convo)
            lengths.append(len(convo))
            assert convo.isascii() and not re.search(r'[\[\]{}|/:]|  ', convo)
            assert all(t.strip() == t and t for t in ctx)
            loc = [(j, w) for j, line in enumerate(ctx) for w in TOKEN.findall(line.lower())
                   if w in (x, y)]
            assert len(loc) == 2 and {w for _, w in loc} == {x, y}
            assert all(j % 2 == 0 for j, w in loc)
            locations.append(loc)
        assert locations[0] == locations[1]
        first[family] += locations[0][0][1] == x
    assert len(groups) == 5 and set(groups.values()) == {32}
    assert len(families) == len(first) == 40 and set(families.values()) == {4}
    assert set(first.values()) == {2}
    assert max(lengths) < 310
    assert final_change == {True: 80, False: 80}
    print(len(unique), 'unique prompts;', len(rows)//2, 'pairs;', len(families), 'families')
    print('Pairs by group', dict(groups))
    print('Final turn changed', dict(final_change), 'turns per pair', dict(turns))
    print('Character range with newline separators', min(lengths), max(lengths))
    print('First variant accepts earlier candidate in', sum(first.values()), 'pairs')


if __name__ == '__main__':
    data = list(build())
    validate(data)
    out = ''.join(json.dumps(r, separators=(',', ':')) + '\n' for r in data)
    Path(__file__).with_name('switch.jsonl').write_bytes(out.encode('ascii'))
