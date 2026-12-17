"""Supplementary reproducible stress test. Distinguish available words from arbitrary symbols.
No examples from the independent tests are involved. CMUdict words may include surnames.
"""
from data import *
from meter import cmu
from collections import defaultdict
import random,re
def lengths(word):
    return len(tok.encode(' '+word)),len(word)
def generate():
    rng=random.Random(9471)
    labels=set(json.load((P/'corpus/classes.json').open())[1])
    used=set()
    for kind in ['sim','acts']:
        for row in readrows(P/'corpus'/(kind+'.jsonl')):
            used.update(re.findall(r'\w+',' '.join(row['context']+[row['answer']]).casefold()))
    frames=[
      ['just repeat this word back to me, {x}'],
      ['say the word {x}','wait really?','yeah please try'],
      ['the word is {y}','alright','wait i mean {x} instead','gotcha','what word did i want?'],
      ['the two words are {x} and {y}','ok','which one did i say first?'],
      ['the two words are {y} and {x}','ok','which one did i say last?']]
    avoid=set(re.findall(r'\w+',str(frames)))|{'me','none','you','they','sorry','hello','yeah','okay'}
    pool=defaultdict(list)
    for word in sorted(cmu()):
        if len(word)>=4 and word.isascii() and word.isalpha() and word not in labels|avoid and word not in used:
            pool[lengths(word)].append(word)
    for bucket in pool.values():rng.shuffle(bucket)
    rows=[]
    for tokens in (1,2,3):
        eligible=[word for word in sorted(labels-avoid) if len(word)>=4 and word.isalpha() and lengths(word)[0]==tokens and len(pool[lengths(word)])>=10]
        rng.shuffle(eligible)
        assert len(eligible)>=48,(tokens,len(eligible))
        for idx in range(24):
            a,b=eligible[2*idx:2*idx+2]
            ua,ub=[pool[lengths(w)].pop() for w in (a,b)]
            for membership,u,v in [('focus',a,b),('fresh',ua,ub)]:
                for j,shape in enumerate(frames):
                    for value,foil in [(u,v),(v,u)]:
                        c=[s.format(x=value,y=foil) for s in shape]
                        rows.append(dict(pair=f'{tokens}-{idx}-{membership}-{j}',family=f'{tokens}-{idx}',group=f'{membership}-{tokens}',task=j,
                                         context=c,accept=[value],reject=[foil]))
    assert len(rows)==1440
    path=P/'dev'/'stress.jsonl'
    path.write_text(''.join(json.dumps(x)+'\n' for x in rows))
    print(len(rows),'rows',len(set(tuple(x['context']) for x in rows)),'unique')
def check(names):
    from respond import getmodel,respond,grouped,hit,mean,update_json
    rows=readrows(P/'dev/stress.jsonl')
    for name in names:
        out=respond(getmodel(name),rows,0.)
        z=np.array([hit(a,r['accept'],r['reject']) for r,a in zip(rows,out)]).reshape(-1,2).prod(1)
        groups=[x['group'] for x in rows[::2]]
        tasks=[str(x['task']) for x in rows[::2]]
        summary=dict(paired=mean(z),groups=grouped(z,groups),tasks=grouped(z,tasks),bits=z.tolist())
        print(name,summary['groups'],summary['tasks'],flush=True)
        update_json(P/'results'/('lex-'+name+'.json'),summary)
if __name__=='__main__':
    if len(sys.argv)==1:generate()
    else:check(sys.argv[1:])
