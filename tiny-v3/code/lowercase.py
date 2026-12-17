"""An input normalization check for the ordinary and primary arms."""
from forecast import *
from benchmark import pairsummary
def score(name):
    meta=json.loads((P/'results'/(name+'.json')).read_text())
    assert checksum(P/'models'/(name+'.safetensors'))==meta['sha']
    m=getmodel(name);info=named(name)
    assert info['mode'] in ('ntp','ema_nce')
    head=gethead(m,name,info['mode'])
    if head is not None:
        path=P/'models'/(name+'.ema.safetensors')
        assert path.is_file() and checksum(path)==meta['ema_sha']
        ema=mkmodel(file=path,precision=mx.float32)
        q0,t0=train_centers(m,name,info,head,ema)
    out={}
    for key in ('pending','switch'):
        original=readrows(P/'sealed'/(key+'.jsonl'))
        rs=[dict(r,context=[s.lower() for s in r['context']]) for r in original]
        pp=make_pairs(rs)
        assert [r for p in pp for r in p]==rs
        assert all(a['context']!=b['context'] for a,b in pp)
        assert max(map(len,prompts_of(rs)))<=183
        assert all(ids(r['context'])==t for r,t in zip(rs,prompts_of(rs)))
        generated=respond(m,[{'context':r['context']} for r in rs],0.)
        paired=pairsummary(pp,generated)
        pref=forced(m,pp,prompts_of,patch=False)
        out[key]={'pair':paired['pair'],'hit':paired['hit'],'joint':[int(sum(x['baseline'])>0) for x in pref]}
        if head is not None:
            q,t,_=predict_word(m,name,rs,info,head,ema)
            out[key]['read']=match(u(q-q0),u(t-t0))['outcome']
    update_json(P/'results'/('lower-'+name+'.json'),out)
    print(name,'done',len(out),flush=True)
if __name__=='__main__':
    os.umask(0o077);check_freeze()
    for name in sys.argv[1:]:score(name)
