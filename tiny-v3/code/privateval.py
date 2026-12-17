"""Aggregate local validation on the exact v2 prompt-swap test. No DM text is saved."""
from respond import *
from prefs import query_losses
def examples():
    raw=np.fromfile(BASE/'v1/me-val.u16',dtype='<u2').reshape(-1,257)
    rows=[]
    for row in raw:
        x=(row&8191).tolist()
        for start in np.where((row[1:]<32768)&(row[:-1]>=32768))[0]+1:
            end=start
            while end<257 and row[end]<32768:end+=1
            if x[end-1]!=10 or x[start-2:start]!=tok.encode('B:'):continue
            ans=x[start:end]
            frame=tok.decode(x[:start]).split('<|endoftext|>')[-1]
            if '\nA: ' in frame:
                hist,ask=frame.rsplit('\nA: ',1);hist+='\n';ask='A: '+ask
            elif frame.startswith('A: '):hist='';ask=frame
            else:continue
            if ask.endswith('\nB:'):rows.append((hist,ask,ans))
    return rows
def trialset(rows):
    rng=random.Random(712)
    data=[(h,a,b) for h,a,b in rows if 3<=len(b)<=64 and len(tok.encode(a))<=90]
    rng.shuffle(data);data=data[:500]
    other=sorted(range(len(data)),key=lambda i:len(tok.encode(data[i][1])))
    neg={j:other[i^1] for i,j in enumerate(other[:len(data)//2*2])}
    pairs=[]
    for i,j in neg.items():
        h,p,b=data[i];q=data[j][1]
        if p==q:continue
        def seq(hist,prompt):return ([E]+tok.encode(hist+prompt)[-182:],b)
        pairs.append((seq(h,p),seq(h,q),seq('',p),seq('',q)))
    assert len(pairs)==496,len(pairs)
    return pairs
def style(arr):
    return dict(n=len(arr),multi=mean(['\n' in a for a in arr]),question=mean(['?' in a for a in arr]),
                lower=mean([a[:1].islower() for a in arr]),repeated_char=mean([bool(re.search(r'(.)\1{3}',a)) for a in arr]),
                words=mean([len(re.findall(r'\w+',a)) for a in arr]),unique=round(len(set(arr))/len(arr),6),
                blocked_or_empty=mean([not a for a in arr]))
def private_summary(m,seed=1776,nstyle=200):
    pairs=trialset(examples())
    queries=[x for row in pairs for x in row]
    n=np.array([len(a) for p,a in queries])
    nll=query_losses(m,queries)
    ce=(nll/n).reshape(-1,4)
    spot=np.arange(len(pairs));np.random.default_rng(149).shuffle(spot)
    ps=[pairs[i][0][0] for i in spot[:nstyle]]
    generated=respond(m,None,.67,seed=seed,private_prompts=ps)
    real=[messaging.tidy(tok.decode(pairs[i][0][1])) for i in spot[:nstyle]]
    return dict(n=len(ce),token_count=int(n[::4].sum()),token_nll=round(float(nll[::4].sum()/n[::4].sum()),6),
       per_reply_nll=[mean(a) for a in ce.T],preference=mean(ce[:,0]<ce[:,1]),
       preference_no_history=mean(ce[:,2]<ce[:,3]),margin=mean(ce[:,1]-ce[:,0]),
       style=style(generated),reference_style=style(real))
if __name__=='__main__':
    os.umask(0o077)
    for name in sys.argv[1:]:
        summary=private_summary(getmodel(name))
        print(name,summary,flush=True)
        update_json(P/'results'/('dm-'+name+'.json'),summary)
