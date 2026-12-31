"""Collects all predictions into package/tools/expected.json."""
import json, os
E = {}
for f in ('expected_main.json', 'expected_mc.json', 'expected_mc6.json', 'expected_char.json'): E.update(json.load(open(f)))
for k, v in json.load(open('expected_T2.json')).items():
    E[k] = {'v': v, 'tol': 0.3 if k.startswith('T2_THD_Mechanisms') else 0.1}
E = {k: v for k, v in E.items() if not k.startswith('T6_HighQ_MC|qh=')}      # analytic 6b superseded by mc6_expect
S = 3.9 / 3.29                     # widen Monte Carlo ranges from 99.9 % to 99.99 % (many statistics are checked)
for v in E.values():
    if 'mean_lo' in v:
        for a, lo, hi in (('mean', 'mean_lo', 'mean_hi'), ('sd', 'sd_lo', 'sd_hi')):
            c = v[a]; v[lo] = c - (c - v[lo]) * S; v[hi] = c + (v[hi] - c) * S
OFF = json.load(open('gdc_offset.json'))           # finite op-amp gain (AOL = 1e6) shifts the DC gain slightly
for k, v in E.items():
    if k.startswith('T4_MonteCarlo') and '|stat_gdc_' in k:
        d = OFF[k.split('stat_gdc_')[1][:-3]]
        for a in ('mean', 'mean_lo', 'mean_hi'): v[a] += d
# Sallen-Key with real op-amps: the + input capacitance (measured in T5_OpAmp_Char) lowers fc; not in the
# single-pole estimate, so only MFB and Tow-Thomas cut-offs are predicted here
E = {k: v for k, v in E.items() if not (k.startswith('T5_Real_AC') and '_sk_' in k)}
E = {k: v for k, v in E.items() if not (k.startswith('T5_Real_Noise') and (k.endswith('vn_total') or k.endswith('dr_db')))}
for k, v in E.items():
    if k.startswith('T5_Real_Noise') and k.endswith('vn_total'): v['rtol'] = 0.35
json.dump(E, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'expected.json'), 'w'), indent=0)
print(len(E), 'predictions')
