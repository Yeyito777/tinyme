"""Train a split-encoder cell, score using the original unmodified inference scripts."""
from study import run,P
import os,json,sys
from benchmark import check_freeze
import learn,split_net,numpy as np,mlx.core as mx
from argparse import Namespace
def main(i):
    check_freeze()
    for line in (P/'notes/split-design.sha256').read_text().splitlines():
        sha,path=line.split()
        assert learn.checksum(P/path)==sha
    training=[7547,8447,9157][i-1];sampler=[25261,28393,31481][i-1]
    conditions=[('o','ntp',0.),('j','ema_nce',.17),('e','ema_nce',.17)]
    expected=[]
    for suffix,mode,scale in conditions[i-1:]+conditions[:i-1]:
        name=f'split{i}{suffix}'
        path=P/'results'/(name+'.json')
        split_net.configure(suffix=='e')
        args=Namespace(name=name,mode=mode,scale=scale,steps=960,seed=training,depth=3,lr=.000165,save_teacher=True,
                       bridge=True,momentum=.992,smoke=False,replace=False,no_save=False,split=suffix,table_frozen=True)
        if not path.exists():learn.run(args)
        meta=json.loads(path.read_text())
        assert meta['args']==vars(args)
        assert meta['sha']==learn.checksum(P/'models'/(name+'.safetensors'))
        expected.append((meta['batch_hash'],meta['targets'],meta['initial']))
        table=mx.load(str(P/'models'/(name+'.safetensors')))['emb.weight']
        assert mx.array_equal(table,mx.load(str(learn.V2))['emb.weight']).item()
        tasks=[('respond','pilot',[]),('benchmark','test',['--seed',str(sampler),'--diag']),
               ('ladder','ladder',[]),('reading','read',[])]
        for script,flag,extra in tasks:
            if not (P/'results'/(flag+'-'+name+'.json')).exists():
                run('code/'+script+'.py',name,*extra)
        assert (P/'results'/('diag-'+name+'.json')).exists()
    assert len(set(expected))==1
    print('split complete',i,expected[0][1],flush=True)
if __name__=='__main__':os.umask(0o077);main(int(sys.argv[1]))
