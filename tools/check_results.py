"""Verify the public word outcomes, recompute the paired interval and check the HTML."""
from pathlib import Path
import json
import re
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'tiny-v3'
sys.path.insert(0, str(ROOT / 'code'))
from intervals import families, paired_interval


def read(name):
    return json.loads((ROOT / name).read_text())


def main():
    plan = read('notes/plan.json')
    flags = read('results/word-flags.json')
    runs = read('results/runs.json')
    summary = read('results/summary.json')
    assert len(runs) == 91 and len(flags) == 68
    assert all(r['param_count'] == 9_999_168 for r in runs.values())
    assert sum(r['steps'] for r in runs.values()) == 85160
    html = (ROOT / 'report/public.html').read_text()
    data = json.loads(re.search(r'<script type="application/json" id="labdata">(.*?)</script>', html, re.S)[1])
    assert set(data['examples']) == {'pending', 'switch'}
    deltas, clusters = [], []
    cells = 0
    for key, n in [('pending', 216), ('switch', 160)]:
        rows = [json.loads(x) for x in (ROOT / f'sealed/{key}.jsonl').read_text().splitlines()]
        assert len(rows) == 2*n
        clusters.append(families(rows))
        for model in flags.values():
            for mode in ['greedy', 'sample']:
                assert re.fullmatch('[0-3]{'+str(2*n)+'}', model[key][mode])
        for mode in ['greedy', 'sample']:
            scores = {}
            for arm, names in plan['names'].items():
                scores[arm] = np.array([[s == '1' for s in flags[m][key][mode]] for m in names]).reshape(5,n,2).all(axis=-1).astype(float)
                expected = summary['scores'][arm][mode][key]['mean']
                np.testing.assert_allclose(scores[arm].mean(), expected, atol=1e-9)
            if mode == 'greedy':
                deltas.append(scores['primary'] - scores['ordinary'])
        views = [v for pair in data['examples'][key] for v in pair['views']]
        for i, (view, q) in enumerate(zip(views, rows, strict=True)):
            assert q['context'] == view['context']
            choices = ['Neither word', q['accept'][0], q['reject'][0], 'Both words']
            for k, arm in enumerate(('v2', 'ordinary', 'primary', 'labels')):
                for j, model in enumerate(plan['names'][arm]):
                    for step, mode in enumerate(('greedy','sample')):
                        display = view['additional'][j-1][step] if j else view[mode]
                        assert display[k] == choices[int(flags[model][key][mode][i])]
                        cells += 1
    assert cells == 30080
    measured = paired_interval(deltas, clusters)
    for k in ('delta', 'lo', 'hi', 'each'):
        np.testing.assert_allclose(measured[k], summary['comparisons']['primary-ordinary']['greedy'][k], atol=1e-9)
    print(f"Verified {cells:,} displayed outcomes, 376 pairs, 5 matched runs, 20,000 bootstrap draws.")
    print("JEPA gain %+.2f pp (95%% interval %+.2f to %+.2f)" % tuple(measured[k]*100 for k in ('delta','lo','hi')))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled')
    main()
