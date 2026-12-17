"""Check every displayed reply, run choice and context against the scored artifacts."""
from pathlib import Path
import re,json,sys
P=Path(__file__).resolve().parents[1]
root=P/'report'
def read(p):return json.loads(p.read_text())
def run(path):
    source=path.read_text()
    assert not re.search(r'\b(?:src|href)=[\x22\x27](?:file:|/Users/|/home/|http://)',source)
    assert not any(x in source for x in ['<iframe','fetch(','XMLHttpRequest','localStorage','sessionStorage','document.cookie'])
    note=re.search(r'<script type="application/json" id="labdata">(.*?)</script>',source,flags=re.S)
    assert note is not None
    data=json.loads(note[1]);assert len(data['scores'])==8
    v=read(P/'notes/plan.json')
    n=0;ctx=0
    for group,sets in data['examples'].items():
        items=[x for row in sets for x in row['views']]
        ctx+=len(items)
        if group!='haiku':
            inputs=[json.loads(s) for s in (P/f'sealed/{group}.jsonl').read_text().splitlines()]
            assert len(inputs)==len(items)
            for x,q in zip(items,inputs,strict=True):
                assert x['context']==q['context']
                if 'accept' in q:assert x['goal']=='Expected word · '+q['accept'][0]
                if 'rubric' in q:assert x['rubric']==q['rubric']
        for k,arm in enumerate(['v2','ordinary','primary','labels']):
            for i,name in enumerate(v['names'][arm]):
                result=read(P/f'results/test-{name}.json')
                for m,mode in enumerate(['greedy','sample']):
                    if group=='haiku':
                        expected=[(case['greedy'] if mode=='greedy' else case['draws'][0]) for case in result['scenarios']]
                    elif group in ['actions','casual']:expected=result['social'][group][mode]
                    else:expected=result['cases'][group][mode]['reply']
                    actual=[x[mode][k] if i==0 else x['additional'][i-1][m][k] for x in items]
                    assert actual==expected,(arm,group,name,mode)
                    n+=len(actual)
    assert ctx==944 and n==37760
    assert set(data)=={'examples','scores','scorenotes'}
    print('PASS',ctx,'synthetic contexts and',n,'renderable replies across all runs')
if __name__=='__main__':run(root/(sys.argv[1] if len(sys.argv)>1 else 'tinyme-v3.html'))
