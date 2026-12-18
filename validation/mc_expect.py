"""Monte Carlo reference for tests 4 and 6b: exact biquad formulas, mc()-style uniform tolerances.

A large pool (100,000 runs) gives the reference distribution; the 99 % range that a 1000-run (test 4)
or 300-run (test 6b) LTspice sample should fall in comes from repeated sub-sampling of the pool.
"""
import json, numpy as np
rng = np.random.default_rng(7)
Q1, Q2 = 0.5411961, 1.3065630; F0 = 10e3; R = 10e3; W0 = 2 * np.pi * F0
u = lambda nom, tol, n: nom * (1 + tol * rng.uniform(-1, 1, n))


def stage(topo, Q, TR, TC, n):
    """(num, a1, a0) of H = num / (s^2 + a1 s + a0)."""
    if topo == 'sk':
        R1, R2 = u(R, TR, n), u(R, TR, n); C1, C2 = u(2 * Q / (W0 * R), TC, n), u(1 / (2 * Q * W0 * R), TC, n)
        a0 = 1 / (R1 * R2 * C1 * C2); return a0, (R1 + R2) / (R1 * R2 * C1), a0
    if topo == 'mfb':
        R1, R2, R3 = u(R, TR, n), u(R, TR, n), u(R, TR, n); C1, C2 = u(3 * Q / (W0 * R), TC, n), u(1 / (3 * Q * W0 * R), TC, n)
        return 1 / (R1 * R3 * C1 * C2), (1 / C1) * (1 / R1 + 1 / R2 + 1 / R3), 1 / (R2 * R3 * C1 * C2)
    Rin, Rf, Ri, Ra, Rb = [u(R, TR, n) for _ in range(5)]; RQ = u(Q * R, TR, n)
    Cq, Ci = u(1 / (W0 * R), TC, n), u(1 / (W0 * R), TC, n)
    return 1 / (Rin * Ri * Ci * Cq), 1 / (RQ * Cq), Rb / (Ra * Rf * Ri * Ci * Cq)


def mag(stages, w):
    m = 1
    for num, a1, a0 in stages:
        m = m * np.abs(num[:, None] / (a0[:, None] - w ** 2 + 1j * a1[:, None] * w))
    return m


def ci(x, n, reps=1000):
    """Range an n-run sample's mean and SD should fall in (99.9 %), including the reference pool's own uncertainty."""
    Np = len(x); mu, sd = float(x.mean()), float(x.std(ddof=1))
    idx = rng.integers(0, Np, (reps, n)); s_sd = max(float(x[idx].std(1, ddof=1).std()), sd / np.sqrt(2 * (n - 1)))
    z = 3.29; dm = z * sd * np.sqrt(1 / n + 1 / Np); dsd = z * np.sqrt(s_sd ** 2 * (1 + n / Np))
    return dict(mean=mu, sd=sd, mean_lo=mu - dm, mean_hi=mu + dm, sd_lo=sd - dsd, sd_hi=sd + dsd, n=n)



E = {}
N = 100000
fgrid = 10 * 10 ** (np.arange(0, 301) / 100)          # LTspice grid: dec 100 from 10 Hz, up to 10 kHz*... 10 Hz..10 MHz
fgrid = fgrid[fgrid <= 40e3]
for mode, (TR, TC) in {1: (0.01, 0.05), 2: (0.01, 0.0), 3: (0.0, 0.05)}.items():
    for t in ('sk', 'mfb', 'tt'):
        st = [stage(t, Q1, TR, TC, N), stage(t, Q2, TR, TC, N)]
        gdc = mag(st, np.array([2 * np.pi * 10.0]))[:, 0]
        lo, hi = np.full(N, 2 * np.pi * 3e3), np.full(N, 2 * np.pi * 30e3)
        for _ in range(60):
            mid = (lo + hi) / 2
            m = 1
            for num, a1, a0 in st:
                m = m * np.abs(num / (a0 - mid ** 2 + 1j * a1 * mid))
            above = m / gdc > 0.70711
            lo = np.where(above, mid, lo); hi = np.where(above, hi, mid)
        fc = (lo + hi) / 2 / (2 * np.pi)
        pk = np.concatenate([mag([(a[i:i + 5000], b[i:i + 5000], c[i:i + 5000]) for a, b, c in st], 2 * np.pi * fgrid).max(1)
                             for i in range(0, N, 5000)])
        g20 = mag(st, np.array([2 * np.pi * 20e3]))[:, 0]
        k = f'T4_MonteCarlo|mcmode={mode}|'
        E[k + f'stat_fc_{t}'] = ci(fc, 1000)
        E[k + f'stat_gdc_{t}_db'] = ci(20 * np.log10(gdc), 1000)
        E[k + f'stat_peak_{t}_db'] = ci(20 * np.log10(pk), 1000)
        E[k + f'stat_g20k_{t}_db'] = ci(20 * np.log10(g20), 1000)
        print(mode, t, f'fc sd {fc.std() / fc.mean() * 100:.3f} %', flush=True)
# ---------------- test 6b: single high-Q stage, f0 and Q
for QH in (2, 5, 10):
    for t in ('sk', 'mfb', 'tt'):
        num, a1, a0 = stage(t, QH, 0.01, 0.05, N)
        w0 = np.sqrt(a0); k = f'T6_HighQ_MC|qh={QH}|'
        E[k + f'stat_f0_{t}'] = ci(w0 / (2 * np.pi), 300)
        E[k + f'stat_q_{t}'] = ci(w0 / a1, 300)
        print('6b', QH, t, f'f0 sd {np.std(w0) / np.mean(w0) * 100:.2f} %  Q sd {np.std(w0 / a1) / np.mean(w0 / a1) * 100:.2f} %', flush=True)
json.dump(E, open('expected_mc.json', 'w'), indent=0)
