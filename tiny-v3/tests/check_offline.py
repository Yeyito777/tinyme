"""End-to-end smoke test with wholly artificial scores. Never reads the sealed questions."""
from pathlib import Path
import tempfile, sys, random, json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
import stats, judging, intervals, meter
def cases(sizes):
    out=[]
    for s,(groups,templates,reps) in enumerate(sizes):
        rows=[]
        for g in range(groups):
            for t in range(templates):
                for k in range(reps):
                    for a,b in [('tea','milk'),('milk','tea')]:
                        rows.append(dict(pair=f'{g}-{t}-{k}',family=str(t),group=str(g),accept=[a],reject=[b],context=[a]))
        out.append(rows)
    return out
def exercise():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);r=p/'results';j=p/'judging'
        stats.P=judging.P=p;stats.R=judging.R=r;judging.J=j
        for d in (r,j,p/'sealed',p/'notes'):d.mkdir()
        data=cases([(6,12,3),(5,8,4),(7,8,1),(9,4,1)])
        for name,rows in zip(['pending','switch','actions','casual'],data):
            for x in rows:x['rubric']='Example'
            (p/'sealed'/f'{name}.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows))
        methods={'ordinary':'ntp','longer':'ntp','primary':'ema_reply','labels':'labels'}
        names={'v2':['v2','v2sample_2']}
        for arm in methods:names[arm]=[arm+'0',arm+'1']
        plan=dict(names=names,methods={k:dict(mode=v,weight=1,steps=4,depth=4) for k,v in methods.items()},seeds=[1,2],samplers=[3,4])
        stats.write(p/'notes/plan.json',plan)
        for arm,ns in names.items():
            yes=int(arm=='primary')
            for i,name in enumerate(ns):
                rec=dict(name=name,sha='v2' if arm=='v2' else name,sampler_seed=3+i,dm={'token_nll':4.},legacy={k:{step:[0,1] for step in ['greedy','sample']} for k in ['heldout','final']},
                         scenarios=[dict(draws=['test'],greedy='test')]*8,seconds=0,cases={},social={})
                for suite,count in [('pending',216),('switch',160)]:
                    outputs=[('tea' if j%2==0 else 'milk') if yes else 'ok' for j in range(count*2)]
                    rec['cases'][suite]={step:dict(pair=[yes]*count,hit=[yes]*count*2,reply=outputs) for step in ['greedy','sample']}
                    rec['cases'][suite]['prefs']=[dict(baseline=[yes,0],sham=[0,0],swap=[-1,-2])]*count
                for key,count in [('actions',112),('casual',72)]:rec['social'][key]={'sample':['yay' if yes else 'oh']*count}
                stats.write(r/f'test-{name}.json',rec)
                if arm!='v2':
                    stats.write(r/f'{name}.json',dict(sha=name,args=dict(mode=methods[arm],seed=i+1,depth=4,scale=1),steps=4,
                         param_count=9999168,initial='v2',targets=9,examples=1,train_s=1,step_ms=1,trainable=9999168,batch_hash='same'))
        # Avoid reading even training replies in the mock.
        meter.training_text=lambda:(set(),set())
        summary=stats.aggregate()
        assert abs(summary['comparisons']['primary-ordinary']['greedy']['delta']-1)<1e-10
        assert summary['scores']['primary']['failures']['pending']['both_hit']==1.
        assert summary['scores']['ordinary']['failures']['switch']['no_candidate_either']==1.
        judging.mix()
        for folder in j.iterdir():
            if not folder.is_dir():continue
            tests=stats.rows(folder/'items.jsonl')
            lines=[x['row']+' '+' '.join('22' if opt=='yay' else '01' for opt in x['replies'].values()) for x in tests]
            (folder/'grades.txt').write_text('\n'.join(lines))
        judging.evaluate()
        got=stats.read(r/'judgement.json')
        for suite in got:
            assert got[suite]['ordinary']['full']==0
            assert got[suite]['primary']['full']==1
            assert got[suite]['primary-ordinary']['fit']['delta']==2
            assert got[suite]['primary-ordinary']['fit']['loss']==0
            assert got[suite]['agreement']['fit']['kappa']==1
        print('PASS complete scoring, blinding, synthetic perfect and null recoveries')
if __name__=='__main__':
    intervals.test()
    exercise()
