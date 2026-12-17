"""Same chat and word vectors. How much does a nearby alternative matter?"""
from forecast import *
import re
def auc(scores,baseline,valid):
    success=((scores>baseline).astype(np.float64)+.5*(scores==baseline))
    count=valid.sum(1)
    ix=count>0
    return {'mean':float(((success*valid).sum(1)[ix]/count[ix]).mean()),'n':int(ix.sum()),'total':len(ix),'avg_options':float(count[ix].mean())}
def compare(rows,q,t):
    labels=[r['accept'][0] for r in rows]
    words=sorted(set(labels))
    targets=np.asarray([t[labels.index(w)] for w in words])
    logits=q.astype(np.float64)@targets.astype(np.float64).T
    wordlen=np.array([len(tok.encode(' '+w)) for w in words])
    ix=np.arange(len(rows))
    right=np.asarray([words.index(a) for a in labels]);foil=right[ix^1]
    true=logits[ix,right];other=logits[ix,foil]
    mask=[]
    for r in rows:
        seen=set(re.findall(r'\w+',' '.join(r['context']).casefold()))
        assert set(r['accept']+r['reject'])<=seen
        foreign={row['accept'][0] for row in rows if row['family']!=r['family']}
        mask.append([w in foreign and w not in seen for w in words])
    mask=np.asarray(mask,dtype=bool)
    assert mask.any(1).all() and not mask[ix,right].any() and not mask[ix,foil].any()
    out={'close':float(((true>other).astype(float)+.5*(true==other)).mean()),'unique':len(words)}
    for name,sc,column in [('correct',true,right),('rejected',other,foil)]:
        out[name]=auc(sc[:,None],logits,mask)
        out[name+'_matched']=auc(sc[:,None],logits,mask&(wordlen[None,:]==wordlen[column,None]))
    return out
def evaluate(name):
    spec=named(name);m=getmodel(name)
    assert spec['mode']=='ema_nce'
    meta=json.loads((P/'results'/(name+'.json')).read_text())
    path=P/'models'/(name+'.ema.safetensors')
    assert checksum(path)==meta['ema_sha'] and checksum(P/'models'/(name+'.safetensors'))==meta['sha']
    ema=mkmodel(file=path,precision=mx.float32)
    head=gethead(m,name,spec['mode'])
    q0,t0=train_centers(m,name,spec,head,ema)
    ref=json.loads((P/'results'/('forecast-'+name+'.json')).read_text())
    out={}
    for key in ('pending','switch'):
        rows=readrows(P/f'sealed/{key}.jsonl')
        q,t,_=predict_word(m,name,rows,spec,head,ema)
        q=u(q-q0);t=u(t-t0)
        assert match(q,t)['outcome']==ref[key]['center']['outcome']
        out[key]=compare(rows,q,t)
        assert abs(out[key]['close']-ref[key]['center']['single'])<.00001
    update_json(P/'results'/('alternatives-'+name+'.json'),out)
    print(name,'finished',flush=True)
if __name__=='__main__':
    os.umask(0o077);check_freeze()
    for n in sys.argv[1:]:evaluate(n)
