"""Test the split encoder, including actual gradients, causal isolation and cached logits."""
from learn import *
import split_net,learn
from model import KVCache
from benchmark import check_freeze
def energy(tree,prefix):
    terms=[mx.sum(x**2) for k,x in tree_flatten(tree) if k.startswith(prefix)]
    return mx.sqrt(sum(terms)).item() if terms else 0.
def check():
    check_freeze();mx.random.seed(227)
    b=asmx(load('devsim'),slice(0,10));seq,s,l,t,p,y=b
    m=split_net.frozen_table(precision=mx.float32)
    m.bridge_depth=3
    teacher=mkmodel(precision=mx.float32)
    standard,z0=split_net._original_transfer(m,seq,s,3,K)
    base=TrainingBundle(m,'ema_nce')
    assert not any('emb.' in k for k,x in tree_flatten(base.trainable_parameters()))
    def terms(b,*xs):
        value=extended_objective(b,*xs,mode='ema_nce',teacher=teacher,depth=3,scale=.17)
        return value[1]
    for separate in [False,True]:
        split_net.configure(separate)
        x,z=bridge.transfer(m,seq,s,3,K)
        assert mx.max(mx.abs(x-standard)).item()<1e-5
        edit=mx.where(mx.arange(seq.shape[1])[None,:]<=s[:,None],seq,54)
        zz=bridge.transfer(m,edit,s,3,K)[1]
        assert mx.max(mx.abs(zz-z0)).item()<1e-6
        # With fixed mid-layer activations the original context no longer matters.
        other=mx.where(mx.arange(seq.shape[1])[None,:]<=s[:,None],54,seq)
        x2,_=bridge.transfer(m,other,s,3,K,z)
        assert mx.max(mx.abs(x-x2)).item()<1e-6
        # Query the two losses identically. Derivatives from the word objective
        # must vanish in all 3 lower blocks only for the separated variant.
        norms=[]
        for loss in [0,1]:
            fn=lambda bundle,*args:terms(bundle,*args)[loss]
            value,g=nn.value_and_grad(base,fn)(base,*b)
            assert np.isfinite(value.item())
            en=np.array([energy(g,'net.blocks.'+str(j)+'.') for j in range(6)])
            assert energy(g,'net.emb.')==0 and np.isfinite(en).all()
            if loss==0:
                assert ((en[:3]==0).all() if separate else (en[:3]>0).all())
                assert (en[3:]>0).all() and energy(g,'predictor.')==0
            else:
                assert (en[:3]>0).all() and (en[3:]==0).all() and energy(g,'predictor.')>0
            norms.append(en.tolist())
        init,cache=bridge.prefill(m,seq[:,:-1],s,3)
        golden=logits(m,x)
        all_logits=[logits(m,init)]
        for j in range(K-1):
            idx=mx.minimum(s+1+j,seq.shape[1]-1)
            all_logits.append(m(seq[mx.arange(len(s)),idx,None],cache)[:,0,:])
        err=mx.max(mx.abs(mx.stack(all_logits,axis=1)-golden)).item()
        assert err<.0004,err
        print('PASS split',separate,'max cache error',err, 'loss gradient norms by block',np.round(norms,4).tolist(),flush=True)
    assert n_params(m)==9999168 and n_params(base)==10369792
    print('PASS embedding frozen, causal isolation, no bypass, token and prediction gradients, cached inference')
if __name__=='__main__':check()
