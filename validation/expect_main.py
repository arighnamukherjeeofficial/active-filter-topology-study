"""Expected values for tests 1, 3, 4, 5 and 6 from independent solvers.

Keys: '<file>|<step params>|<measurement>' -> {'v': value, 'tol': abs tolerance} or {'rtol': ...} or bounds.
The circuits are the reference circuits of ref.py, which check_wiring.py proved identical to the schematics.
"""
import sys, json, math, csv, numpy as np
import os
import mna, ref
from opamp_params import OPS

Q1, Q2 = 0.5411961, 1.3065630; F0 = 10e3; R0 = 10e3
TOP = {'sk': ref.sk, 'mfb': ref.mfb, 'tt': ref.tt}
E = {}
def put(key, v, **tol): E[key] = dict(v=float(v), **tol)
g = lambda x: f'{x:g}'
db = lambda x: 20 * np.log10(abs(x))
K4T = 4 * 1.380649e-23 * 300.15


def grid(f1, f2, per_dec):
    n = int(round(math.log10(f2 / f1) * per_dec)); return f1 * 10 ** (np.arange(n + 1) / per_dec)


def when(f, y, level, fall=True):
    for i in range(1, len(y)):
        if (y[i - 1] - level) * (y[i] - level) <= 0 and y[i] != y[i - 1]:
            return f[i - 1] + (level - y[i - 1]) * (f[i] - f[i - 1]) / (y[i] - y[i - 1])
    return float('nan')


def lin_op(GB, AV, RO): return lambda p, i, n, o: ref.op_lin(p, i, n, o, GB, AV, RO)


# ================================================================ Test 1: AC vs GBW
f = grid(10, 10e6, 200)
for GBW in (100e3, 300e3, 1e6, 3e6, 10e6, 100e6):
    for t in TOP:
        e = TOP[t]([Q1, Q2], R0, F0, lin_op(GBW, 1e6, 50), t) + [('V', 'in', '0', 1.0)]
        h = mna.solve(e, f, 'out_' + t); m = abs(h); k = f'T1_AC_GBW|gbw={g(GBW)}|'
        put(k + f'fc_{t}', when(f, m, 0.70711), rtol=0.001)
        put(k + f'peak_{t}_db', db(m.max()), tol=0.05)
        for nm, fr in (('g100k', 1e5), ('g1m', 1e6), ('g10m', 1e7)):
            put(k + f'{nm}_{t}_db', db(np.interp(np.log10(fr), np.log10(f), m)), tol=0.1)
        put(k + f'sbmin_{t}_db', db(m[(f >= 20e3) & (f <= 10e6)].min()), tol=0.2)
print('T1 done', flush=True)


# ================================================================ noise solver (generic output node)
def noise(elems, f, out):
    lin = [e for e in elems if e[0] not in ('NV', 'NI')]
    nodes = sorted({x for e in lin for x in e[1:] if isinstance(x, str)} - {'0'})
    idx = {n: i for i, n in enumerate(nodes)}; nv = [e for e in lin if e[0] in 'VE']
    N = len(nodes) + len(nv)
    srcs = [(e[1], e[2], (lambda r: (lambda fr: K4T / r))(e[3])) for e in lin if e[0] == 'R']
    srcs += [(e[1], e[2], e[3]) for e in elems if e[0] in ('NV', 'NI')]
    psd = np.zeros(len(f))
    for fi, fr in enumerate(f):
        s = 2j * np.pi * fr; A = np.zeros((N, N), complex); b = np.zeros((N, len(srcs)), complex)
        def st(a, c, y):
            if a != '0': A[idx[a], idx[a]] += y
            if c != '0': A[idx[c], idx[c]] += y
            if a != '0' and c != '0': A[idx[a], idx[c]] -= y; A[idx[c], idx[a]] -= y
        k = len(nodes)
        for e in lin:
            t = e[0]
            if t in ('R', 'RD'): st(e[1], e[2], 1 / e[3])
            elif t == 'C': st(e[1], e[2], s * e[3])
            elif t == 'G':
                _, p, n, cp, cn, gm = e
                for node, sg in ((p, 1), (n, -1)):
                    if node == '0': continue
                    if cp != '0': A[idx[node], idx[cp]] += sg * gm
                    if cn != '0': A[idx[node], idx[cn]] -= sg * gm
            else:
                p, n = e[1], e[2]
                if p != '0': A[idx[p], k] += 1; A[k, idx[p]] += 1
                if n != '0': A[idx[n], k] -= 1; A[k, idx[n]] -= 1
                if t == 'E':
                    if e[3] != '0': A[k, idx[e[3]]] -= e[5]
                    if e[4] != '0': A[k, idx[e[4]]] += e[5]
                k += 1
        for j, (a, c, _) in enumerate(srcs):
            if a != '0': b[idx[a], j] += 1
            if c != '0': b[idx[c], j] -= 1
        z = np.linalg.solve(A, b)[idx[out]]
        psd[fi] = sum(abs(z[j]) ** 2 * srcs[j][2](fr) for j in range(len(srcs)))
    return np.sqrt(psd)


def op_noise_ideal(GB, AV, RO, EN):
    def f(p, inp, inn, out):
        x, ip, n1, n2 = p + 'x', p + 'ip', p + 'n1', p + 'n2'
        e = [('E', ip, inp, x, '0', 1.0), ('RD', x, '0', 1.0), ('G', '0', n1, ip, inn, 1.0), ('R', n1, '0', AV),
             ('C', n1, '0', 1 / (2 * np.pi * GB)), ('E', n2, '0', n1, '0', 1.0), ('R', n2, out, RO)]
        if EN: e.append(('NV', x, '0', lambda fr: EN ** 2))
        return e
    return f


fn = grid(1, 10e6, 100)
def integ(d, lo, hi):
    m = (fn >= lo) & (fn <= hi); return np.sqrt(np.trapezoid(d[m] ** 2, fn[m]))
def noise_entries(file, key, d, vfs):
    put(file + key + 'en_1k', d[np.argmin(abs(fn - 1e3))], rtol=0.01 if vfs == 4.5 else 0.2)
    put(file + key + 'vn_audio', integ(d, 20, 20e3), rtol=0.01 if vfs == 4.5 else 0.2)
    tot = integ(d, 1, 10e6); put(file + key + 'vn_total', tot, rtol=0.01 if vfs == 4.5 else 0.2)
    if vfs: put(file + key + 'dr_db', 20 * np.log10(vfs / np.sqrt(2) / tot), tol=0.1 if vfs == 4.5 else 2)


# ================================================================ Test 3: noise
RL = [1e3, 2.2e3, 4.7e3, 10e3, 22e3, 47e3, 100e3]
for sel, t in enumerate(TOP, 1):
    for R in RL:
        for EN in (0, 10e-9):
            e = TOP[t]([Q1, Q2], R, F0, op_noise_ideal(1e6, 1e5, 50, EN), t) + [('V', 'in', '0', 0.0)]
            noise_entries('T3_Noise', f'|sel={sel}|r={g(R)}|enoise={g(EN)}|', noise(e, fn, 'out_' + t), 4.5)
print('T3 done', flush=True)


# ================================================================ Test 5c: real op-amp noise (datasheet estimates)
def op_real_noise(oa):
    p_ = OPS[oa]
    def f(p, inp, inn, out):
        x, ip, n1, n2 = p + 'x', p + 'ip', p + 'n1', p + 'n2'
        return [('E', ip, inp, x, '0', 1.0), ('RD', x, '0', 1.0), ('G', '0', n1, ip, inn, 1.0), ('R', n1, '0', p_['AV']),
                ('C', n1, '0', 1 / (2 * np.pi * p_['GB'])), ('E', n2, '0', n1, '0', 1.0), ('R', n2, out, p_['RO']),
                ('NV', x, '0', lambda fr: p_['en'] ** 2 * (1 + p_['fce'] / fr)),
                ('NI', inp, '0', lambda fr: p_['inn'] ** 2 * (1 + p_['fci'] / fr)),
                ('NI', inn, '0', lambda fr: p_['inn'] ** 2 * (1 + p_['fci'] / fr))]
    return f
sel = 0
for oa in ('LT1128', 'LT1792'):
    for t in TOP:
        sel += 1; tag = f'{t}_{oa.lower()}'
        for R in RL:
            e = (ref.tt([Q1, Q2], R, F0, op_real_noise(oa), tag, cf=22e-12 * 10e3 / R) if t == 'tt' else
                 TOP[t]([Q1, Q2], R, F0, op_real_noise(oa), tag)) + [('V', 'in', '0', 0.0)]
            d = noise(e, fn, 'out_' + tag)
            noise_entries('T5_Real_Noise', f'|sel={sel}|r={g(R)}|', d, 10)
print('T5c done', flush=True)


# ================================================================ Test 5a: real op-amp AC (single-pole stand-ins: fc and peak only)
for oa in ('LT1128', 'LT1792'):
    p_ = OPS[oa]
    for t in TOP:
        tag = f'{t}_{oa.lower()}'
        op = lin_op(p_['GB'], p_['AV'], p_['RO'])
        e = (ref.tt([Q1, Q2], R0, F0, op, tag, cf=22e-12) if t == 'tt' else TOP[t]([Q1, Q2], R0, F0, op, tag)) + [('V', 'in', '0', 1.0)]
        m = abs(mna.solve(e, f, 'out_' + tag))
        put(f'T5_Real_AC||fc_{tag}', when(f, m, 0.70711), rtol=0.005)
        put(f'T5_Real_AC||peak_{tag}_db', db(m.max()), tol=0.2)
print('T5a done', flush=True)


# ================================================================ Test 5d: loop gain (previous LTspice runs of the same circuit, CF <= 22p)
OLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prior_runs') + os.sep
for oa in ('LT1128', 'LT1792'):
    for r in csv.DictReader(open(OLD + f'Step5_TowThomas_{oa}_LoopGain_results.csv')):
        k = f'T5_TT_LoopGain|cf={g(float(r["cf"]))}|'
        put(k + f'pm_deg_tt_{oa.lower()}_deg', float(r['phase_margin_deg']), tol=1.0)
        put(k + f'f_cross_tt_{oa.lower()}', float(r['f_cross_Hz']), rtol=0.01)

# ================================================================ Test 5e: step check (bounds)
E['T5_TT_StepCheck|cf=1e-15|osc_pp_tt_lt1128'] = dict(min=0.1, note='LT1128 without capacitor oscillates (old run: 1.05 V pp)')
for cf in ('1e-11', '2.2e-11'):
    E[f'T5_TT_StepCheck|cf={cf}|osc_pp_tt_lt1128'] = dict(max=1e-3, note='must have settled')
for cf in ('1e-15', '1e-11', '2.2e-11'):
    E[f'T5_TT_StepCheck|cf={cf}|osc_pp_tt_lt1792'] = dict(max=1e-3, note='must have settled')


# ================================================================ Test 6a: high-Q AC
fq = grid(10, 1e6, 400)
for QH in (1, 2, 5, 10):
    for GBW in (1e6, 3e6, 10e6, 100e6):
        for t in TOP:
            e = TOP[t]([QH], R0, F0, lin_op(GBW, 1e6, 50), t) + [('V', 'in', '0', 1.0)]
            h = mna.solve(e, fq, 'out_' + t); m = abs(h); k = f'T6_HighQ_AC|qh={g(QH)}|gbw={g(GBW)}|'
            f0 = when(fq, h.real, 0.0)
            put(k + f'gdc_{t}_db', db(m[0]), tol=0.02)
            put(k + f'f0_{t}', f0, rtol=0.002)
            put(k + f'gf0_{t}_db', db(np.interp(f0, fq, m)), tol=0.1)
            put(k + f'peak_{t}_db', db(m.max()), tol=0.1)
print('T6a done', flush=True)

# ================================================================ Test 6c: high-Q noise
for sel, t in enumerate(TOP, 1):
    for QH in (1, 2, 5, 10):
        e = TOP[t]([QH], R0, F0, op_noise_ideal(10e6, 1e6, 50, 10e-9), t) + [('V', 'in', '0', 0.0)]
        noise_entries('T6_HighQ_Noise', f'|sel={sel}|qh={g(QH)}|', noise(e, fn, 'out_' + t), None)
print('T6c done', flush=True)

json.dump(E, open('expected_main.json', 'w'), indent=0)
print(len(E), 'expected values')
