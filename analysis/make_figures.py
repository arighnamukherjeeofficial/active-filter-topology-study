"""Draws the figures in ../figures from the LTspice results in ../results/csv.
Usage: python analysis/make_figures.py   (needs numpy, matplotlib)"""
import csv, os, math, statistics as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter, NullFormatter


def plain(ax, which='both'):
    for a in ([ax.xaxis, ax.yaxis] if which == 'both' else [getattr(ax, which + 'axis')]):
        a.set_major_formatter(ScalarFormatter()); a.set_minor_formatter(NullFormatter())

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = lambda n: list(csv.DictReader(open(os.path.join(ROOT, 'results', 'csv', n + '_results.csv'))))
OUT = os.path.join(ROOT, 'figures'); os.makedirs(OUT, exist_ok=True)
TOP = [('sk', 'Sallen-Key', '#257de0'), ('mfb', 'MFB', '#f47230'), ('tt', 'Tow-Thomas', '#00b894')]
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.8, 'lines.linewidth': 2})
f = float


def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(OUT, name), dpi=150); plt.close(fig); print(name)


# ---------------------------------------------------------------- 1: cut-off error vs GBW (test 1)
r = CSV('T1_AC_GBW'); gbw = [f(x['gbw']) for x in r]
fig, ax = plt.subplots(figsize=(6.4, 4))
for t, n, c in TOP:
    ax.semilogx(gbw, [(f(x['fc_' + t]) / 1e4 - 1) * 100 for x in r], 'o-', color=c, label=n, ms=5)
ax.axhline(0, color='#888', lw=1)
ax.set_xlabel('Op-amp gain-bandwidth (Hz)'); ax.set_ylabel('Cut-off frequency error (%)')
ax.set_title('Test 1: cut-off error vs. op-amp GBW (design fc = 10 kHz)'); ax.legend(frameon=False)
save(fig, 'fig1_fc_vs_gbw.png')

# ---------------------------------------------------------------- 2: distortion mechanisms (test 2b)
r = CSV('T2_THD_Mechanisms')
labels = ['Slew limit\nonly', '+ CM dist.\nCMK 1e-5', '+ CM dist.\nCMK 1e-4', '+ Cap VC\n1e-4 /V²', '+ Cap VC\n1e-3 /V²']
fig, axs = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
for ax, fin in zip(axs, ('1000', '5000')):
    for k, (t, n, c) in enumerate(TOP):
        vals = [f(x['thd_db_' + t]) for m in range(1, 6) for x in r if f(x['mech']) == m and f(x['amp']) == 2 and f(x['fin']) == f(fin)]
        ax.plot([i + (k - 1) * 0.18 for i in range(5)], vals, 'o', ms=8, color=c, label=n)
    ax.set_xticks(range(5)); ax.set_xticklabels(labels, fontsize=8); ax.set_xlim(-0.5, 4.5)
    ax.set_title(f'2 V peak, {int(f(fin) / 1000)} kHz')
axs[0].set_ylabel('THD (dB, higher = more distortion)'); axs[0].set_ylim(-140, -55)
axs[1].legend(frameon=False, loc='upper left')
fig.suptitle('Test 2b: which mechanism sets the distortion', fontsize=11)
save(fig, 'fig2_thd_mechanisms.png')

# ---------------------------------------------------------------- 3: real-op-amp noise vs R (test 5c)
r = CSV('T5_Real_Noise'); Rs = sorted({f(x['r']) for x in r})
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for i, (t, n, c) in enumerate(TOP):
    for j, (oa, ls) in enumerate((('LT1128', '-'), ('LT1792', '--'))):
        sel = 1 + i + 3 * j
        ax.loglog(Rs, [f(x['vn_audio']) * 1e6 for R in Rs for x in r if f(x['sel']) == sel and f(x['r']) == R],
                  ls, marker='o', ms=4, color=c, label=f'{n}, {oa}')
ax.set_xlabel('Resistor value R (ohm), capacitors scaled as 1/R'); ax.set_ylabel('Output noise 20 Hz-20 kHz (µV rms)')
plain(ax, 'y'); ax.set_yticks([2, 5, 10, 20, 50]); ax.set_title('Test 5c: bipolar (LT1128, solid) vs. JFET (LT1792, dashed)'); ax.legend(frameon=False, fontsize=8)
save(fig, 'fig3_noise_vs_R.png')

# ---------------------------------------------------------------- 4: Monte Carlo spread by source (test 4)
r = CSV('T4_MonteCarlo')
fig, ax = plt.subplots(figsize=(6.4, 4)); w = 0.26
modes = [('1', 'R 1 % and C 5 %'), ('2', 'R 1 % only'), ('3', 'C 5 % only')]
for k, (t, n, c) in enumerate(TOP):
    v = []
    for m, _ in modes:
        x = [f(y['fc_' + t]) for y in r if f(y['mcmode']) == f(m)]
        v.append(st.stdev(x) / st.mean(x) * 100)
    b = ax.bar([i + (k - 1) * w for i in range(3)], v, w - 0.03, color=c, label=n)
    ax.bar_label(b, fmt='%.2f', fontsize=7, padding=2)
ax.set_xticks(range(3)); ax.set_xticklabels([m[1] for m in modes])
ax.set_ylabel('Standard deviation of fc (%)'); ax.set_title('Test 4: cut-off spread, 1000 runs per case')
ax.legend(frameon=False)
save(fig, 'fig4_montecarlo.png')

# ---------------------------------------------------------------- 5: Tow-Thomas loop gain (test 5d)
r = CSV('T5_TT_LoopGain'); cf = [f(x['cf']) * 1e12 for x in r]
fig, ax = plt.subplots(figsize=(6.4, 4))
for oa, c in (('lt1128', '#6c5ce7'), ('lt1792', '#d63031')):
    ax.plot(cf, [f(x[f'pm_deg_tt_{oa}_deg']) for x in r], 'o-', color=c, label=oa.upper())
ax.axhline(45, color='#888', lw=1, ls=':'); ax.text(32, 41, '45° target', color='#666', fontsize=8)
ax.axvline(22, color='#bbb', lw=1); ax.text(22.8, 5, 'chosen: 22 pF', color='#666', fontsize=8)
ax.set_xlabel('Capacitor across inverter feedback resistor (pF)'); ax.set_ylabel('Phase margin (deg)')
ax.set_title('Test 5d: loop gain at the stage-1 inverter output'); ax.legend(frameon=False)
save(fig, 'fig5_loopgain.png')

# ---------------------------------------------------------------- 6: high Q - accuracy and GBW sensitivity (tests 6a, 6b)
a = CSV('T6_HighQ_AC'); b = CSV('T6_HighQ_MC'); Qs = [1, 2, 5, 10]
fig, axs = plt.subplots(1, 2, figsize=(10, 4))
for t, n, c in TOP:
    q = [10 ** ((f(x['gf0_' + t + '_db']) - f(x['gdc_' + t + '_db'])) / 20) for Q in Qs for x in a if f(x['qh']) == Q and f(x['gbw']) == 3e6]
    axs[0].plot(Qs, [(qq / Q - 1) * 100 for qq, Q in zip(q, Qs)], 'o-', color=c, label=n)
    sd = []
    for Q in (2, 5, 10):
        v = [10 ** ((f(x['gf0_' + t + '_db']) - f(x['gdc_' + t + '_db'])) / 20) for x in b if f(x['mcmode']) == 2 and f(x['qh']) == Q]
        sd.append(st.stdev(v) / st.mean(v) * 100)
    axs[1].plot((2, 5, 10), sd, 'o-', color=c, label=n)
axs[0].set_xlabel('Design Q'); axs[0].set_ylabel('Q error (%)'); axs[0].set_title('Test 6a: Q error, 3 MHz op-amp')
axs[1].set_xlabel('Design Q'); axs[1].set_ylabel('Standard deviation of Q (%)'); axs[1].set_title('Test 6b: Q spread from op-amp GBW ±30 %')
axs[0].legend(frameon=False)
save(fig, 'fig6_highq_accuracy.png')

# ---------------------------------------------------------------- 7: high-Q noise (test 6c)
r = CSV('T6_HighQ_Noise')
fig, ax = plt.subplots(figsize=(6.4, 4))
for i, (t, n, c) in enumerate(TOP):
    ax.plot(Qs, [f(x['vn_audio']) * 1e6 for Q in Qs for x in r if f(x['sel']) == i + 1 and f(x['qh']) == Q], 'o-', color=c, label=n)
ax.set_xlabel('Design Q'); ax.set_ylabel('Output noise 20 Hz-20 kHz (µV rms)'); ax.set_yscale('log'); plain(ax, 'y')
ax.set_title('Test 6c: single stage at 10 kHz, R = 10k, 10 nV/√Hz op-amp'); ax.legend(frameon=False)
save(fig, 'fig7_highq_noise.png')

# ---------------------------------------------------------------- 8: real-op-amp THD vs amplitude (test 5b)
r = CSV('T5_Real_THD'); A = [0.5, 2, 8]
fig, ax = plt.subplots(figsize=(6.4, 4.2))
ax.axhspan(-260, -140, color='#f1f1f1'); ax.text(0.52, -250, 'below about -140 dB: at the simulator\'s numerical floor,\nnot a meaningful ranking', fontsize=8, color='#666')
for t, n, c in TOP:
    for oa, ls in (('lt1128', '-'), ('lt1792', '--')):
        ax.semilogx(A, [f(x[f'thd_db_{t}_{oa}']) for a_ in A for x in r if f(x['amp']) == a_ and f(x['fin']) == 5000],
                    ls, marker='o', ms=4, color=c, label=f'{n}, {oa.upper()}')
ax.xaxis.set_minor_formatter(NullFormatter()); ax.set_xticks(A); ax.set_xticklabels(['0.5', '2', '8'])
ax.set_xlabel('Input amplitude (V peak), 5 kHz'); ax.set_ylabel('THD (dB)'); ax.set_ylim(-260, -100)
ax.set_title('Test 5b: THD with real op-amps'); ax.legend(frameon=False, fontsize=7, loc='upper left')
save(fig, 'fig8_real_thd.png')
