"""Checks a batch run (run_all.bat) against the archived results.

For every schematic it reads batch_run/logs/<name>.log, writes
batch_run/csv/<name>_results.csv, and compares it with the archived
<name>_results.csv next to the schematic.

Tolerances
  dB / dBc values      0.1 dB   (both below -140 dB counts as a match: simulator floor)
  phase (deg)          0.5 deg
  other values         0.5 % relative (or 1 uV / 1 nHz-scale absolute for values near zero)
  Monte Carlo files    compared as statistics (mean and standard deviation of
                       fc, gdc_dB, peak_dB, g20k_dB), because mc() draws new random
                       values on every run: mean within 3 standard errors,
                       standard deviation within 25 %.
Usage: python 7_Validation_Scripts/check_batch_run.py
"""
import re, csv, glob, os, math, statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, 'batch_run')
FLOOR = -140.0


def parse_log(fn):
    """Same parser as 6_Analysis/make_results_csv.py."""
    txt = open(fn, encoding='utf-8', errors='replace').read()
    steps = [dict(kv.split('=') for kv in l[6:].split()) for l in txt.splitlines() if l.startswith('.step ')]
    meas = {}
    for blk in re.split(r'\nMeasurement: ', txt)[1:]:
        name = blk.split('\n', 1)[0].strip(); vals = []
        for line in blk.split('\n')[2:]:
            p = line.split('\t')
            if len(p) < 2 or not p[0].strip().isdigit(): break
            v = p[1].strip(); m = re.match(r'\(([-\d.e+]+)dB,([-\d.e+]+)', v)
            vals.append((float(m.group(1)), float(m.group(2))) if m else float(v))
        if vals and isinstance(vals[0], tuple):
            meas[name + '_dB'] = [a for a, b in vals]
            if any(abs(b) > 1e-9 for a, b in vals): meas[name + '_deg'] = [b for a, b in vals]
        else:
            meas[name] = vals
    if not meas:
        for m in re.finditer(r'^(\w+): .*?=([-\d.e+]+)', txt, re.M): meas[m.group(1)] = [float(m.group(2))]
        steps = [{}]
    if 'pm_deg_deg' in meas:
        meas['loop_gain_at_cross_dB'] = meas.pop('pm_deg_dB'); meas['phase_margin_deg'] = meas.pop('pm_deg_deg'); meas['f_cross_Hz'] = meas.pop('f_cross')
    if not meas: return []
    rows = []
    for i in range(len(next(iter(meas.values())))):
        r = {'step': i + 1}; r.update(steps[i] if i < len(steps) else {})
        for k, v in meas.items(): r[k] = v[i] if i < len(v) else ''
        rows.append(r)
    return rows


def norm(k):
    k = k.lower()
    for s in ('_v_per_rthz', '_vrms', '_hz'):
        if k.endswith(s): k = k[:-len(s)]
    return k


def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


RAW = re.compile(r'^(ic|is|h)\d$')          # Fourier integrals: intermediate values, not compared


def compare_rows(new, ref):
    """Returns (ok, worst description)."""
    if len(new) != len(ref): return False, f'{len(new)} steps, expected {len(ref)}'
    worst, wtxt, ok = 0.0, 'exact', True
    for i, (a, b) in enumerate(zip(new, ref)):
        a = {norm(k): v for k, v in a.items()}; b = {norm(k): v for k, v in b.items()}
        for k, bv in b.items():
            if k in ('step', 'run') or RAW.match(k) or k not in a: continue
            x, y = num(a[k]), num(bv)
            if x is None or y is None: continue
            if 'db' in k:
                if x < FLOOR and y < FLOOR: continue
                d, lim, unit = abs(x - y), 0.1, ' dB'
            elif k.endswith('deg'):
                d, lim, unit = abs(x - y), 0.5, ' deg'
            elif abs(y) < 1e-6:
                d, lim, unit = abs(x - y) * 1e6, 1.0, ' (x1e-6 abs)'
            else:
                d, lim, unit = abs(x - y) / abs(y) * 100, 0.5, ' %'
            score = d / lim
            if score > worst: worst, wtxt = score, f'{k} step {i + 1}: {d:.3g}{unit}'
            if d > lim: ok = False
    return ok, wtxt


def compare_mc(new, ref):
    ok, out = True, []
    for k in ('fc', 'gdc_db', 'peak_db', 'g20k_db'):
        a = [num(r[c]) for r in new for c in r if norm(c) == k]
        b = [num(r[c]) for r in ref for c in r if norm(c) == k]
        a = [v for v in a if v is not None]; b = [v for v in b if v is not None]
        if len(a) < 10 or len(b) < 10: ok = False; out.append(f'{k}: too few runs'); continue
        ma, mb, sa, sb = st.mean(a), st.mean(b), st.stdev(a), st.stdev(b)
        se = math.sqrt(sa ** 2 / len(a) + sb ** 2 / len(b)) or 1e-30
        good = abs(ma - mb) <= 3 * se and (sb < 1e-9 and sa < 1e-6 or sb >= 1e-9 and abs(sa / sb - 1) <= 0.25)
        ok &= good
        if k == 'fc': out.append(f'fc mean {ma:.1f} vs {mb:.1f} Hz, sd {sa / ma * 100:.2f}% vs {sb / mb * 100:.2f}%')
        elif not good: out.append(f'{k} mean {ma:.3g} vs {mb:.3g}, sd {sa:.3g} vs {sb:.3g}')
    return ok, '; '.join(out)


def main():
    os.makedirs(os.path.join(RUN, 'csv'), exist_ok=True)
    ascs = sorted(f for f in glob.glob(os.path.join(ROOT, '[1-5]_*', '**', '*.asc'), recursive=True))
    counts = {'PASS': 0, 'FAIL': 0, 'NOT RUN': 0}
    lines = []
    for asc in ascs:
        name = os.path.basename(asc)[:-4]
        log = os.path.join(RUN, 'logs', name + '.log')
        ref_csv = asc[:-4] + '_results.csv'
        if not os.path.exists(log):
            status, info = 'NOT RUN', ''
        else:
            new = parse_log(log)
            if not new:
                status, info = 'FAIL', 'no measurements in log (simulation error? open the log)'
            else:
                with open(os.path.join(RUN, 'csv', name + '_results.csv'), 'w', newline='') as f:
                    w = csv.DictWriter(f, fieldnames=list(new[0])); w.writeheader(); w.writerows(new)
                ref = list(csv.DictReader(open(ref_csv))) if os.path.exists(ref_csv) else []
                if not ref:
                    status, info = 'FAIL', 'no archived results to compare'
                else:
                    ok, info = (compare_mc if 'MonteCarlo' in name else compare_rows)(new, ref)
                    status = 'PASS' if ok else 'FAIL'
        counts[status] += 1
        lines.append(f'{status:8} {os.path.relpath(asc, ROOT):70} {info}')
    report = '\n'.join(lines) + f"\n\n{counts['PASS']} PASS, {counts['FAIL']} FAIL, {counts['NOT RUN']} not run, of {len(ascs)} schematics\n"
    print(report)
    open(os.path.join(RUN, 'check_report.txt'), 'w').write(report)


if __name__ == '__main__':
    main()
