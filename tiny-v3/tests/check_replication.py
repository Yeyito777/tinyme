"""A synthetic fixture verifies blinding, deduplication, rankings and bootstrap wiring."""
import os,sys,tempfile,contextlib,io
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'code'))
import newchat_grade as grade
import json
def verify():
    with tempfile.TemporaryDirectory(dir=base) as scratch:
        grade.J=Path(scratch)/'panel'
        grade.R=Path(scratch)
        items=grade.records()
        ans={key+str(i):[('a' if key in ['bigo','v2'] else 'b' if key=='bigj' else 'c' if key=='talko' else '') for x in items] for key in grade.KEYS for i in range(1,4)}
        truth={'a':'11','b':'22','c':'12','':'00'}
        with contextlib.redirect_stdout(io.StringIO()):
            grade.prepare(items,ans)
            for x in grade.J.glob('*/items.jsonl'):
                rr=grade.rows(x)
                assert len(rr)==16
                with (x.parent/'grades.txt').open('w') as f:
                    for row in rr:
                        assert len(row['replies'])==4
                        f.write(row['row']+' '+' '.join(truth[v] for v in row['replies'].values())+'\n')
            grade.summary(items,ans)
        rec=grade.read(grade.R/'replication.json')
        assert rec['n']==128 and rec['unique']==512 and rec['agreement']['fit']['agreement']==1
        assert rec['decision']=={'talk':False,'big':True}
        assert rec['comparisons']['bigj-bigo']['fit']['delta']==1 and rec['comparisons']['talkj-v2']['fit']['delta']==-1
        assert rec['comparisons']['talkj-talko']['natural']['delta']==-2
        assert rec['models']['bigo']==rec['models']['v2']
        print('PASS balanced panels, duplicate replies, full agreement, fit, naturalness and fixed thresholds')
if __name__=='__main__':os.umask(0o077);verify()
