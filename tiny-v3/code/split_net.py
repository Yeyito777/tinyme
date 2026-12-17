"""Keep the bridge forward computation. Change only the gradients of the encoder."""
import learn,bridge
import mlx.core as mx
_original_model=learn.mkmodel
_original_transfer=bridge.transfer
def frozen_table(*args,**kw):
    m=_original_model(*args,**kw)
    m.emb.freeze()
    return m
def configure(separate):
    learn.mkmodel=frozen_table
    def limited_transfer(m,seq,start,depth,k,edit=None):
        z=bridge.states(m,seq[:,:-1],start,depth)
        idx=mx.minimum(start[:,None]+1+mx.arange(k-1),seq.shape[1]-1)
        suffix=seq[mx.arange(len(start))[:,None],idx]
        x=mx.concatenate([bridge.local_prefix(len(start)),suffix],axis=1)
        # The context encoder receives no gradient via target-side token inputs.
        h=mx.stop_gradient(learn.hidden(m,x,depth))
        mid=z if edit is None else edit.astype(m.dtype)
        if separate:mid=mx.stop_gradient(mid)
        h=mx.concatenate([h[:,:2],mid,h[:,4:]],axis=1)
        for layer in m.blocks[depth:]:h=layer(h,'causal')
        return h[:,3:],z.astype(mx.float32)
    bridge.transfer=limited_transfer
