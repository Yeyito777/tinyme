"""Greedy replies to follow-up cases. No options or labels are passed to the model."""
from fresh_tasks import check
from benchmark import *
def infer(name,rows):
    v=getmodel(name)
    if name!='v2':
        meta=json.loads((P/'results'/(name+'.json')).read_text())
        assert checksum(P/'models'/(name+'.safetensors'))==meta['sha']
    out={}
    for label,rs in rows.items():
        replies=respond(v,[dict(context=item['context']) for item in rs],0.)
        out[label]=pairsummary(make_pairs(rs),replies)
    update_json(P/'results'/('fresh-'+name+'.json'),out)
    print(name,'done',len(out),flush=True)
if __name__=='__main__':
    os.umask(0o077)
    check_freeze()
    data=check()
    for name in sys.argv[1:]:infer(name,data)
