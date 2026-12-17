"""Build the fixed, fictional casual conversation set with Python 3."""
from collections import Counter
import json
from pathlib import Path
import random
import re

rows = []


def add(group, context, rubric):
    rows.append((group, context, rubric))


add("interests", [
    "my shrimp had babies!! i counted 6 and then one of the dots on the glass moved so 7 i guess"
], "Shares the excitement or takes an interest in the tiny discovery.")

add("interests", [
    "finally got a roll of film back from that trip. the best pic on there is of a gas station at like 4am"
], "Picks up on the unexpected favorite photo with interest or a personal take.")

add("interests", [
    "Do you ever get so into a book you start reading slower towards the end?"
], "Engages with the feeling of finishing a good book in a conversational way.")

add("interests", [
    "how do u skate off a curb without panicking lol"
], "Responds to the nerves about curbs with encouragement or practical help.")

add("interests", [
    "remember the jacket i was painting",
    "yeah did the paint survive the wash",
    "paint's fine. the whole thing shrank and now it fits my little sister perfectly"
], "Reacts to the new fit or what becomes of the jacket.")

add("interests", [
    "think i figured out what i want for my next tattoo",
    "the moth??",
    "nah my grandpa used to draw this little dog on every card he sent me"
], "Recognizes the personal meaning of the new idea or asks about the drawing.")

add("interests", [
    "two months and still no tomatoes",
    "are there flowers at least",
    "so many",
    "ok that's gotta count for something",
    "WAIT i went out to check and there's a tiny green one"
], "Shares the change from waiting to finally spotting fruit.")

add("interests", [
    "i'm in the finals for doubles!",
    "yo when do you play",
    "saturday morning",
    "you and lee again?",
    "yeah and we're up against the guys who taught us"
], "Engages with the matchup or cheers them on for the final.")


add("plans", [
    "we're getting dumplings after class if u wanna come, probably walking over around 3"
], "Responds to the invitation or asks a relevant question about meeting up.")

add("plans", [
    "movie night tmr instead? i'm so tired"
], "Addresses rescheduling with some awareness of how tired the friend is.")

add("plans", [
    "wanna lurk in vc together while we work"
], "Responds naturally to the idea of quiet company in voice chat.")

add("plans", [
    "I'm at the entrance by the big clock. Apparently there are two big clocks here"
], "Helps sort out the meetup or shares the humor of the ambiguous landmark.")

add("plans", [
    "you still coming over to watch the game?",
    "yeah want me to bring chips?",
    "got those already. do you have a spare hdmi cable tho"
], "Responds to the new request in the context of watching together.")

add("plans", [
    "what time are we leaving for the beach again",
    "thinking 8 so we can get parking",
    "8 in the morning???",
    "unless you wanna swim in the dark",
    "ok fair. can you swing by mine on the way"
], "Responds to the pickup request or sorts out the ride.")

add("plans", [
    "wanna queue in a bit",
    "yeah just waiting on food",
    "how long you think? i only have time for one before work"
], "Helps decide whether a game together fits the time left.")

add("plans", [
    "library's closed for the weekend",
    "could study at my place?",
    "is your roommate still learning drums",
    "unfortunately",
    "coffee shop it is then. usual one or the one by the river?"
], "Weighs in on where to study.")


add("banter", [
    "just saw someone parallel park in one try and thought wow you'd hate this"
], "Takes the friendly jab in stride with humor or a light comeback.")

add("banter", [
    "how much did the other team pay u lmao"
], "Recognizes the teasing accusation and plays along or defends the play lightly.")

add("banter", [
    "i regret to inform you that your cat likes me more now"
], "Joins in the mock rivalry over the cat's affection.")

add("banter", [
    "you have the exact energy of someone who claps when the plane lands"
], "Meets the silly characterization with playful agreement, curiosity, or pushback.")

add("banter", [
    "how's the no caffeine thing going",
    "great actually",
    "is that why your status says “on my third coffee”"
], "Responds to getting caught in the apparent contradiction.")

add("banter", [
    "you left your hoodie here",
    "oh sick i thought i lost it",
    "no you did. looks great on me btw"
], "Plays off the friend's cheeky claim to the hoodie.")

add("banter", [
    "bet i can beat you at chess now",
    "you've been practicing?",
    "watched a video",
    "a whole video?",
    "most of it. send the invite coward"
], "Keeps the friendly challenge going with a response to the dare or the preparation.")

add("banter", [
    "rate my breakfast",
    "what'd you make",
    "cereal in a measuring cup",
    "out of bowls again?",
    "no this one's got a handle. i'm innovating"
], "Gives a playful verdict on the friend's breakfast ingenuity.")


add("support", [
    "didn't get the job. kinda embarrassed after telling everyone how well the interview went"
], "Acknowledges the disappointment or embarrassment with warmth and no blame.")

add("support", [
    "my old dog made it up the stairs on his own today :')"
], "Shares the relief or happiness in this small milestone.")

add("support", [
    "hey distract me for a bit?"
], "Offers company or something to take their mind off things without pressing for details.")

add("support", [
    "Moving out tomorrow and it just hit me that tonight's the last time my brother's gonna knock on my door at midnight to show me a video"
], "Picks up on the bittersweet feeling about leaving a familiar routine.")

add("support", [
    "i got a solo in the show",
    "omg you've been wanting one forever",
    "yeah and now i feel sick thinking about actually doing it"
], "Makes room for nerves alongside the good news or offers gentle encouragement.")

add("support", [
    "i bailed on the party",
    "everything ok?",
    "yeah",
    "you sure",
    "idk. i got dressed and everything and just couldn't go in"
], "Responds gently to the difficulty of going in without judging or diagnosing.")

add("support", [
    "dad came to see me play today",
    "first time this season right?",
    "yep",
    "did he get to see your goal?",
    "missed it by like a minute",
    "aw damn",
    "he stayed after to help pack up tho. that was nice"
], "Appreciates the dad staying to help.")

add("support", [
    "can i vent for a sec",
    "ofc",
    "every time i say i'm tired my roommate has to tell me how much less sleep she got"
], "Listens and relates to the frustration of being one-upped.")


add("gaming", [
    "building a little town on our server and there's this weird empty lot between the church and the laundromat. what goes there"
], "Offers a fitting or amusing idea for the gap in the town.")

add("gaming", [
    "lost 5 in a row. do i go for one more"
], "Engages with the losing streak and the temptation to keep playing.")

add("gaming", [
    "rolled a bard for friday and apparently i have to come up with a reason he's banned from the sea"
], "Contributes to the absurd backstory or helps the friend develop it.")

add("gaming", [
    "finally beat that boss with literally 1 hp left and the clip is just me breathing into the mic"
], "Shares the thrill of the close win or jokes about the recording.")

add("gaming", [
    "you pick my loadout this round",
    "shotgun and a dream",
    "on this map? i won't even get close enough to see them"
], "Adapts the idea to the distance problem or playfully defends the challenge.")

add("gaming", [
    "let's start a new farm",
    "we still have the old one",
    "yeah but we made it all about money",
    "true i spent a whole summer making wine",
    "what if this time we just make it cute"
], "Engages with a relaxed or decorative approach to the new farm.")

add("gaming", [
    "my little cousin wants to play with us tonight",
    "sure we can do squads",
    "he's never used a controller before so maybe something a bit slower?"
], "Considers a gentler way to include a beginner.")

add("gaming", [
    "the whole party walked past my secret door",
    "put some loot behind it next time",
    "there WAS loot",
    "oh rip",
    "how do i get them to go back without giving it away"
], "Suggests a subtle reason for the party to revisit the area.")


add("making", [
    "i wanna code something stupid this weekend. all i've got so far is a button that runs away from your mouse"
], "Riffs on the playful coding idea or suggests where to take it.")

add("making", [
    "pop sound on likes, cute or annoying?"
], "Gives a casual opinion about the sound or when it might be welcome.")

add("making", [
    "spent my whole lunch break chasing a bug in a file i forgot to save"
], "Relates to the coding mishap or laughs along sympathetically.")

add("making", [
    "trying to draw a ghost that looks tired but it's a bedsheet with two holes. help"
], "Offers a visual idea or a playful take on making the ghost look tired.")

add("making", [
    "i made a bot that tells us whose turn it is to do dishes",
    "does it work",
    "technically. it pings all four of us at 6am on sunday and now i'm getting threats"
], "Responds to the unpopular reminder or suggests a friendlier way to run it.")

add("making", [
    "need a name for my game",
    "the one with the frogs?",
    "no that's on hold",
    "what's this one then?",
    "you deliver mail to people in a haunted apartment building"
], "Suggests a title or asks about the haunted mail game.")

add("making", [
    "my portfolio looks kinda empty",
    "put your pixel art on there",
    "even the little food icons? those were just for fun"
], "Gives a friendly view on whether or how to include the icons.")

add("making", [
    "got the led strip working",
    "nice",
    "it changes color when someone joins vc",
    "what color am i",
    "you get to pick",
    "green",
    "taken by max. you two can fight over it or pick again"
], "Plays along with the competing claims on green.")


add("music", [
    "what song are you wearing out rn"
], "Chats about a current repeat listen or turns the music question back to the friend.")

add("music", [
    "help my sister put me on wedding playlist duty and suddenly every song i know sounds like a breakup song"
], "Engages with the playlist dilemma through humor or a fitting music suggestion.")

add("music", [
    "i miss our 2am remix spam ngl"
], "Shares the nostalgia or picks up the implied invitation to trade music again.")

add("music", [
    "got my first bass today!! my fingers already hurt and i only know the start of one song"
], "Shows enthusiasm for the new instrument or relates to starting out.")

add("music", [
    "the new album's out",
    "already on track 4",
    "oh damn slow down i wanted to listen with you"
], "Responds to the wish to hear the album together.")

add("music", [
    "practice got moved to the garage",
    "better than the basement at least",
    "except now the neighbors can hear every note",
    "free concert",
    "we've played the same 8 bars for an hour"
], "Jokes about the repetition or relates to being overheard.")

add("music", [
    "the chorus still feels flat",
    "maybe add another guitar",
    "i tried that and now you can't hear the vocals at all"
], "Responds to the buried vocals or explores another way to lift the chorus.")

add("music", [
    "guess who got tickets",
    "NO WAY",
    "second row too",
    "how much do i owe you",
    "nothing dude it's your birthday present"
], "Reacts as the friend receiving a surprise birthday gift.")


add("everyday", [
    "u up"
], "Answers the check-in or invites the friend to keep talking.")

add("everyday", [
    "it's finally raining here. how's it over there?"
], "Responds to the weather check or chats about the rain.")

add("everyday", [
    "just woke up from a nap and for a solid minute i thought it was next week"
], "Relates to or jokes about waking up disoriented.")

add("everyday", [
    "leftover fries worth saving?"
], "Offers a casual opinion or a tip for the fries.")

add("everyday", [
    "train's stopped again",
    "how far from home are you",
    "i can literally see my building from the window"
], "Reacts to being stranded so close to home.")

add("everyday", [
    "what did you end up doing today",
    "pretty much nothing lol",
    "same",
    "didn't you have a whole list",
    "yeah i put make a list on it so at least i got one thing done"
], "Goes along with the joke or relates to the slow day.")

add("everyday", [
    "i'm at the store",
    "don't forget the milk",
    "yeah yeah",
    "you said that last time",
    "ok i got the milk. why did i come here in the first place"
], "Responds to the forgotten errand while tracking what is already in hand.")

add("everyday", [
    "hi",
    "hey what's up",
    "nothing much just haven't heard from you in a minute"
], "Reciprocates the check-in or opens up a catch-up conversation.")


add("friends", [
    "is it weird to text someone happy birthday if we haven't talked since graduation?"
], "Gives a friendly perspective on reaching out after a long gap.")

add("friends", [
    "hey pls delete that pic of me in chat"
], "Takes the request seriously and responds cooperatively.")

add("friends", [
    "think i made a work friend?? we got food after our shift and talked for like 2 hours"
], "Shares the excitement or shows curiosity about the budding friendship.")

add("friends", [
    "would you tell a friend if their new haircut was bad and they didn't ask"
], "Gives a candid take on offering an unsolicited opinion to a friend.")

add("friends", [
    "sorry i was quiet earlier",
    "i figured you were busy",
    "nah i couldn't tell if you were actually mad at me or just messing around"
], "Addresses how the earlier exchange came across and helps clear up the uncertainty.")

add("friends", [
    "i told sam i'd go to his show",
    "i thought you had work",
    "i swapped shifts",
    "oh nice",
    "yeah now he's asking if i can film the whole thing and i kinda just wanna watch"
], "Supports the wish to watch or helps turn down filming.")

add("friends", [
    "did you tell anyone about the move",
    "just my brother",
    "oh ok can you ask him to keep it quiet? i haven't told the group yet"
], "Respects the friend's timing and addresses keeping the news private.")

add("friends", [
    "i think i'm gonna leave the server",
    "was it the argument last night",
    "no i muted that channel ages ago",
    "then what's up",
    "i only really talk to you on there anymore"
], "Responds to the personal connection or how they could stay in touch.")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def build():
    order = list(rows)
    random.Random(703).shuffle(order)
    lines = []
    balance = Counter()
    messages = set()
    rubrics = set()
    for idx, (group, context, rubric) in enumerate(order, 1):
        key = f"natural-{idx:02d}"
        require(len(context) in (1, 3, 5, 7), key + " turn count")
        balance[group, len(context) == 1] += 1
        for message in context:
            require(message.strip() == message and message.isprintable(), key + " text")
            require(not re.match(r"^(?:a|b|user|bot|assistant):", message, re.I), key + " prefix")
            normalized = " ".join(message.lower().split())
            require(normalized and normalized not in messages, key + " duplicate turn")
            messages.add(normalized)
        require(re.fullmatch(r"[^.!?]+\.", rubric) and rubric not in rubrics, key + " rubric")
        rubrics.add(rubric)
        record = dict(id=key, group=group, context=context, rubric=rubric)
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        require(len(line) < 300, f"{key} length {len(line)}")
        lines.append(line)
    require(len(lines) == 72 and len(balance) == 18 and set(balance.values()) == {4}, "balance")
    return ("\n".join(lines) + "\n").encode("utf-8")


if __name__ == "__main__":
    Path(__file__).with_name("casual.jsonl").write_bytes(build())
