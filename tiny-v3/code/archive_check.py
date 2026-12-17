"""Independently collect hashes, model counts and duration for the owner's archive."""
from stats import *
from pathlib import Path
from newchat import KEYS,model_name,SEEDS
import os
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def describe(record):
    args=record['args']
    if args['name'].startswith(('p','d')):return 'pilot'
    if args['name'].startswith('m'):return 'main'
    if args['name'].startswith('warm'):return 'warm'
    return 'followup'
def verify():
    inventory=read(R/'inventory.json')
    base=read(R/'test-v2.json')['sha']
    assert base=='bf96b650b3055986c8ab94b8f1b4c6e6b8dec4439eb465f2a794a055e37bc455'
    assert all(len(v['sha'])==64 and v['size']>0 and file.endswith('.safetensors') for file,v in inventory.items())
    runs=[]
    for file,entry in inventory.items():
        if file.count('.')!=1:continue
        name=file.split('.')[0]
        meta=read(R/f'{name}.json')
        assert meta['initial']==(read(R/'dbridge0.json')['sha'] if name.startswith('warm') else base) and meta['param_count']==9999168 and meta['sha']==entry['sha']
        assert meta['args']['name']==name and meta['train_s']>0 and meta['examples']==meta['steps']*52
        if describe(meta)=='pilot':assert (R/f'pilot-{name}.json').exists()
        else:
            assert read(R/f'test-{name}.json')['sha']==entry['sha']
        assert (name+'.ema.safetensors' in inventory)==('ema_sha' in meta)
        if 'ema_sha' in meta:assert inventory[name+'.ema.safetensors']['sha']==meta['ema_sha']
        runs.append(meta)
    assert len(runs)==91 and len(set(t['sha'] for t in runs))==91
    assert set(n for n,e in inventory.items() if e['keep'])=={'m1j.safetensors','m1o.safetensors'}
    groups={k:[r for r in runs if describe(r)==k] for k in ['pilot','main','followup','warm']}
    assert list(map(len,groups.values()))==[29,35,21,6]
    timings={k:dict(runs=len(v),seconds=sum(r['train_s'] for r in v),steps=sum(r['steps'] for r in v),
                    supervised_tokens=sum(r['targets'] for r in v),examples=sum(r['examples'] for r in v)) for k,v in groups.items()}
    assert read(R/'warm.json')['outputs_checked']==14504
    assert (R/'check_warm.log').read_text().count('PASS common checkpoint, four-block reader')==2
    assert 'PASS embedding frozen' in (R/'check_split.log').read_text()
    assert read(R/'verified.json')['generated']+read(R/'verified-extra.json')['outputs']+read(R/'warm.json')['outputs_checked']==140896
    assert read(R/'verified-extra.json')['runs']==21 and read(R/'verified.json')['training_runs']==35
    assert all(x['same']==x['n']==24 for x in read(R/'discord-check.json').values())
    assert (P/'report/tinyme-v3.html').is_file()
    assert (P/'report/tinyme-v3.png').is_file()
    # The checker is offline. Grade keys only index replies to the fictional prompts.
    answers=read(R/'newchat.json')['models']
    assert len(answers)==15
    for key in KEYS:
        for i,seed in enumerate(SEEDS,1):
            ref=answers[key+str(i)]
            assert ref['seed']==seed and ref['name']==model_name(key,i)
            assert len(ref['answers'])==128
    panel=read(R/'replication.json')
    assert panel['n']==128 and panel['unique']==sum(len(set(item['answers'][i] for item in answers.values())) for i in range(128))
    assert len(list((P/'judging').glob('[RS][1-4]/grades.txt')))==8
    assert len(list((P/'judging/sensitivity').glob('[TU][1-3]/grades.txt')))==6
    assert len(list((P/'judging/replicate').glob('[CD][1-8]/grades.txt')))==16
    # All recorded model outputs in the interactive HTML are checked separately.
    summary={'by_stage':timings,'inference_parameters':9999168,'base':base,'checkpoints':len(runs),
             'files':len(inventory),'kept_bytes':sum(r['size'] for r in inventory.values() if r['keep']),
             'scratch_bytes':sum(r['size'] for r in inventory.values() if not r['keep']),
             'report':digest(P/'report/tinyme-v3.html'),'figure':digest(P/'report/tinyme-v3.png'),
             'seconds_complete_runs':sum(r['train_s'] for r in runs),
             'trained_steps':sum(x['steps'] for x in timings.values())}
    write(R/'archive.json',summary)
    print(json.dumps(summary,indent=2))
def lock():
    folders=['notes','code','tests','dev','sealed','judging','corpus','results']
    ignore=set()
    paths=[p for tag in folders for p in (P/tag).rglob('*') if p.is_file() and p.suffix not in ('.pyc','.log') and p.name not in ignore]
    paths.extend([P/'.dict/cmudict/data/cmudict.dict',R/'check_split.log',R/'check_warm.log',R/'discord-check.log'])
    paths.extend([P/f for f in ['README.md','REPRODUCE.md','PROTOCOL.md','compare.command']])
    paths.extend([P/'report'/f for f in ['build.py','poster.py','check_export.py','verify.py','styles.css','explorer.js','tinyme-v3.html','tinyme-v3.png']])
    assert len(set(paths))==len(paths)
    assert all(not p.is_symlink() and p.resolve().is_relative_to(P) for p in paths)
    data=''.join(digest(p)+'  '+str(p.relative_to(P))+'\n' for p in sorted(paths))
    (P/'evidence.sha256').write_text(data)
    print(len(paths),'files in the manifest')
if __name__=='__main__':os.umask(0o077);verify();lock()
