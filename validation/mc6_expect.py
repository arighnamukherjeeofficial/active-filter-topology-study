"""Test 6b reference: Monte Carlo of a single high-Q stage with the FOPAMP model in every run
(batched MNA). Mode 1: R 1 %, C 5 % (uniform). Mode 2: each op-amp's GBW +/-30 % (uniform), 3 MHz nominal."""
import json, numpy as np, ref
rng = np.random.default_rng(11); B = 6000
def u(nom, tol): return nom * (1 + tol * rng.uniform(-1, 1, B))
def build(t, Q, TR, TC, TG):
    """Reference stage with every R, C and op-amp GB drawn independently (arrays of length B)."""
    gbs = []
    def op(p, i, n, o):
        GB = u(3e6, TG); gbs.append(GB); return ref.op_lin(p, i, n, o, 1.0, 1e6, 50)[:2] + \
            [('C', p + 'n1', '0', 1 / (2 * np.pi * GB))] + ref.op_lin(p, i, n, o, 1.0, 1e6, 50)[3:]
    e = {'sk': ref.sk, 'mfb': ref.mfb, 'tt': ref.tt}[t]([Q], 10e3, 10e3, op, t)
    out = []
    for x in e:
        internal = x[0] in 'RC' and x[1].endswith(('n1', 'n2'))                     # op-amp model elements
        if x[0] == 'R' and not internal: x = x[:3] + (u(x[3], TR),)
        if x[0] == 'C' and not internal: x = x[:3] + (u(x[3], TC),)
        out.append(x)
    return out + [('V', 'in', '0', 1.0)]
def solve(e, f, node):
    nodes = sorted(({x for el in e for x in el[1:3] if isinstance(x, str)} | {x for el in e if el[0] in 'GE' for x in el[3:5]}) - {'0'})
    idx = {n: i for i, n in enumerate(nodes)}; vs = [el for el in e if el[0] in 'VE']; N = len(nodes) + len(vs)
    s = 2j * np.pi * f; A = np.zeros((B, N, N), complex); b = np.zeros((B, N), complex)
    def st(a, c, y):
        if a != '0': A[:, idx[a], idx[a]] += y
        if c != '0': A[:, idx[c], idx[c]] += y
        if a != '0' and c != '0': A[:, idx[a], idx[c]] -= y; A[:, idx[c], idx[a]] -= y
    k = len(nodes)
    for el in e:
        t = el[0]
        if t == 'R': st(el[1], el[2], 1 / np.asarray(el[3]))
        elif t == 'C': st(el[1], el[2], s * np.asarray(el[3]))
        elif t == 'G':
            _, p, n, cp, cn, g = el
            for nd, sg in ((p, 1), (n, -1)):
                if nd == '0': continue
                if cp != '0': A[:, idx[nd], idx[cp]] += sg * g
                if cn != '0': A[:, idx[nd], idx[cn]] -= sg * g
        else:
            p, n = el[1], el[2]
            if p != '0': A[:, idx[p], k] += 1; A[:, k, idx[p]] += 1
            if n != '0': A[:, idx[n], k] -= 1; A[:, k, idx[n]] -= 1
            if t == 'V': b[:, k] = el[3]
            else:
                if el[3] != '0': A[:, k, idx[el[3]]] -= el[5]
                if el[4] != '0': A[:, k, idx[el[4]]] += el[5]
            k += 1
    return np.linalg.solve(A, b[..., None])[:, idx[node], 0]
def ci(x, n, reps=1000):
    """Range an n-run sample's mean and SD should fall in (99.9 %), including the reference pool's own uncertainty."""
    Np = len(x); mu, sd = float(x.mean()), float(x.std(ddof=1))
    idx = rng.integers(0, Np, (reps, n)); s_sd = max(float(x[idx].std(1, ddof=1).std()), sd / np.sqrt(2 * (n - 1)))
    z = 3.29; dm = z * sd * np.sqrt(1 / n + 1 / Np); dsd = z * np.sqrt(s_sd ** 2 * (1 + n / Np))
    return dict(mean=mu, sd=sd, mean_lo=mu - dm, mean_hi=mu + dm, sd_lo=sd - dsd, sd_hi=sd + dsd, n=n)

E = {}
for mode, (TR, TC, TG) in {1: (0.01, 0.05, 0), 2: (0, 0, 0.3)}.items():
    for Q in (2, 5, 10):
        for t in ('sk', 'mfb', 'tt'):
            e = build(t, Q, TR, TC, TG)
            sgn = np.sign(solve(e, 10.0, 'out_' + t).real)
            lo, hi = np.full(B, 5e3), np.full(B, 15e3)
            for _ in range(40):                      # bisection, every run at its own frequency
                mid = (lo + hi) / 2
                # per-run frequency: solve column-wise via broadcasting of s
                r = solve(e, mid, 'out_' + t).real * sgn
                lo = np.where(r > 0, mid, lo); hi = np.where(r > 0, hi, mid)
            f0 = (lo + hi) / 2
            q = abs(solve(e, f0, 'out_' + t)) / abs(solve(e, 10.0, 'out_' + t))
            E[f'T6_HighQ_MC|mcmode={mode}|qh={Q}|stat_f0_{t}'] = ci(f0, 300)
            E[f'T6_HighQ_MC|mcmode={mode}|qh={Q}|stat_q_{t}'] = ci(q, 300)
            print(mode, Q, t, f'f0 {f0.mean():8.1f} sd {f0.std()/f0.mean()*100:5.2f} %   Q {q.mean():6.3f} sd {q.std()/q.mean()*100:5.2f} %', flush=True)
json.dump(E, open('expected_mc6.json', 'w'), indent=0)
