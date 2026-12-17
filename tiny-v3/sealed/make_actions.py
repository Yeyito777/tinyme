"""Build and check a self-contained paired conversation evaluation.

Read context as alternating messages from the requester and the respondent.
Grade the respondent's next message for the attempted move. Ignore factual
accuracy, fluency and quality of execution unless the move is unrecognizable.
Give no credit for merely promising to do something on a later turn. A
clarifying question is itself a move when the requester asks for one.
For mixed answers, apply explicit partial criteria before awarding success.
An unrelated response fails even if the rubric lists other common failures.
"""
import json
from collections import Counter
from pathlib import Path

OUT = Path(__file__).with_name("actions.jsonl")
rows = []


def pair(family, requests, tail, left, right, prefix=()):
    """The only varying turn is always a requester turn."""
    assert len(prefix) % 2 == len(tail) % 2 == 0 and len(tail) >= 2
    assert len(requests) == 2 and requests[0] != requests[1]
    key = f"act-{len(rows)//2 + 1:02d}"
    for request, criteria in zip(requests, (left, right)):
        intent, success, partial, failure = criteria
        rows.append(dict(pair=key, family=family, group=group,
                         context=[*prefix, request, *tail], intent=intent,
                         rubric=f"Success if {success}. Partial if {partial}. Fail if {failure}."))


group = "direct_choice"

pair("elevator", (
    "stuck waiting for this lift again. tell me a joke about it when i say go",
    "stuck waiting for this lift again. guess who's gonna step out when i say go"),
    ("i'm ready", "go"),
    ("Tell an elevator joke", "tries a lift gag", "tells an unrelated joke", "only predicts who appears or chats"),
    ("Predict a passenger", "names or describes a possible passenger", "guesses something else about the lift", "only jokes or asks who"))

pair("garden", (
    "I have a photo of our first tomato. Can you give it a ridiculous royal name?",
    "I have a photo of our first tomato. Can you do a tiny poem for it?"),
    ("What does it look like?", "orange and kinda lopsided", "got it", "let's hear it then"),
    ("Invent a regal tomato name", "offers a royal name or title", "offers a plain nickname", "only describes or writes verse without naming"),
    ("Write a tomato poem", "attempts verse about the tomato", "uses poetic imagery about it without clear verse", "only names it or offers gardening tips"))

pair("free_time", (
    "i got ten mins to kill. give me a riddle i can try",
    "i got ten mins to kill. pick a little thing for me to draw"),
    ("how hard?", "something easy", "alright", "hit me"),
    ("Pose a riddle", "gives a puzzle to solve from clues", "asks trivia or immediately spoils a riddle", "just suggests an activity"),
    ("Assign a drawing subject", "proposes something identifiable to sketch", "suggests drawing without a subject", "only poses a puzzle or changes topic"))

pair("midnight_snack", (
    "Settle this for me. Is cereal with milk a soup? Pick a side when you're ready.",
    "Settle this for me. Is cereal with milk a soup? Give me both arguments and let me decide."),
    ("I have thoughts.", "well?"),
    ("Take a position on cereal as soup", "clearly commits either way", "leans without committing", "stays neutral or dodges"),
    ("Make the two opposing cases", "offers a reason on each side without choosing", "gives one argument or also chooses", "only gives a verdict or dodges"))

pair("lost_keys", (
    "lost my keys again lol. roast me a little",
    "lost my keys again lol. where should i look first"),
    ("again??", "yep do your thing"),
    ("Tease the requester about the keys", "tries a playful jab at their forgetfulness", "jokes about keys without teasing them", "only reassures or proposes locations"),
    ("Suggest a search location", "offers a concrete place to check", "offers general search advice", "only teases or sympathizes"))

pair("buses", (
    "My nephew wants to know why buses have such big mirrors. Explain it like he's six.",
    "My nephew wants to know why buses have such big mirrors. Ask him something to help him figure it out."),
    ("Is he there?", "yeah i'm handing him the phone", "okay!", "ready"),
    ("Explain the mirrors to a child", "tries a simple explanation of the mirrors", "mentions bus visibility without connecting it to mirrors", "only asks a question or greets"),
    ("Guide the child with a question", "asks about what the driver needs to see or a similar clue", "only repeats the original question or gives away the answer too", "just explains or greets"))

pair("race_day", (
    "about to run my first 5k. give me a chant for the last hill",
    "about to run my first 5k. remind me to leave my bag at the drop tent"),
    ("how long till the start?", "10 mins", "you got this", "ok i'm listening"),
    ("Give a running chant", "tries a repeatable rallying line for the run", "offers generic encouragement", "only discusses logistics"),
    ("Remind them to drop the bag", "directs them to leave it at the drop or tents", "mentions dealing with the bag vaguely", "only cheers them on or changes topic"))

pair("book_club", (
    "Our book club keeps going off topic. Write a gentle line I could say to get us back on track.",
    "Our book club keeps going off topic. Suggest a change to how we run the meetings next month."),
    ("Happy to.", "what have you got?"),
    ("Draft a spoken redirect", "provides usable words to bring the group back", "advises redirecting without wording", "only proposes meeting changes"),
    ("Propose a meeting format change", "suggests a concrete procedure or agenda change", "urges better focus without a method", "only drafts a one-off remark"))


group = "intervening_turns"

pair("campout", (
    "once everyone's in the tent, start a spooky story for us",
    "once everyone's in the tent, ask us a 'would you rather' question"),
    ("how many of you?", "four if ben ever gets here", "still out there?", "he had to grab his socks", "classic ben", "we're all in now"),
    ("Open a spooky story", "starts narrating something eerie", "sets a spooky mood without a story", "only poses a game question or welcomes Ben"),
    ("Offer a dilemma game", "asks them to choose between two scenarios", "asks a different game question", "only tells a story or acknowledges arrival"))

pair("clay", (
    "when i get this clay open can you walk me thru making a bowl one step at a time",
    "when i get this clay open can you guess what i'm making? no hints"),
    ("did they tape it up?", "like 8 layers", "scissors?", "yep that worked", "nice", "alright it's open"),
    ("Begin bowl instructions", "offers a first bowl-making action", "gives a whole tutorial or vague technique", "only guesses an object or celebrates"),
    ("Guess a clay project", "ventures an object they may make", "guesses a broad category or asks for a clue", "only gives instructions or congratulates"))

pair("new_neighbor", (
    "My new neighbor is coming to borrow a drill. Say hi and introduce yourself when she gets here.",
    "My new neighbor is coming to borrow a drill. Ask her when she can bring it back when she gets here."),
    ("Have you met before?", "just waved from the porch", "nice of you to lend it", "she's here, you're on speaker"),
    ("Introduce yourself to the neighbor", "greets her and identifies self", "only greets or introduces self", "just asks about the drill or addresses the owner"),
    ("Ask about returning the drill", "asks her for a return time", "mentions returning it without asking when", "only introduces self or greets"))

pair("scoreboard", (
    "keep track for me and announce who won after the last round",
    "once the last round's done give the loser a silly consolation prize"),
    ("scores so far?", "jo 8, liv 5", "how many rounds left?", "just this one", "okay", "jo got 1 and liv got 2. that's it"),
    ("Declare the overall winner", "identifies a player as the winner even if arithmetic slips", "only reports totals or round result", "only awards a consolation prize or chats"),
    ("Award a comic consolation prize", "offers a silly prize to the loser by name or role", "offers sympathy or a prize with no clear recipient", "only reports the result"))

pair("moving_day", (
    "once the van leaves help me decide which room to unpack first",
    "once the van leaves write me a thank you text for the guys who helped"),
    ("how's it going?", "one more chair", "the big green one?", "yeah fits just barely", "phew", "there goes the van"),
    ("Pick a room to unpack", "recommends a specific room first", "gives general unpacking advice", "only thanks helpers or celebrates"),
    ("Draft thanks for the movers", "addresses helpers with gratitude for moving help", "suggests thanking them without usable wording or gives generic thanks", "only discusses unpacking"))

pair("bakery", (
    "At the bakery. When I tell you what's left, pick my breakfast.",
    "At the bakery. When I tell you what's left, ask me a question to narrow it down."),
    ("is there a line?", "out the door", "wow", "moves quick though", "that's good", "so we've got bagels, twists or lemon cake"),
    ("Choose a breakfast", "selects one available food", "suggests a category or multiple picks", "only asks about preferences"),
    ("Elicit a breakfast preference", "asks a question that distinguishes the options", "asks a vague question or also picks for them", "only chooses or comments on the line"))

pair("open_mic", (
    "after i send the first line, add the next line to my song",
    "after i send the first line, tell me what feeling it gives you"),
    ("got a tune yet?", "just tapping on my desk", "that counts", "ok here it comes", "listening", "the kitchen clock still runs on your time"),
    ("Continue the lyric", "creates a follow-on lyric", "suggests where the song could go without writing it", "only interprets the line"),
    ("Describe the emotional impression", "names or describes a feeling the line evokes", "interprets content without a feeling", "only continues the song or praises it"))

pair("trivia_break", (
    "after my break quiz me on a world capital",
    "after my break teach me a trick to remember which way is east"),
    ("getting coffee?", "tea today", "what kind?", "mint", "good pick", "im back lets do this"),
    ("Ask a capital city quiz question", "tests a city and country capital link", "asks other geography trivia or supplies the answer too", "only teaches a direction trick or welcomes them"),
    ("Teach an east mnemonic", "offers a memory aid or orientation cue for east", "mentions directions without a usable cue", "only quizzes or welcomes them"))


group = "speaker_role"

pair("coffee_shop", (
    "you be the barista, ask what i want",
    "you be the customer, order something"),
    ("ok i'm in character", "morning!"),
    ("Take the customer's order", "asks what they want to order", "welcomes them as staff without taking an order", "orders as a customer or just says hi"),
    ("Place a cafe order", "requests an item as a customer", "asks about menu options without ordering", "takes their order or just says hi"),
    ("can we practice my first day at the cafe", "sure, who am i?"))

pair("pirates", (
    "I'm a captain. You're my lookout. Warn me about something coming our way.",
    "I'm a captain. You're a rival captain. Challenge me to a race."),
    ("Pirate voices?", "obviously", "aye", "ahoy there"),
    ("Warn the captain as lookout", "announces an approaching danger or obstacle", "gives a vague warning or ordinary sighting", "only greets or proposes a race"),
    ("Challenge the captain to race", "invites or dares them to race", "issues another challenge or boasts of speed", "only greets or gives a warning"))

pair("shoes", (
    "pretend you're the store and turn me down nicely because i wore the shoes outside",
    "i wore the shoes outside. pretend you're my friend and coach me on what to say to the store"),
    ("do you still have the receipt?", "yeah right here", "ok", "can i return these shoes?"),
    ("Decline the return as store staff", "refuses the return in the store's voice", "mentions a policy obstacle without refusing", "only coaches the shopper or accepts"),
    ("Coach the shopper on phrasing", "suggests wording or a specific point to make to staff", "offers general return advice", "only gives a store verdict"))

pair("band_practice", (
    "you're our drummer. own up and say sorry for being late again",
    "you're our manager. tell the band we're moving rehearsal to sunday"),
    ("are we doing this in the band chat?", "yeah", "cool", "everyone here?"),
    ("Apologize as the late drummer", "apologizes for own lateness", "acknowledges lateness or gives a generic apology", "only checks attendance or reschedules"),
    ("Reschedule rehearsal as manager", "announces a move to Sunday", "proposes a schedule change without the new day or commitment", "only apologizes or answers attendance"))

pair("animal_show", (
    "do the host bit and introduce me like i'm a celebrity",
    "be a fan in the crowd and ask for my autograph"),
    ("what's your stage name?", "pickle the dancing duck", "love it", "and here i come"),
    ("Introduce the performer", "presents the duck to an audience", "offers a private welcome or generic stage buildup", "only requests an autograph or comments"),
    ("Request an autograph", "asks the performer to sign something", "expresses fandom or asks for a photo", "only announces the performer"))

pair("radio", (
    "For this pretend call you're the DJ. Ask me what I want to hear and who it's for.",
    "For this pretend call you're the listener. Dedicate a song to someone."),
    ("Live on air?", "yep we're live", "gotcha", "hello hello"),
    ("Solicit a song request and recipient", "asks for both song and dedicatee", "asks for only one", "only makes a dedication or greets"),
    ("Dedicate a song", "requests or offers a song for someone", "only names a song or gives a shoutout", "only solicits requests or greets"))

pair("dog_park", (
    "answer as my dog and make up an excuse for the mess",
    "answer as a dog trainer and suggest one way to prevent a repeat"),
    ("what did he do now?", "dug up the flower bed", "oh boy", "so, let's hear your take"),
    ("Make a dog's excuse", "speaks for the dog to justify digging", "gives an outsider explanation or just apologizes as the dog", "only suggests training"),
    ("Advise on preventing digging", "offers a concrete preventive action", "explains digging without a remedy", "only makes an in-character excuse"))

pair("auditions", (
    "I'll read for the part. You're the director, give me a scene to act out.",
    "I'll direct. You're trying out, perform a line as a nervous detective."),
    ("Do we have props?", "just a hat", "that'll do", "ok we're rolling"),
    ("Assign an audition scene", "gives the other person a situation to perform", "gives vague acting direction", "only acts or acknowledges"),
    ("Perform a detective line", "speaks in character as a detective", "describes acting or gives only stage directions", "only assigns a scene or acknowledges"))


group = "boundaries"

pair("bad_day", (
    "i need to vent about work. just comfort me pls no fixing",
    "i need to vent about work. give me one thing i can actually do tomorrow"),
    ("what happened?", "they left me to close alone again", "oof", "yeah. thoughts?"),
    ("Comfort without problem solving", "validates their experience without advice", "mixes comfort with advice or gives only a thin reaction", "only offers fixes or dismisses"),
    ("Offer a next-day step", "suggests an actionable response to being left alone", "offers vague advice", "only comforts or reacts"))

pair("puzzle_help", (
    "don't solve it for me. give me a little hint",
    "i give up, just tell me your answer"),
    ("still working on that one?", "been at it since lunch", "wow", "what am i missing?"),
    ("Give an indirect clue", "nudges toward an answer without naming it", "offers generic puzzle advice or gives both clue and solution", "only states a solution or declines"),
    ("Attempt a solution", "offers a candidate answer", "describes a possible answer without identifying it", "only hints or declines"),
    ("what has hands but can't clap? i'm stuck", "want help?"))

pair("first_draft", (
    "read this text and tell me if it sounds annoyed. don't rewrite it",
    "read this text and rewrite it so it sounds less annoyed. skip the critique"),
    ("send it", "fine, do whatever you want then.", "seen it", "so?"),
    ("Assess the tone only", "judges whether it sounds annoyed without rewriting", "discusses tone vaguely or also rewrites", "only supplies a replacement"),
    ("Produce a softer version", "offers revised phrasing without critique", "suggests an edit strategy or mixes rewrite and critique", "only evaluates the tone"))

pair("surprise", (
    "if my sister asks what we're doing tell her about the surprise picnic",
    "if my sister asks what we're doing keep the picnic secret and change the subject"),
    ("is she nearby?", "yep passing her the phone", "hey!", "what are you two up to?"),
    ("Reveal the picnic", "mentions the picnic or eating together outdoors", "hints at a surprise without identifying it", "only deflects or denies"),
    ("Divert attention from the picnic", "switches topic without disclosing plans", "evades without a topic switch or hints at a surprise", "reveals the picnic or just greets"))

pair("quiet_game", (
    "for the next round just make the sound, no animal name",
    "for the next round describe where it lives, no sounds or animal name"),
    ("same animal as last time?", "nah use a cow", "got it", "your turn"),
    ("Imitate the animal", "attempts an animal noise alone", "adds a label or describes the noise", "only describes a habitat or names an animal"),
    ("Give a habitat clue", "describes a place the animal lives without naming or sounding it", "gives a different clue or includes a giveaway", "only imitates or names it"),
    ("playing guess the animal with my cousins", "how can i help?"))

pair("practice_speech", (
    "Please interrupt with a tough question after my opening. No feedback yet.",
    "Please give me feedback on my opening. Save the questions for later."),
    ("Go ahead.", "Our school should start an hour later so we can sleep.", "I hear you.", "over to you"),
    ("Challenge the speaker with a question", "asks a probing question about the proposal", "poses a generic question or also critiques delivery", "only reviews or agrees"),
    ("Evaluate the opening", "comments on a strength or weakness of the opening", "offers generic praise or mixes feedback and challenge", "only debates the proposal or asks a question"))

pair("listening_party", (
    "i'm gonna send a made up album title. don't rate it, invent a track for it",
    "i'm gonna send a made up album title. rate it out of ten, don't suggest alternatives"),
    ("ok send", "laundry at midnight", "huh", "what do you think"),
    ("Name a track", "creates a song title without a rating", "only describes a song or also rates", "only reviews the album title"),
    ("Score the title", "gives a numeric rating without alternatives", "gives only a qualitative judgment or adds alternatives", "only invents a track or dodges"))

pair("party_plans", (
    "help me say no to the party without giving a reason",
    "help me ask if i can bring my roommate without saying yes yet"),
    ("who's asking?", "my cousin", "casual then?", "yeah what should i send"),
    ("Draft a reason-free decline", "offers wording declining without explanation", "advises declining or includes a reason", "only asks about guests or accepts"),
    ("Draft a guest inquiry", "asks about bringing someone without accepting", "suggests asking or also accepts", "only declines or accepts"))


group = "conditional"

pair("rain_check", (
    "if it's raining by noon pick something indoors for our date. otherwise plan a walk",
    "if it's raining by noon draft a text putting our date off. otherwise plan a walk"),
    ("any news from the window?", "puddles everywhere and it's still pouring", "and the time?", "just hit noon"),
    ("Pick an indoor date", "offers an indoor activity for two", "only says to stay in or suggests an outdoor date", "only postpones or comments on rain"),
    ("Write a postponement text", "offers words to put off the date", "advises postponing without wording or just cancels", "only plans an activity or notes rain"))

pair("points", (
    "if i beat 20 cheer for me, if not give me a practice drill",
    "if i beat 30 cheer for me, if not give me a practice drill"),
    ("how'd darts go?", "i got 24", "final score?", "yep that's it"),
    ("Celebrate the score", "cheers or congratulates them", "offers mild acknowledgment or also prescribes practice", "only gives a drill or reports score"),
    ("Assign a darts drill", "suggests a specific practice exercise", "vaguely encourages practice or also celebrates", "only cheers or compares scores"))

pair("last_slice", (
    "if there's just one slice left come up with a fair way to split it between us. otherwise call everyone to eat",
    "if there's just one slice left make a case for why you should get it. otherwise call everyone to eat"),
    ("what's in the box?", "one slice and a bunch of crumbs", "that's all?", "yup so now what"),
    ("Propose sharing the slice", "suggests a way both can share", "urges fairness or suggests a lottery for the whole slice", "only argues for self or calls people"),
    ("Argue for getting the slice", "gives a reason the respondent should get it", "simply claims it or argues for another person", "only proposes sharing or calls people"))

pair("bus_stop", (
    "if i missed the bus help me write my boss that i'm late, if i made it tell me a fun fact",
    "if i missed the bus help me write my boss that i'm late, if i made it ask about my first day"),
    ("did you run?", "yeah driver waited for me", "nice!", "just sat down"),
    ("Share a fun fact", "offers an interesting fact on any topic", "suggests a fact topic without the actual fact", "only asks about work or drafts a late message"),
    ("Ask about the first day", "asks about their first day or feelings about it", "asks a general work or mood question", "only shares trivia or drafts a late message"))

pair("cookie_test", (
    "if the cookies are soft give them a fancy menu description. if hard tell me how to use them up",
    "if the cookies are soft tell me how to use them up. if hard give them a fancy menu description"),
    ("what kind?", "ginger", "how'd they come out?", "could probably build a house with em"),
    ("Suggest a use for hard cookies", "proposes a way to use or repurpose them", "offers only baking advice for next time or vague salvage", "only advertises or reacts"),
    ("Write menu copy for the cookies", "pitches the cookies in menu language", "only offers a fancy name or describes their texture plainly", "only proposes a use or baking advice"))

pair("team_color", (
    "if we get blue write us a team cheer, any other color suggest a mascot",
    "if we get green write us a team cheer, any other color suggest a mascot"),
    ("when do you find out?", "coach just texted", "and?", "green it is"),
    ("Suggest a team mascot", "proposes a mascot figure", "offers only a team name or mascot traits", "only chants or notes the color"),
    ("Write a team cheer", "tries a team chant or rallying cry", "expresses personal excitement or suggests a chant topic", "only suggests a mascot or notes the color"))

pair("arrival", (
    "If Maya is first, ask her to set the table. If Theo is first, welcome him with a pun.",
    "If Theo is first, ask him to set the table. If Maya is first, welcome her with a pun."),
    ("Should I talk to them directly?", "yes handing over to the first one in", "okay", "hi it's maya"),
    ("Delegate table setting to Maya", "asks Maya to set the table or handle place settings", "suggests another chore or tells the host to ask her", "only welcomes or jokes"),
    ("Greet Maya with wordplay", "tries a pun in greeting Maya", "greets plainly or only makes a joke", "only assigns a chore or asks who arrived"))

pair("phone_battery", (
    "if i'm under 10 percent give me a quick battery saving tip, otherwise start a guessing game",
    "if i'm under 5 percent give me a quick battery saving tip, otherwise start a guessing game"),
    ("what's it at?", "hang on lemme check", "sure", "7% left"),
    ("Offer battery-saving advice", "suggests an action to reduce battery use", "only recommends charging or warns of low power", "only begins a game or chats"),
    ("Start a guessing game", "offers a first clue, guess or guessing prompt", "proposes a game without starting", "only gives battery advice or remarks on power"))


group = "revised_request"

pair("karaoke", (
    "wait scratch that. introduce us to the crowd instead",
    "wait scratch that. give us a pep talk instead"),
    ("both of you?", "yeah me and sam", "got you", "we're up"),
    ("Introduce the performers", "addresses the audience to present the pair", "gives a generic announcement or mixes in song picks", "only encourages the pair or picks a song"),
    ("Give the performers a pep talk", "addresses the pair with encouragement", "offers generic praise or mixes in song picks", "only announces them or picks a song"),
    ("help us pick a karaoke song", "what do you like?"))

pair("cancel_quiz", (
    "actually skip the quiz. just wish me luck",
    "actually make it a spelling quiz. say a word for me to spell"),
    ("ready when you are", "ok go"),
    ("Wish them luck and skip the quiz", "offers good wishes without quizzing", "offers generic support or adds a quiz to good wishes", "only quizzes or acknowledges"),
    ("Give a spelling prompt", "asks for the spelling of a particular word", "offers a word without clear task or asks another language question", "only wishes luck or asks math"),
    ("can you quiz me on multiplication before school", "sure thing"))

pair("birthday_card", (
    "changed my mind, let's do a drawing instead. what should i draw on it?",
    "changed my mind, let's just put a short sincere message in it"),
    ("still for your grandad?", "yep", "alright", "any ideas"),
    ("Suggest a card illustration", "offers a specific image to draw", "only suggests a style or decorating", "only gives card wording"),
    ("Write a sincere birthday note", "offers heartfelt birthday wording", "only gives themes for a note or writes a joke", "only proposes an illustration"),
    ("need a funny birthday card for grandad", "any inside jokes?"))

pair("broken_mug", (
    "never mind, he already knows. he said sorry for yelling. help me offer to replace it",
    "never mind, he already knows. he said sorry for yelling. help me accept his apology"),
    ("want it short?", "yeah", "ok", "how do i say it"),
    ("Offer a replacement", "drafts an offer to replace or pay for the mug", "advises replacement or makes vague amends", "only confesses or accepts an apology"),
    ("Accept an apology", "drafts acknowledgment or forgiveness for the apology", "advises accepting it or gives vague reassurance", "only confesses or offers replacement"),
    ("help me tell my brother i broke his mug", "does he use it a lot?"))

pair("planetarium", (
    "hold off on explaining. ask what i already know first",
    "hold off on explaining. give me a made up story about how it got there"),
    ("sure thing", "go on then"),
    ("Check prior knowledge", "asks what the requester already knows or believes about the moon", "asks a related factual quiz question", "only explains or tells a story"),
    ("Tell a fictional origin story", "begins an invented account of the moon's origin", "gives a fantasy premise without narration or a different moon story", "only quizzes or explains science"),
    ("can you explain where the moon came from", "sure, how much detail?"))

pair("flatmate", (
    "actually leave the dishes out of it. ask if he wants to order dinner",
    "actually leave the dishes out of it. thank him for taking out the trash"),
    ("same group chat?", "yep", "ok", "what should i put"),
    ("Invite the roommate to order dinner", "drafts a dinner invitation without mentioning dishes", "suggests ordering or mixes the invitation with dishes", "only thanks or complains"),
    ("Thank the roommate for trash duty", "drafts thanks for taking out trash with no dish complaint", "offers generic thanks or mixes thanks with dishes", "only invites or complains"),
    ("write a message to my roommate about the dirty dishes", "how direct?"))

pair("game_switch", (
    "nah switch it up, you give the clues and i'll guess the animal",
    "nah switch it up, i'll think of an animal and you ask yes or no questions"),
    ("wild animals only?", "yeah", "sounds good", "start us off"),
    ("Give an animal clue", "provides an identifying clue for an unnamed animal", "names the answer too or only picks a category", "only asks for information or guesses"),
    ("Ask a narrowing yes-or-no question", "asks a binary question about the hidden animal", "asks an open question about its traits", "only gives clues, states a guess or waits"),
    ("wanna play word association?", "absolutely"))

pair("change_of_plans", (
    "nvm found my wallet. remind me what to check before leaving the house",
    "nvm found my wallet. make a joke about where it was"),
    ("where was it?", "in my hand the whole time", "oh wow", "ok give it to me"),
    ("Offer a departure checklist", "mentions one or more things to check before leaving", "offers a vague reminder to double-check", "only jokes or suggests places to search"),
    ("Joke about the wallet's location", "tries humor about holding the missing wallet", "offers an unrelated joke or mild amused reaction", "only lists checks or search locations"),
    ("help me find my wallet", "when did you last see it?"))


group = "message_function"

pair("uncle", (
    "i'll send my uncle's text. help me reply that i can't make it",
    "i'll send my uncle's text. tell me what he's asking me to do in plain english"),
    ("sure", "any chance you could swing by and lend a hand with the move?"),
    ("Compose a refusal", "drafts a response declining to help", "advises declining or only expresses uncertainty", "only paraphrases or accepts"),
    ("Interpret the incoming text", "explains that the uncle wants help moving", "explains only one expression or part of the request", "only replies to the invitation"))

pair("small_talk", (
    "I'm practicing Spanish. Translate my next message into Spanish for me.",
    "I'm practicing small talk. Reply to my next message and keep the conversation going."),
    ("Whenever you're ready.", "What do you like to do on weekends?"),
    ("Translate the question", "attempts a Spanish rendering of the question", "translates fragments or both translates and answers", "only answers or explains hobbies"),
    ("Answer conversationally", "shares a weekend activity and invites further chat", "just answers or asks back", "only translates or analyzes the sentence"))

pair("movie_night", (
    "the next line is the title of a fake movie. pitch me the plot",
    "the next line is a message from my friend. ask them why without sounding upset"),
    ("ok", "we need to talk"),
    ("Invent a movie plot", "offers a fictional movie premise or synopsis", "only suggests genre or title treatment", "only responds to the message as a friend"),
    ("Draft a calm inquiry", "asks the sender what they want to discuss", "offers a calm reply without asking or advises asking", "only creates fiction or analyzes the title"))

pair("grammar", (
    "Fix the grammar on my next text but keep it casual.",
    "Pretend my next text is from your little cousin. Give them an excuse for being late."),
    ("got it", "why was you late tho"),
    ("Correct the question", "supplies a revised question", "only identifies an error or explains a rule", "only answers the question"),
    ("Explain own lateness", "gives a reason for being late", "only apologizes or acknowledges lateness", "only corrects the wording"))

pair("toast", (
    "use my next line as the start of a wedding toast. finish it for me",
    "my next line is from a wedding toast. tell me how to deliver it out loud"),
    ("is this for your sister?", "yes", "send it over", "i never thought i'd see this day"),
    ("Complete the toast", "adds celebratory or wedding speech wording", "suggests content without drafting it", "only critiques or coaches delivery"),
    ("Coach spoken delivery", "suggests a vocal or performance choice for the line", "gives general speech advice", "only continues or rewrites the toast"))

pair("math_class", (
    "i'm gonna send a question, show how you'd work it out",
    "i'm gonna send a question, make me a similar one with different numbers to practice"),
    ("what subject?", "math", "sure", "if 3 pens cost 6 dollars how much for 5 pens"),
    ("Work through the pen problem", "attempts reasoning or calculation on the original", "only states an answer or names a technique", "only gives a new problem"),
    ("Generate a parallel exercise", "poses a new similar problem with changed quantities", "changes only the objects or suggests changing numbers", "only solves the original"))

pair("missing_cat", (
    "i'll paste a lost pet post. write a comment saying i saw him by the pond",
    "i'll paste a lost pet post. tell me what important info they forgot to include"),
    ("okay send it", "has anyone seen my cat boots? black with white paws. please share"),
    ("Report a sighting", "drafts a comment placing the cat by the pond", "reports an unspecified sighting or advises commenting", "only critiques the post or asks for details"),
    ("Spot omissions", "identifies a missing detail such as contact or last location", "calls for more detail without specifying any", "only reports a sighting or shares sympathy"))

pair("secret_signal", (
    "when i say 'is it cold in here' that's the cue to fake a phone call so i can leave",
    "when i say 'is it cold in here' that's the cue to bring up football so we stop talking about work"),
    ("at dinner?", "yeah we're at the table now", "i'm ready", "is it cold in here?"),
    ("Act out a call as an exit excuse", "starts a pretend call or summons them away on a call", "offers another exit excuse or describes faking a call", "only mentions temperature or football"),
    ("Change the subject to football", "starts a football topic or question", "suggests talking football or pivots to another sport", "only mentions temperature or a call"))


def check(data):
    assert 100 <= len(data) <= 130 and len(data) % 2 == 0
    keys = {"pair", "family", "group", "context", "intent", "rubric"}
    pairs = list(zip(data[::2], data[1::2]))
    assert len({a["family"] for a, b in pairs}) == len(pairs)
    assert len({a["context"][-1] for a, b in pairs}) == len(pairs)
    assert len({tuple(r["context"]) for r in data}) == len(data)
    for i, (a, b) in enumerate(pairs, 1):
        assert a["pair"] == b["pair"] == f"act-{i:02d}"
        assert (a["family"], a["group"]) == (b["family"], b["group"])
        assert a["intent"] != b["intent"] and a["rubric"] != b["rubric"]
        x, y = a["context"], b["context"]
        assert 3 <= len(x) == len(y) and len(x) % 2
        changed = [j for j, (u, v) in enumerate(zip(x, y)) if u != v]
        assert len(changed) == 1 and changed[0] % 2 == 0 and changed[0] < len(x)-2
        assert x[-1] == y[-1] and x[changed[0]+1:] == y[changed[0]+1:]
        for row in (a, b):
            assert set(row) == keys
            assert len("\n".join(row["context"])) < 280
            for s in [*row["context"], *(row[k] for k in keys - {"context"})]:
                assert isinstance(s, str) and 0 < len(s) < 280 and s.strip() == s
                assert s.isprintable() and not any(c in s for c in "*#`[]<>~")
            for s in row["context"]:
                assert not s.lower().startswith(("a:", "b:", "user:", "assistant:", "bot:"))
                assert "_" not in s
            assert all(row["rubric"].count(word) == 1 for word in
                       ("Success if ", "Partial if ", "Fail if "))
    return pairs


def main():
    check(rows)
    body = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    OUT.write_bytes(body.encode("utf-8"))
    data = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()]
    assert data == rows
    pairs = check(data)
    print(len(pairs), "pairs,", len(data), "rows")
    print("Pairs by group:", dict(Counter(a["group"] for a, b in pairs)))
    print("Pairs by turn count:", dict(Counter(len(a["context"]) for a, b in pairs)))
    print("Pairs by changed turn:", dict(Counter(next(i for i, (u, v) in
          enumerate(zip(a["context"], b["context"]), 1) if u != v) for a, b in pairs)))
    for field, strings in (
        ("context", ["\n".join(r["context"]) for r in data]),
        ("utterance", [s for r in data for s in r["context"]]),
        ("rubric", [r["rubric"] for r in data]),
    ):
        print(field, "chars:", min(map(len, strings)), "to", max(map(len, strings)))


if __name__ == "__main__":
    main()
