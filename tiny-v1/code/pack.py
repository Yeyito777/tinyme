from pathlib import Path
import numpy as np
def read(name):
    a=np.memmap('data/'+name+'.bin',dtype='<u2',mode='r')
    print(name,len(a))
    return a
def split(a,budget):
    i=budget+int(np.nonzero((a[budget:budget+20000]&8191)==8191)[0][0])
    return a[:budget],a[i:]
def windows(a):
    return np.lib.stride_tricks.sliding_window_view(a,257)[::256]
def write(name,streams,n):
    # Split streams on document boundaries, then pack each source and shuffle windows.
    w=np.concatenate([windows(s) for s in streams])
    if name.startswith('english'): w &= 8191
    else: w=w[((w[:,1:]&32768)==0).any(1)]
    np.random.default_rng(42).shuffle(w)
    w=w[:n]
    print(name,w.shape,len(w)*256,'scored',np.count_nonzero(w[:,1:]<32768))
    w.tofile('data/'+name+'.u16')
soda=read('soda')
stories=read('stories')
web=read('web')
vS,s=split(soda,256*1024+1)
vT,t=split(stories,256*1024+1)
vW,w=split(web,256*1024+1)
engS,chat=split(s,50000001)
write('english',[engS,t[:90000001],w[:60000001]],12207*64)
write('english-val',[vS,vT,vW],3072)
write('chat-val',[vS],1024)
write('chat',[chat],6103*64)
