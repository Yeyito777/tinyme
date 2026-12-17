"""Can a blind two-alternative readout recover the paired reply from the latent forecast?
Diagnostic only. Uses the answer options offline and never changes the model's prompt.
"""
from diagnose import *
from prefs import make_pairs,make_batch
def predict_word(m,name,rows,spec,bundle,teacher):
    mode=spec['mode'];depth=spec['depth']
    ps=prompts_of(rows)
    pred=[];truth=[];slots=[]
    for i in range(0,len(ps),64):
        data=rows[i:i+64]
        qs=[(p,tok.encode(' '+r['accept'][0]+'\n')) for p,r in zip(ps[i:i+64],data)]
        seq,s,l,k=make_batch(qs)
        z=bridge.states(m,seq[:,:-1],s,depth).astype(mx.float32)
        slots.append(np.asarray(z[:,1]))
        if mode in ('reply','reply_wrong'):
            q=z
            t=answer_target(m,seq,s,l,depth)
        elif mode.startswith('ema_') and not mode.startswith('ema_state'):
            q=bundle.predictor(z.reshape(len(data),640))
            if mode=='ema_mixed':q=q.reshape(len(data),2,320).mean(1)
            t=future_target(teacher,seq,s,l,depth)
        elif mode.startswith('ema_state'):
            # Use a single shared neutral action across both candidates to avoid
            # feeding the correct action label to the readout.
            q=bundle.predictor(z.reshape(len(data),640)).reshape(-1,2,320)[:,1]
            a=alloc(len(data))
            for j,r in enumerate(data):
                ids,part=target_text('repeat',r['accept'][0])
                a['target'][j,:len(ids)]=ids
                a['parts'][j,:len(ids)]=part
            t=clean_target(teacher,mx.array(a['target'].astype(np.int32)),mx.array(a['parts'].astype(np.int32)),depth)[:,1]
        elif mode in ('labels','ntp'):
            q=z[:,1]
            v=m.emb.weight.astype(mx.float32)
            t=mx.stack([v[mx.array(tok.encode(' '+r['accept'][0]))].mean(0) for r in data])
        else:
            raise ValueError(mode)
        mx.eval(q,t)
        pred.append(np.asarray(q));truth.append(np.asarray(t))
    q=np.concatenate(pred)
    t=np.concatenate(truth)
    # Raw and centered cosine. Independent of which prompt starts the pair.
    return q,t,np.concatenate(slots)
def compare(q,t):
    score=(flatten(q)*flatten(t)).sum(-1)
    control=(flatten(q)*flatten(t)[np.arange(len(t))^1]).sum(-1)
    d=score-control
    pair_score=d.reshape(-1,2)
    return dict(match=mean(pair_score.sum(1)>0),one=mean(d>0),strict=mean((pair_score>0).all(1)),
                margin=mean(d),bits=(pair_score.sum(1)>0).astype(int).tolist())
def all_sets(name,dev=False):
    arg=named(name);m=getmodel(name)
    mode=arg['mode']
    head=gethead(m,name,mode)
    ema=P/'models'/(name+'.ema.safetensors')
    teacher=None
    if mode.startswith('ema_'):
        if not dev:assert ema.is_file(),ema
        teacher=mkmodel(ema,precision=mx.float32) if ema.exists() else m
    out={}
    for group in (['dev'] if dev else ['pending','switch']):
        if group=='dev':pp=devpairs()[0]
        else:pp=make_pairs(readrows(P/'sealed'/(group+'.jsonl')))
        rows=[r for p in pp for r in p]
        q,t,z=predict_word(m,name,rows,arg,head,teacher)
        out[group]=dict(center=compare(c(q),c(t)),raw=compare(u(q),u(t)),teacher_saved=ema.exists())
    return out
if __name__=='__main__':
    from benchmark import check_freeze
    dev='--dev' in sys.argv
    if not dev:check_freeze()
    for n in sys.argv[1:]:
        if n=='--dev':continue
        score=all_sets(n,dev)
        print(n,{k:[score[k]['center']['match'],score[k]['center']['strict']] for k in score},flush=True)
        update_json(P/'results'/(('devread-' if dev else 'read-')+n+'.json'),score)
