"""Feeds the checker with simulated Monte Carlo logs (normal data with the reference mean and SD)
and counts how often a correct result would be flagged as a failure."""
import json, numpy as np, os, shutil, subprocess, re, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = json.load(open(os.path.join(ROOT, 'tools', 'expected.json')))
fails = total = 0
for seed in range(8):
    rng = np.random.default_rng(100 + seed)
    T = os.path.join(tempfile.gettempdir(), 'pkgtest'); shutil.rmtree(T, ignore_errors=True); shutil.copytree(ROOT, T, ignore=shutil.ignore_patterns('.git', 'results')); os.makedirs(T + '/results/logs', exist_ok=True)
    files = {}
    for k, v in E.items():
        f, *ps, m = k.split('|')
        if m.startswith('stat_'): files.setdefault(f, {}).setdefault('|'.join(ps), {})[m] = v
    for f, groups in files.items():
        rows = []
        for ps, ms in groups.items():
            for run in range(next(iter(ms.values()))['n']):
                r = {'params': ps + '|run=%d' % (run + 1), 'm': {}}
                for m, v in ms.items():
                    name = m[5:]
                    if name.startswith('q_'):
                        t = name[2:]; r['m'][f'gdc_{t}_db'] = 0.0; r['m'][f'gf0_{t}_db'] = 20 * np.log10(rng.normal(v['mean'], v['sd']))
                    else: r['m'][name] = rng.normal(v['mean'], v['sd'])
                rows.append(r)
        names = sorted({m for r in rows for m in r['m']})
        L = ['.step ' + r['params'].replace('|', ' ') for r in rows]
        for m in names: L += ['', f'Measurement: {m}', '  step\tEXPR'] + [f'     {i}\t{r["m"][m]:.12g}' for i, r in enumerate(rows, 1)]
        open(f'{T}/results/logs/{f}.log', 'w').write('\n'.join(L) + '\n')
    out = subprocess.run(['python3', 'tools/check_results.py'], cwd=T, capture_output=True, text=True).stdout
    for m in re.finditer(r'(\d+) checks passed, (\d+) failed', out): total += int(m.group(1)) + int(m.group(2)); fails += int(m.group(2))
print(f'{fails} false failures in {total} Monte Carlo statistic checks (8 simulated runs)')
