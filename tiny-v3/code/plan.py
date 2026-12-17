"""Choose among completed, equal-budget pilots before looking at independent tests."""
import random,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def score(name):
    rec=json.loads((P/'results'/(name+'.json')).read_text())
    info=json.loads((P/'results'/('pilot-'+name+'.json')).read_text())['result']
    assert rec['steps']==960 and rec['args']['seed']==101 and not rec['args']['bridge']
    return dict(name=name,paired=info['paired'],sim=rec['valid']['devsim'],form=info['form'],focus=info['focus'],
                mode=rec['args']['mode'],weight=rec['args']['scale'])
def selection():
    options=[score(n) for n in ['dema','dreply','dstate','dnce','ddiff']]
    best=max(p['paired'] for p in options)
    choices=[p for p in options if best-p['paired']<=.02]
    for p in choices:
        def rank(k,s):
            return 1+sum(s*q[k]>s*p[k] for q in choices)+.5*(sum(q[k]==p[k] for q in choices)-1)
        p['ranks']=[rank('sim',-1),rank('form',1),rank('focus',1)]
    pick=min(choices,key=lambda p:(sum(p['ranks']),-p['paired'],p['sim'],p['name']))
    return options,pick
def main():
    options,best=selection()
    selected=best['mode']
    wrong={'reply':'reply_wrong','ema_reply':'ema_wrong','ema_nce':'ema_nce_wrong','ema_pair':'ema_pair_wrong','ema_state':'ema_state_wrong'}[selected]
    plan={'seeds':[719,1291,2137,4441,6151],'samplers':[8369,10563,14729,17927,20849],
        'pilot_candidates':options,'selected':best,'methods':{},'names':{'v2':['v2']+[f'v2sample_{j}' for j in range(2,6)]}}
    def add(key,tag,mode,weight,steps=960):
        if key!='longer' and any(v['mode']==mode for v in plan['methods'].values()):return
        plan['methods'][key]=dict(mode=mode,weight=weight,steps=steps,depth=4)
        plan['names'][key]=[f'm{j+1}{tag}' for j in range(5)]
    add('ordinary','o','ntp',0.)
    add('primary','j',selected,best['weight'])
    add('labels','l','labels',.10)
    add('longer','x','ntp',0.,1024)
    add('state','s','ema_state',.8)
    add('future','f','ema_reply',.8)
    add('contrastive','c','ema_nce',.17)
    add('placebo','p',wrong,best['weight'])
    rng=random.Random(19078)
    order=[]
    for i in range(5):
        pool=list(plan['methods'])
        rng.shuffle(pool)
        order.append(pool)
    plan['order']=order
    dest=P/'notes/plan.json'
    assert not dest.exists()
    dest.write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(plan['selected']));print('arms',list(plan['methods']))
if __name__=='__main__':main()
