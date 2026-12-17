"""Long-budget sensitivity check, separate from the predeclared main results."""
from study import *
from benchmark import check_freeze
def main(i):
    check_freeze()
    trainseed=[7103,8731,9209][i-1];sampler=[23057,24953,31657][i-1]
    order=[('o','ntp',0),('j','ema_nce',.17)]
    if i==2:order.reverse()
    preceding=[]
    for tag,mode,weight in order:
        name=f'big{i}{tag}'
        p=P/'results'/(name+'.json')
        if not p.exists():
            run('code/learn.py',name,mode,'--scale',str(weight),'--seed',str(trainseed),'--steps','2880')
        meta=json.loads(p.read_text())
        assert meta['args']['mode']==mode and meta['steps']==2880 and meta['args']['seed']==trainseed
        preceding.append((meta['batch_hash'],meta['targets'],meta['initial']))
        for script,flag,extra in [('respond','pilot',[]),('benchmark','test',['--seed',str(sampler)]),('ladder','ladder',[])]:
            if not (P/'results'/(flag+'-'+name+'.json')).is_file():
                run('code/'+script+'.py',name,*extra)
    assert preceding[0]==preceding[1]
    print('sensitivity complete',i,preceding[0][1],flush=True)
if __name__=='__main__':
    os.umask(0o077)
    main(int(sys.argv[1]))
