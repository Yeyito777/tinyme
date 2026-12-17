"""Run an exploratory paired training and test on ordinary dialogue instead of the task mixture."""
from data import *
import learn
from study import run
from benchmark import check_freeze
from argparse import Namespace
def stream(seed,steps):
    sources=np.random.SeedSequence(seed).spawn(3)
    chat=load('dialogue');repl=load('replay')
    def seq(n,c,source):
        rng=np.random.default_rng(source)
        return np.concatenate([rng.permutation(n) for _ in range(math.ceil(steps*c/n))])[:steps*c].reshape(steps,c)
    n=len(chat['start']);a=seq(n,40,sources[0])
    b=seq(len(repl['start']),12,sources[2])+n
    return join(chat,repl),np.hstack([a,b])
def main(i):
    check_freeze()
    seed=[1741,2797,3931][i-1]
    sampling=[5821,11353,5573][i-1]
    cfg=[('j','ema_nce',.17),('o','ntp',0.)]
    if i==2:cfg.reverse()
    d1,ix1=learn.batch_ids(seed,960)
    d2,ix2=stream(seed,960)
    assert np.array_equal(d1['seq'][ix1[:,40:]],d2['seq'][ix2[:,40:]])
    del d1,d2,ix1,ix2
    learn.batch_ids=stream
    previous=[]
    for tag,mode,scale in cfg:
        name=f'talk{i}{tag}'
        path=P/'results'/(name+'.json')
        args=Namespace(name=name,mode=mode,scale=scale,steps=960,seed=seed,depth=4,lr=.000165,
                       save_teacher=False,bridge=False,momentum=.992,smoke=False,replace=False,no_save=False,
                       corpus='dialogue')
        if not path.exists():learn.run(args)
        meta=json.loads(path.read_text())
        assert meta['args']['mode']==mode and meta['args']['seed']==seed and meta['args']['corpus']=='dialogue'
        previous.append((meta['batch_hash'],meta['targets'],meta['initial']))
        if not (P/'results'/('test-'+name+'.json')).exists():
            run('code/benchmark.py',name,'--seed',str(sampling))
    assert previous[0]==previous[1]
    print('dialogue check complete',i,previous[0][1],flush=True)
if __name__=='__main__':
    os.umask(0o077)
    main(int(sys.argv[1]))
