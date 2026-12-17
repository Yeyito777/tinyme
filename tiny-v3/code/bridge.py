"""Mechanistic control. The decoder reads the chat only through two 320-vectors.
No weights are added to the six existing Transformer blocks.
"""
import mlx.core as mx
from model import KVCache
def states(m,seq,start,depth):
    h=m.emb(seq).astype(m.dtype)
    for layer in m.blocks[:depth]:h=layer(h,'causal')
    idx=mx.stack([start-1,start],axis=1)
    return h[mx.arange(len(start))[:,None],idx]
def local_prefix(n):
    return mx.broadcast_to(mx.array([[8191,10,66,58]],dtype=mx.int32),(n,4))
def transfer(m,seq,start,depth,k,edit=None):
    # Same causal predictor slots as in the dense net. The second pass below
    # has no direct read of the length, position, or any other context state.
    z=states(m,seq[:,:-1],start,depth)
    idx=mx.minimum(start[:,None]+1+mx.arange(k-1),seq.shape[1]-1)
    suffix=seq[mx.arange(len(start))[:,None],idx]
    x=mx.concatenate([local_prefix(len(start)),suffix],axis=1)
    h=m.emb(x).astype(m.dtype)
    for layer in m.blocks[:depth]:h=layer(h,'causal')
    mid=z if edit is None else edit.astype(m.dtype)
    h=mx.concatenate([h[:,:2],mid,h[:,4:]],axis=1)
    for layer in m.blocks[depth:]:h=layer(h,'causal')
    return h[:,3:],z.astype(mx.float32)
def prefill(m,seq,start,depth):
    z=states(m,seq,start,depth)
    cache=[KVCache() for _ in m.blocks]
    h=m.emb(local_prefix(len(start))).astype(m.dtype)
    for layer,c in zip(m.blocks[:depth],cache[:depth]):
        h=layer(h,'causal',c)
    h=mx.concatenate([h[:,:2],z],axis=1)
    for layer,c in zip(m.blocks[depth:],cache[depth:]):
        h=layer(h,'causal',c)
    return h[:,-1,:],cache
