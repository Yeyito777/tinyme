"""Conditional answer preferences. No model is told the two options when it writes a response."""
from learn import *
from collections import defaultdict
def make_pairs(rows):
    groups=defaultdict(list)
    for x in rows:groups[x['pair']].append(x)
    pairs=list(groups.values())
    for pair in pairs:
        a,b=pair
        assert a['accept']==b['reject'] and a['reject']==b['accept']
        assert len(a['accept'])==len(b['accept'])==1
        assert a['family']==b['family'] and a['group']==b['group']
    return pairs
def make_batch(queries):
    w=max(len(x)+len(y) for x,y in queries)
    k=max(len(y) for x,y in queries)
    seq=np.full((len(queries),w),E,dtype=np.int32)
    ss=[];ll=[]
    for j,(p,a) in enumerate(queries):
        seq[j,:len(p)+len(a)]=p+a
        ss.append(len(p)-1);ll.append(len(a))
    return mx.array(seq),mx.array(ss),mx.array(ll),k
def sums_at(m,h,seq,start,length,k):
    pos=mx.minimum(start[:,None]+mx.arange(k),seq.shape[1]-2)
    log=logits(m,gather(h,pos))
    truth=gather(seq,pos+1)
    mask=mx.arange(k)<length[:,None]
    return (nn.losses.cross_entropy(log,truth)*mask).sum(-1)
def row_scores(m,seq,start,length,k,depth=4,edit=None):
    if getattr(m,'bridge_depth',0):
        h,z=bridge.transfer(m,seq,start,m.bridge_depth,k,edit)
        valid=mx.arange(k)<length[:,None]
        truth=gather(seq,mx.minimum(start[:,None]+1+mx.arange(k),seq.shape[1]-1))
        return (nn.losses.cross_entropy(logits(m,h),truth)*valid).sum(-1),z
    h,z=readcols(m,seq[:,:-1],start,depth,edit)
    return sums_at(m,h,seq,start,length,k),z
def query_losses(m,queries,bs=40):
    order=sorted(range(len(queries)),key=lambda i:sum(map(len,queries[i])))
    out=np.empty(len(queries))
    for k in range(0,len(order),bs):
        ids=order[k:k+bs];batch=[queries[i] for i in ids]
        seq,start,length,cap=make_batch(batch)
        out[ids]=np.asarray(row_scores(m,seq,start,length,cap)[0])
    return out
def donors(n,draws=3,seed=1839):
    # Draw independent donor pairs across the entire suite. Every receiver
    # sees distinct foreign donors and randomized orientation within each pair.
    rng=np.random.default_rng(seed)
    assert n>=2
    base=np.arange(n)
    picked=[]
    for j in range(min(draws,n-1)):
        for _ in range(5000):
            ix=rng.permutation(n)
            if np.all(ix!=base) and all(np.all(p!=ix) for p in picked):
                picked.append(ix)
                break
        else:raise RuntimeError('Donor assignment failed')
    assignments=[]
    for ix in picked:
        mask=rng.integers(0,2,size=n)
        assignments.append(np.stack((ix*2+mask,ix*2+1-mask),axis=1).ravel())
    return assignments
def forced(m,pairs,framing,depth=4,patch=True,bs=16):
    """Both candidates in both contexts. Swap or replace just the two hidden states.
    Three random unrelated donors per receiver, averaged at the margin level.
    These interventions measure causal sensitivity of scores, not proof of mediation.
    """
    allrows=[x for pair in pairs for x in pair]
    ps=framing(allrows)
    results=[]
    if patch:
        assignments=donors(len(pairs))
        buf=[]
        for i in range(0,len(ps),64):
            prompts=ps[i:i+64]
            seq,start,_,_=make_batch([(prompt,[E]) for prompt in prompts])
            buf.append(bridge.states(m,seq[:,:-1],start,depth).astype(mx.float32))
        bank=mx.concatenate(buf)
        mx.eval(bank)
    for k in range(0,len(pairs),bs):
        queries=[]
        left=k*2;right=min((k+bs)*2,len(allrows))
        for i in range(left,right):
            for key in ['accept','reject']:
                queries.append((ps[i],tok.encode(' '+allrows[i][key][0]+'\n')))
        seq,start,length,cap=make_batch(queries)
        s,z=row_scores(m,seq,start,length,cap,depth)
        assert mx.max(mx.abs(z[::2]-z[1::2])).item()<2e-5
        ix=np.arange(len(queries))
        parts=[s]
        if patch:
            opposite=z[mx.array(ix^2)]
            parts.append(row_scores(m,seq,start,length,cap,depth,opposite)[0])
            shams=[]
            for assignment in assignments:
                alt=bank[mx.array(np.repeat(assignment[left:right],2))]
                shams.append(row_scores(m,seq,start,length,cap,depth,alt)[0])
            parts.append(sum(shams)/len(shams))
        losses=np.asarray(mx.stack(parts,axis=-1)).reshape(-1,2,2,len(parts))
        margins=losses[:,:,1,:]-losses[:,:,0,:]
        for mm in margins:
            results.append({title:[round(float(x),6) for x in mm[:,j]] for j,title in enumerate(['baseline','swap','sham'][:len(parts)])})
    return results
