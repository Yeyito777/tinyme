from respond import *
from prefs import *
def test():
    for depth in (2,4):
        m=getmodel('v2')
        m.bridge_depth=depth
        pairs=[]
        for i in range(3):
            a,b=[['blue','red'],['team','building'],['fish','candy']][i]
            x=[dict(context=['say '+s,'are you sure?','really '+('really '*i)+'yes'],accept=[s],reject=[t]) for s,t in [(a,b),(b,a)]]
            pairs.append(x)
        preferences=forced(m,pairs,prompts_of,depth)
        # If the slots alone carry the information then exchanging the two
        # prefix states must negate the sum of correct vs incorrect margins.
        error=max(abs(sum(z['baseline'])+sum(z['swap'])) for z in preferences)
        assert error<1e-4,error
        rows=[x for a in pairs for x in a]
        ps=prompts_of(rows)
        qs=[(p,tok.encode(' two different ways\n')) for p in ps]
        seq,s,l,k=make_batch(qs)
        out,z=bridge.transfer(m,seq,s,depth,k)
        a=logits(m,out)
        init,cache=bridge.prefill(m,seq,s,depth)
        preds=[logits(m,init)]
        for j in range(k-1):
            x=seq[mx.arange(len(s)),s+j+1,None]
            preds.append(m(x,cache)[:,0,:])
        err=mx.max(mx.abs(mx.stack(preds,axis=1)-a)).item()
        assert err<3e-4,err
        preds=respond(m,rows,0.,cap=15)
        again=respond(m,rows,0.,cap=15,bs=1)
        assert preds==again
        print('PASS, depth',depth,'cache max logit error',err,'swapped margin error',error,n_params(m))
    m=getmodel('v2')
    print('dense forced',len(forced(m,pairs,prompts_of)))
    assert respond(m,rows,.67,seed=100,bs=1)==respond(m,rows,.67,seed=100,bs=6)
    print('PASS fixed-quantile sampling agreement across batch sizes')
if __name__=='__main__':test()
