from testmodel import *
examples=[
['yo whats up'],['i finally got that job!!'],['my dog died today'],['my computer keeps crashing when i open minecraft, any ideas?'],['wanna play minecraft later?'],['should we get sushi or pizza?'],['what do you think about training a tiny ai to talk like me?'],['im feeling pretty bad about failing my exam'],['i locked my keys in the car again'],['do you like cats or dogs more?'],['hey are you free at 8 tonight?'],['whats your name?'],
['can you say tangerine'],['my name is andy','ok','whats my name?'],['i just got a puppy named Bean.','aww','what is my puppy called?'],['i bought a boat','nice','what did i buy?'],['who are you'],['hi'],['how are you'],['what are you doing'],['lol'],['i just built my own cpu'],['i need a hug'],['what should i do today'],['i love you'],['what music do you like?'],['my favorite color is green','nice','i meant yellow','ok','whats my favorite color?'],['what games do you play?'],['what is 2 + 2?'],['tell me a joke'],['wait thats so cool'],['do you know teto?'],['whats your favorite food'],['why are you so small'],['i have a cat'],['what do you think about minecraft']]
for name in sys.argv[1:]:
 m=load(name);mx.random.seed(486)
 outs=batches(m,[context(x) for x in examples for _ in range(2)],float(os.getenv('TEMP','.67')))
 for q,a,b in zip(examples,outs[::2],outs[1::2]):print(q[-1],'=>',a,' // ',b)
