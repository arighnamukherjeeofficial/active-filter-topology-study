"""Reads the LTspice logs of a batch run, writes one results CSV per schematic,
and compares every result that has an independent prediction (tools/expected.json).

Usage:  python tools/check_results.py            (run from the package folder; run_all.bat calls it)
Output: results/csv/<schematic>_results.csv, results/check_report.txt

Rules
  value with tol/rtol : |LTspice - expected| within the tolerance stored with the prediction
  THD/IMD below -140 dB in both : counted as a match (numerical floor of the simulator)
  Monte Carlo statistics : mean and standard deviation must fall inside the 99 % range expected
                           for that number of runs (from a 100,000-run reference)
  bounds (min / max)  : used for the oscillation checks
  no prediction       : reported in the CSV only (real-op-amp distortion, op-amp characterisation)
"""
import re, csv, glob, os, json, math, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'results')
FLOOR = -140.0


def parse_log(fn):
    txt = open(fn, encoding='utf-8', errors='replace').read()
    steps = [dict(kv.lower().split('=') for kv in l[6:].split()) for l in txt.splitlines() if l.startswith('.step ')]
    meas = {}
    for blk in re.split(r'\nMeasurement: ', txt)[1:]:
        name = blk.split('\n', 1)[0].strip().lower(); vals = []
        for line in blk.split('\n')[2:]:
            p = line.split('\t')
            if len(p) < 2 or not p[0].strip().isdigit(): break
            v = p[1].strip(); m = re.match(r'\(([-\d.e+]+)dB,([-\d.e+]+)', v)
            try: vals.append((float(m.group(1)), float(m.group(2))) if m else float(v))
            except ValueError: vals.append(float('nan'))
        if vals and isinstance(vals[0], tuple) and '_pf' in name:  # .meas AC PARAM prints a real value as (dB,0): convert back
            meas[name] = [10 ** (a / 20) for a, b in vals]
        elif vals and isinstance(vals[0], tuple):
            meas[name + '_db'] = [a for a, b in vals]
            if any(abs(b) > 1e-9 for a, b in vals): meas[name + '_deg'] = [b for a, b in vals]
        else:
            meas[name] = vals
    if not meas:                                   # single run: "name: expr=value ..."
        for line in txt.splitlines():
            m = re.match(r'^(\w+): (.*)$', line)
            if not m or '=' not in m.group(2) or m.group(1).lower() in ('warning', 'error', 'circuit', 'options'): continue
            n, rest = m.group(1).lower(), m.group(2)
            w = re.search(r'=\s*[-\d.e+]+\s+AT\s+([-\d.e+]+)', rest)          # WHEN: value is the x position
            c = re.search(r'=\(([-\d.e+]+)dB,([-\d.e+]+)', rest)                 # complex result
            r = re.search(r'=\s*([-\d.e+]+)', rest)
            if w: meas[n] = [float(w.group(1))]
            elif c and '_pf' in n: meas[n] = [10 ** (float(c.group(1)) / 20)]   # .meas AC PARAM: real value printed as (dB,0)
            elif c: meas[n + '_db'] = [float(c.group(1))]; meas[n + '_deg'] = [float(c.group(2))]
            elif r: meas[n] = [float(r.group(1))]
        steps = [{}]
    if not meas: return []
    n = max(len(v) for v in meas.values()); rows = []
    for i in range(n):
        r = dict(steps[i]) if i < len(steps) else {}
        for k, v in meas.items(): r[k] = v[i] if i < len(v) else None
        rows.append(r)
    return rows


def key_params(r, skip=('run',)):
    ps = [k for k in r if isinstance(r[k], str) and k not in skip]          # .step parameters are kept as text
    return '|'.join(f'{k}={float(r[k]):g}' for k in ps)


def main():
    E = json.load(open(os.path.join(ROOT, 'tools', 'expected.json')))
    os.makedirs(os.path.join(RES, 'csv'), exist_ok=True)
    report, tot = [], {'PASS': 0, 'FAIL': 0}
    for asc in sorted(glob.glob(os.path.join(ROOT, 'ltspice', '*.asc'))):
        name = os.path.basename(asc)[:-4]
        log = os.path.join(RES, 'logs', name + '.log')
        if not os.path.exists(log):
            report.append(f'NOT RUN  {name}'); continue
        rows = parse_log(log)
        if not rows:
            report.append(f'FAIL     {name}: no measurements in the log (open it to see the error)'); tot['FAIL'] += 1; continue
        with open(os.path.join(RES, 'csv', name + '_results.csv'), 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        exp = {k[len(name) + 1:]: v for k, v in E.items() if k.split('|')[0] == name}
        ok = bad = 0; worst = []; fails = []
        # --- single values and bounds
        for r in rows:
            kp = key_params(r)
            for m, val in r.items():
                if isinstance(val, str) or val is None: continue
                e = exp.get(f'{kp}|{m}')
                if e is None: continue
                good, txt = judge(m, val, e)
                ok += good; bad += not good
                if not good: fails.append(f'{kp} {m}: LTspice {val:.6g}, expected {txt}')
        # --- Monte Carlo statistics
        groups = {}
        for r in rows: groups.setdefault(key_params(r), []).append(r)
        for kp, rs in groups.items():
            for m in rs[0]:
                if isinstance(rs[0][m], str) or rs[0][m] is None: continue
                if m.startswith('gf0_'):            # Q = gain at f0 / DC gain
                    t = m[4:-3]
                    if f'gdc_{t}_db' not in rs[0]: continue
                    data = [10 ** ((x[m] - x[f'gdc_{t}_db']) / 20) for x in rs if x[m] is not None]; sm = f'stat_q_{t}'
                else:
                    data = [x[m] for x in rs if x[m] is not None and not math.isnan(x[m])]; sm = f'stat_{m}'
                e = exp.get(f'{kp}|{sm}')
                if e is None or len(data) < 10: continue
                mu, sd = st.mean(data), st.stdev(data)
                good = e['mean_lo'] <= mu <= e['mean_hi'] and e['sd_lo'] <= sd <= e['sd_hi']
                ok += good; bad += not good
                if not good: fails.append(f'{kp} {sm}: mean {mu:.6g} sd {sd:.4g}; expected mean {e["mean_lo"]:.6g}..{e["mean_hi"]:.6g}, sd {e["sd_lo"]:.4g}..{e["sd_hi"]:.4g}')
        status = 'PASS' if bad == 0 and ok > 0 else ('FAIL' if bad else 'INFO')
        if status in tot: tot[status] += 1
        report.append(f'{status:8} {name}: {ok} checks passed, {bad} failed' + ('' if ok + bad else ' (no prediction: results in CSV only)'))
        report += ['           ' + x for x in fails[:15]]
        if len(fails) > 15: report.append(f'           ... {len(fails) - 15} more')
    text = '\n'.join(report) + f"\n\n{tot['PASS']} files PASS, {tot['FAIL']} FAIL\n"
    print(text); open(os.path.join(RES, 'check_report.txt'), 'w').write(text)


def judge(m, val, e):
    if 'min' in e or 'max' in e:
        good = (val >= e.get('min', -1e300)) and (val <= e.get('max', 1e300))
        return good, f"{'>= ' + str(e['min']) if 'min' in e else ''}{' <= ' + str(e['max']) if 'max' in e else ''} ({e.get('note', '')})"
    v = e['v']
    if ('thd' in m or 'imd' in m or m.startswith('h2') or m.startswith('h3')) and v < FLOOR and val < FLOOR:
        return True, ''
    if 'rtol' in e:
        return abs(val - v) <= e['rtol'] * abs(v), f'{v:.6g} (+/-{e["rtol"] * 100:g} %)'
    return abs(val - v) <= e['tol'], f'{v:.6g} (+/-{e["tol"]:g})'


if __name__ == '__main__':
    main()
