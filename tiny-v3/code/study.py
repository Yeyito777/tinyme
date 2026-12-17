"""Run one predeclared cell or its evaluation. Private Mac lab, foreground only."""
from pathlib import Path
import sys,json,os,subprocess
P=Path(__file__).resolve().parents[1]
def run(*args):
    subprocess.run([sys.executable,'-u',*args],cwd=P,check=True)
def main():
    from benchmark import check_freeze
    check_freeze()
    action,arm,s=sys.argv[1:4]
    plan=json.loads((P/'notes/plan.json').read_text())
    i=int(s)-1
    assert i>=0 and i<len(plan['seeds'])
    name=plan['names'][arm][i]
    if action=='train':
        assert arm!='v2'
        cfg=plan['methods'][arm]
        args=['code/learn.py',name,cfg['mode'],'--depth',str(cfg['depth']),'--scale',str(cfg['weight']),
               '--seed',str(plan['seeds'][i]),'--steps',str(cfg['steps']),'--save-teacher']
        run(*args)
    elif action=='test':
        assert (P/'results'/'audit.json').is_file()
        run('code/benchmark.py',name,'--seed',str(plan['samplers'][i]))
    elif action=='probe':
        assert arm!='v2' or i==0
        run('code/diagnose.py',name)
        run('code/reading.py',name)
        run('code/lexical.py',name)
    else:raise ValueError(action)
if __name__=='__main__':
    os.umask(0o077);main()
