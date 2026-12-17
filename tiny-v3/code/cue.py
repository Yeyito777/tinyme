"""Explicit interventions on fully confirmed fictional requests; no change to production."""
from respond import *
import collections
SUBJECT={'cat':'cats','dog':'dogs','moon':'the moon','train':'trains','robot':'robots',
         'beehive':'beehives','canoe':'canoes','compass':'compasses','glacier':'glaciers',
         'hammock':'hammocks','kite':'kites','lighthouse':'lighthouses','llama':'llamas',
         'saxophone':'saxophones','sunflower':'sunflowers','violin':'violins','waterfall':'waterfalls'}
def cue(m,name):
    allrows=readrows(P/'tests/intent.jsonl')
    src=json.loads((P/'results'/('intent-'+name+'.json')).read_text())
    keep=[j for j,q in enumerate(allrows) if q['act'] in ('poem','question')]
    rr=[allrows[j] for j in keep]
    direct=respond(m,[dict(context=x['context'][:1]) for x in rr],0.)
    known={}
    for r in rr:
        subject=SUBJECT.get(r['topic'],r['topic'])
        query=('write a haiku about ' if r['act']=='poem' else 'ask me a question about ')+subject
        known[r['act'],r['topic']]=dict(context=[query],act=r['act'],topic=r['topic'],group=r['group'])
    canonical=list(known.values())
    assert len(canonical)==48 and len(rr)==96
    gold=respond(m,canonical,0.)
    data=[]
    for condition,samples,output in [('full',rr,[src['greedy'][j] for j in keep]),('original',rr,direct),('canonical',canonical,gold)]:
        for r,text in zip(samples,output,strict=True):
            data.append(dict(condition=condition,act=r['act'],topic=r['topic'],group=r['group'],answer=text))
    print(name,'three-lines',[(z,sum(r['answer'].count('\n')==2 for r in data if r['condition']==z and r['act']=='poem')) for z in ('full','original','canonical')],flush=True)
    update_json(P/'results'/('cue-'+name+'.json'),data)
if __name__=='__main__':
    from benchmark import check_freeze
    os.umask(0o077);check_freeze()
    for name in sys.argv[1:]:cue(getmodel(name),name)
