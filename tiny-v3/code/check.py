"""Integrity checks for training and the latent intervention. Run in the lab on MLX."""
from learn import *
def check():
    mx.random.seed(17)
    m=mkmodel(precision=mx.float32)
    d=alloc(12)
    for i in range(12):
        c=ids(['say '+('well '*i)+'apple or steam','sure','the first one'])
        put(d,i,c,tok.encode((' apple' if i%2 else ' steam sounds good')+'\n'),['recall' if i%2 else 'repeat','apple' if i%2 else 'steam',i%2,i%2])
    seq,s,l,t,p,labels=asmx({k:v.astype(np.int32) for k,v in d.items()})
    f=m(seq[:,:-1])
    ce=nn.losses.cross_entropy(f,seq[:,1:])
    mask=(mx.arange(96)[None,:]>=s[:,None])&(mx.arange(96)[None,:]<(s+l)[:,None])
    sums,length,z=reply_loss(m,seq,s,l)
    assert mx.max(mx.abs((ce*mask).sum(-1)-sums)).item()<1e-4
    swapped=mx.where(mx.arange(97)[None,:]<=s[:,None],seq,mx.array(999))
    alt=reply_loss(m,swapped,s,l)[2]
    assert mx.max(mx.abs(z-alt)).item()<1e-6
    nochange=reply_loss(m,seq,s,l,perturb=z)[0]
    assert mx.max(mx.abs(nochange-sums)).item()<1e-4
    shifted=reply_loss(m,seq,s,l,perturb=mx.roll(z,1,axis=0))[0]
    assert mx.max(mx.abs(shifted-sums)).item()>.001
    def norm(gr):
        return mx.sqrt(sum(mx.sum(x*x) for k,x in tree_flatten(gr))).item()
    g=nn.value_and_grad(m,lambda m:clean_target(m,t,p).sum())(m)[1]
    assert norm(g)==0,norm(g)
    bank=[mx.random.normal((2,320))/18 for i in range(2)]
    base=nn.value_and_grad(m,lambda m:objective(m,seq,s,l,t,p,labels,mode='ntp',depth=4,bank=bank,scale=0)[0])(m)[1]
    for mode in ['labels','state','reply','contrast','raw','shuffle']:
        fn=functools.partial(objective,mode=mode,bank=bank,depth=4,scale=.5)
        (loss,(ce,aux)),g=nn.value_and_grad(m,fn)(m,seq,s,l,t,p,labels)
        diff=mx.sqrt(sum(mx.sum((x-y)**2) for (_,x),(_,y) in zip(tree_flatten(g),tree_flatten(base)))).item()
        print(mode,'loss/ce/aux/change',*[round(x.item(),5) for x in [loss,ce,aux]],round(diff,6))
        assert np.isfinite(diff) and diff>0
    from model import KVCache
    c=[KVCache() for _ in m.blocks]
    pre=m(seq[:,:22],c);last=m(seq[:,22:23],c)
    assert mx.max(mx.abs(f[:,22]-last[:,0])).item()<.0005
    print('PASS',n_params(m),'masked loss, causality, identity and intervention, stop gradient, auxiliary gradients, KV cache')
if __name__=='__main__':check()
