"""Verify the gradients of the four-block reader at the actual common starting weights."""
from check_split import *
from pathlib import Path
import json
def check_warm():
    check_freeze()
    mx.random.seed(227)
    anchor=P/'models/dbridge0.safetensors'
    assert checksum(anchor)==json.loads((P/'results/dbridge0.json').read_text())['sha']
    b=asmx(load('devsim'),slice(0,10))
    seq,start,*_=b
    depth=4
    m=split_net.frozen_table(file=anchor,precision=mx.float32)
    m.bridge_depth=depth
    teacher=mkmodel(file=anchor,precision=mx.float32)
    base=TrainingBundle(m,'ema_nce')
    assert not any('emb.' in k for k,x in tree_flatten(base.trainable_parameters()))
    assert n_params(m)==9999168 and n_params(base)==10369792
    gold,z=split_net._original_transfer(m,seq,start,depth,K)
    for separate in [False,True]:
        split_net.configure(separate)
        value,state=bridge.transfer(m,seq,start,depth,K)
        assert mx.max(mx.abs(value-gold)).item()<1e-5 and mx.max(mx.abs(state-z)).item()<1e-5
        prefix=mx.arange(seq.shape[1])[None,:]<=start[:,None]
        # With communication fixed, changing the original conversation must have no effect.
        revised=mx.where(prefix,54,seq)
        value2,_=bridge.transfer(m,revised,start,depth,K,z)
        assert mx.max(mx.abs(value2-gold)).item()<1e-6
        # Editing the future reply must leave the conversation representation unchanged.
        _,z2=bridge.transfer(m,mx.where(prefix,seq,54),start,depth,K)
        assert mx.max(mx.abs(z2-z)).item()<1e-6
        norms=[]
        for which in range(2):
            def loss(bundle,*args):
                return extended_objective(bundle,*args,mode='ema_nce',teacher=teacher,
                                          depth=depth,scale=.17)[1][which]
            val,g=nn.value_and_grad(base,loss)(base,*b)
            assert np.isfinite(val.item())
            v=np.array([energy(g,'net.blocks.'+str(i)+'.') for i in range(6)])
            assert np.isfinite(v).all() and energy(g,'net.emb.')==0
            assert np.all((v[:depth]>0)==(which==1 or not separate))
            assert np.all((v[depth:]>0)==(which==0))
            assert (energy(g,'predictor.')>0)==(which==1)
            norms.append(v.round(5).tolist())
        print('PASS common checkpoint, four-block reader, separated',separate,'gradient norms',norms)
if __name__=='__main__':check_warm()
