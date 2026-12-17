"""Start the word and embedding-only readers from a common working two-vector bridge."""
from study import P,run
from benchmark import check_freeze
from argparse import Namespace
import os,sys,json,functools
import learn,split_net
import mlx.core as mx
def main(i):
    check_freeze()
    for row in (P/'notes/warm.sha256').read_text().splitlines():
        h,file=row.split()
        assert learn.checksum(P/file)==h,file
    parent='dbridge0'
    anchor=P/'models'/f'{parent}.safetensors'
    src=json.loads((P/'results'/f'{parent}.json').read_text())
    assert src['initial']==learn.checksum(learn.V2) and src['sha']==learn.checksum(anchor)
    assert src['args']['bridge'] and src['args']['depth']==4 and src['args']['mode']=='ntp'
    train=[7547,8447,9157][i-1];stream=[25261,28393,31481][i-1]
    # Point both student and teacher at the known starting checkpoint. The
    # evaluator is run in an independent process with its original model loader.
    learn.V2=anchor
    split_net._original_model=functools.partial(split_net._original_model,file=anchor)
    if i==1 and not (P/'results'/f'test-{parent}.json').is_file():
        run('code/benchmark.py',parent,'--seed',str(stream))
    paired=[]
    for suffix in ('eo' if i==2 else 'oe'):
        separated=suffix=='e'
        split_net.configure(separated)
        name=f'warm{i}{suffix}';meta=P/'results'/(name+'.json')
        args=Namespace(name=name,mode='ema_nce' if separated else 'ntp',scale=.17 if separated else 0.,
                       steps=420,seed=train,depth=4,lr=.0000825,save_teacher=True,bridge=True,momentum=.992,
                       smoke=False,replace=False,no_save=False,split=suffix,table_frozen=True,parent=parent)
        if not meta.exists():learn.run(args)
        m=json.loads(meta.read_text())
        assert m['args']==vars(args) and m['initial']==src['sha']
        assert m['sha']==learn.checksum(P/'models'/(name+'.safetensors'))
        old=mx.load(str(anchor));new=mx.load(str(P/'models'/(name+'.safetensors')))
        assert mx.array_equal(old['emb.weight'],new['emb.weight']).item()
        assert not mx.array_equal(old['blocks.0.attn.qkv.weight'],new['blocks.0.attn.qkv.weight']).item()
        assert not mx.array_equal(old['blocks.5.attn.qkv.weight'],new['blocks.5.attn.qkv.weight']).item()
        paired.append((m['batch_hash'],m['targets'],m['initial']))
        for code,tag,options in [('respond','pilot',[]),('benchmark','test',['--seed',str(stream)]),('ladder','ladder',[])]:
            if not (P/'results'/f'{tag}-{name}.json').exists():run('code/'+code+'.py',name,*options)
    assert paired[0]==paired[1]
    print('warm reader test complete',i,paired[0][1])
if __name__=='__main__':os.umask(0o077);main(int(sys.argv[1]))
