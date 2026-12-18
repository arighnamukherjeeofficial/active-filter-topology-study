"""Builds every test schematic of the study (python tests.py <output folder>).

Each schematic holds all filters of one test (shared input 'in', outputs out_<tag>),
the design-equation parameters, the simulation commands and the measurements.
"""
import sys, os
from sch import Sch
import filters as FL

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ltspice')
BUTTER = [('1', '0.541'), ('2', '1.307')]        # (Q parameter suffix, label) of the 4th-order Butterworth stages
HIGHQ = [('H', 'QH (stepped)')]
ROW = 760                                         # vertical pitch of filter rows

# ---------------------------------------------------------------- op-amp specs
def op_ideal():   return {'val': 'FOPAMP', 'attr': ('SYMATTR SpiceLine GB={GBW} AV={AOL} RO={ROUT}',)}
def op_nl():      return {'val': 'FOPAMP_NL', 'attr': ('SYMATTR SpiceLine GB={GBW} SR={SRATE} AV={AOL}',
                                                         'SYMATTR SpiceLine2 RO={ROUT} VS={VSAT} CM2={CMK} CM3={CMK}')}
def op_noise():   return {'val': 'FOPAMP_N', 'attr': ('SYMATTR SpiceLine GB={GBW} AV={AOL} RO={ROUT} EN={ENOISE}',)}
def op_real(oa):  return {'val': f'OA_{oa}', 'attr': ()}

MODEL_TEXT = {
    'FOPAMP': [';FOPAMP: single-pole op-amp (gain AOL, unity-gain frequency GBW, output resistance ROUT)'],
    'FOPAMP_NL': [';FOPAMP_NL: single pole + slew limit (tanh input stage) + output clip at +/-VSAT',
                  ';           + common-mode distortion CMK*(Vcm^2 + Vcm^3) referred to the input'],
    'FOPAMP_N': [';FOPAMP_N: single-pole op-amp with white input voltage noise ENOISE (V/rtHz)'],
    'REAL': [';OA_LT1128 / OA_LT1792: LTspice library models (LTC.lib), +/-15 V supplies'],
}

# ---------------------------------------------------------------- component value styles
def V_nom(name, kind):  return '{' + name + '}'
def V_mc(name, kind):   return '{mc(' + name + (',TR)}' if kind == 'R' else ',TC)}')
def V_vc(name, kind):   return f'Q=x*{name}*(1+KVC*x*x/3)' if kind == 'C' else '{' + name + '}'


def design_params(stages):
    q = [n for n, _ in stages]
    L = ['!.param F0=10k W0={2*pi*F0} R=10k']
    if 'H' in q:
        L.append('!.param QH=5')
    else:
        L.append('!.param Q1=0.5411961 Q2=1.3065630')
    for n in q:
        Q = 'QH' if n == 'H' else f'Q{n}'
        L.append(f'!.param CSKF{n}={{2*{Q}/(W0*R)}} CSKG{n}={{1/(2*{Q}*W0*R)}}')
    for n in q:
        Q = 'QH' if n == 'H' else f'Q{n}'
        L.append(f'!.param CMG{n}={{3*{Q}/(W0*R)}} CMF{n}={{1/(3*{Q}*W0*R)}}')
    L.append('!.param CTT={1/(W0*R)} ' + ' '.join(f'RQ{n}={{{"QH" if n == "H" else "Q" + n}*R}}' for n in q))
    L += [';Equal-R design equations (w0 = 2*pi*F0):',
          ';  Sallen-Key (unity gain):  C_feedback = 2Q/(w0 R),  C_ground = 1/(2Q w0 R)',
          ';  MFB (all R equal, gain -1):  C_ground = 3Q/(w0 R),  C_feedback = 1/(3Q w0 R)',
          ';  Tow-Thomas:  C = 1/(w0 R),  R_Q = Q R']
    return L


# ---------------------------------------------------------------- measurement helpers
def fourier(tag, freqs):
    """Fourier integrals of V(out_<tag>) at the given frequency expressions, over 2 ms..12 ms."""
    L = []
    for k, fr in enumerate(freqs, 1):
        L += [f'!Bc{k}_{tag} c{k}_{tag} 0 V=V(out_{tag})*cos(2*pi*{{{fr}}}*time)',
              f'!Bs{k}_{tag} s{k}_{tag} 0 V=V(out_{tag})*sin(2*pi*{{{fr}}}*time)']
    for k in range(1, len(freqs) + 1):
        L += [f'!.meas TRAN ic{k}_{tag} INTEG V(c{k}_{tag}) FROM 2m TO 12m',
              f'!.meas TRAN is{k}_{tag} INTEG V(s{k}_{tag}) FROM 2m TO 12m',
              f'!.meas TRAN h{k}_{tag} PARAM 200*sqrt(ic{k}_{tag}*ic{k}_{tag}+is{k}_{tag}*is{k}_{tag})']
    return L


def thd_meas(tag):
    L = fourier(tag, ['FIN'] + [f'{k}*FIN' for k in range(2, 6)])
    sq = '+'.join(f'h{k}_{tag}*h{k}_{tag}' for k in range(2, 6))
    L += [f'!.meas TRAN THD_dB_{tag} PARAM 20*log10(sqrt({sq})/h1_{tag})',
          f'!.meas TRAN H2_dB_{tag} PARAM 20*log10(h2_{tag}/h1_{tag})',
          f'!.meas TRAN H3_dB_{tag} PARAM 20*log10(h3_{tag}/h1_{tag})']
    return L


def save_line(tags, n):
    """One .save line per filter (LTspice accepts several): input, output and the Fourier helper nodes."""
    return ['!.save V(in)'] + ['!.save V(out_%s) ' % t + ' '.join(f'V(c{k}_{t}) V(s{k}_{t})' for k in range(1, n + 1)) for t in tags]


# ---------------------------------------------------------------- sheet assembly
def source(s, y, kind):
    x = 96
    if kind == 'AC':
        s.Vsrc(x, y, '0', ('SYMATTR Value2 AC 1 0',)); s.F((x, y + 96), '0'); bot = y + 96; desc = 'AC 1 V'
    elif kind == 'NONE':
        s.Vsrc(x, y, '0'); s.F((x, y + 96), '0'); bot = y + 96; desc = '0 V: input held at ground'
    elif kind == 'THD':
        s.Vsrc(x, y, 'SINE(0 {AMP} {FIN})'); s.F((x, y + 96), '0'); bot = y + 96; desc = 'sine, AMP volts peak at FIN'
    elif kind == 'IMD':
        s.Vsrc(x, y, 'SINE(0 {AMP/2} {FT})'); s.Vsrc(x, y + 80, 'SINE(0 {AMP/2} {FT+200})')
        s.F((x, y + 176), '0'); bot = y + 176; desc = 'two tones FT and FT+200 Hz'
    elif kind == 'STEP':
        s.Vsrc(x, y, 'PULSE(0 1 10u 10n 10n 1)'); s.F((x, y + 96), '0'); bot = y + 96; desc = '1 V step at 10 us'
    s.F((x, y + 16), 'in')
    s.box(x - 80, y - 96, x + 336, bot + 64, f'INPUT ({desc})')


def build(fname, title, rows, src, sim, model, meas, stages=BUTTER, Vf=V_nom, extra_boxes=()):
    """rows: list of (topology, tag, op spec, row title, tt_options)."""
    s = Sch()
    s.T(0, -260, ';' + title, 3)
    source(s, 160, src)
    y = 0; right = 0
    for topo, tag, op, rtitle, opt in rows:
        w = FL.BUILDERS[topo](s, 640, y, tag, op, Vf, stages, rtitle, **(opt or {}))
        right = max(right, 640 + w); y += ROW
    y += 40
    x, b = s.lines_box(0, y, sim, 'SIMULATION COMMANDS')
    x, b2 = s.lines_box(x + 64, y, design_params(stages), 'COMPONENT VALUES (design equations)')
    x, b3 = s.lines_box(x + 64, y, ['!.include opamps.lib'] + MODEL_TEXT[model], 'OP-AMP MODEL')
    bottom = max(b, b2, b3)
    for t, lines in extra_boxes:
        x, bb = s.lines_box(0, bottom + 64, lines, t); bottom = bb
    x, bb = s.lines_box(0, bottom + 64, meas, 'MEASUREMENTS', maxrows=40)
    s.write(os.path.join(OUT, fname), w=max(right, x) + 400, h=bb + 400)
    return fname


TOPOS = [('SK', 'sk'), ('MFB', 'mfb'), ('TT', 'tt')]
REAL = ['LT1128', 'LT1792']
def real_rows(cf):
    rows = []
    for oa in REAL:
        for topo, t in TOPOS:
            opt = {'cf': cf} if topo == 'TT' else None
            rows.append((topo, f'{t}_{oa.lower()}', op_real(oa), f'{FL.NAMES[topo]}  |  {oa}' +
                         ('  |  C_F across inverter feedback resistor' if topo == 'TT' else ''), opt))
    return rows


def selector(tags):
    """Noise-free selector: V(osel) = output of filter number SEL."""
    return ['!Bsel osel 0 V=' + '+'.join(f'V(out_{t})*(SEL=={i})' for i, t in enumerate(tags, 1)),
            ';SEL: ' + ', '.join(f'{i} = {t}' for i, t in enumerate(tags, 1))]


files = []
# ================================================================ T1: AC response vs GBW (ideal single-pole op-amp)
tags = [t for _, t in TOPOS]
meas = []
for t in tags:
    meas += [f'!.meas AC fc_{t} WHEN mag(V(out_{t}))=0.70711 FALL=1', f'!.meas AC peak_{t} MAX mag(V(out_{t}))',
             f'!.meas AC g100k_{t} FIND mag(V(out_{t})) AT 100k', f'!.meas AC g1M_{t} FIND mag(V(out_{t})) AT 1Meg',
             f'!.meas AC g10M_{t} FIND mag(V(out_{t})) AT 10Meg',
             f'!.meas AC sbmin_{t} MIN mag(V(out_{t})) FROM 20k TO 10Meg']
files.append(build('T1_AC_GBW.asc', 'TEST 1  |  AC response vs. op-amp GBW  |  4th-order Butterworth LPF, fc = 10 kHz, unity gain',
    [(tp, t, op_ideal(), f'{FL.NAMES[tp]}  |  FOPAMP', None) for tp, t in TOPOS], 'AC',
    ['!.param AOL=1Meg ROUT=50 GBW=100Meg', '!.ac dec 200 10 10Meg',
     '!.step param GBW list 100k 300k 1Meg 3Meg 10Meg 100Meg'], 'FOPAMP', meas))

# ================================================================ T2: THD (slew-limited op-amp)
NL_PARAMS = '!.param GBW=1Meg SRATE=0.3Meg AOL=100k ROUT=50 VSAT=4.5 CMK=0'
TRAN = ['!.tran 0 12m 0 0.1u', '!.options plotwinsize=0 numdgt=15 reltol=1e-5']
meas = sum((thd_meas(t) for t in tags), [])
files.append(build('T2_THD.asc', 'TEST 2a  |  THD vs. amplitude and frequency  |  slew-limited op-amp (FOPAMP_NL)',
    [(tp, t, op_nl(), f'{FL.NAMES[tp]}  |  FOPAMP_NL', None) for tp, t in TOPOS], 'THD',
    [NL_PARAMS, '!.param AMP=1 FIN=1k'] + TRAN +
    ['!.step param AMP list 0.1 0.5 1 2', '!.step param FIN list 1k 2k 5k'] + save_line(tags, 5), 'FOPAMP_NL', meas))

# ---------------------------------------------------------------- T2b: distortion mechanisms
mech = ['!.param GBW=1Meg SRATE=0.3Meg AOL=100k ROUT=50 VSAT=4.5', '!.param AMP=1 FIN=1k MECH=1',
        '!.param CMK={if(MECH==2,1e-5,if(MECH==3,1e-4,0))}', '!.param KVC={if(MECH==4,1e-4,if(MECH==5,1e-3,0))}'] + TRAN + \
       ['!.step param MECH list 1 2 3 4 5', '!.step param AMP list 1 2', '!.step param FIN list 1k 5k'] + save_line(tags, 5)
files.append(build('T2_THD_Mechanisms.asc',
    'TEST 2b  |  Distortion mechanisms  |  slew limit only, + op-amp common-mode distortion, + capacitor voltage coefficient',
    [(tp, t, op_nl(), f'{FL.NAMES[tp]}  |  FOPAMP_NL', None) for tp, t in TOPOS], 'THD', mech, 'FOPAMP_NL', meas,
    Vf=V_vc, extra_boxes=[('MECHANISM SELECTED BY MECH', [
        ';MECH 1: slew limit and output clip only (same as test 2a)',
        ';MECH 2: + common-mode distortion, CMK = 1e-5 (error 20 uV at Vcm = 1 V)',
        ';MECH 3: + common-mode distortion, CMK = 1e-4 (error 200 uV at Vcm = 1 V)',
        ';MECH 4: + capacitor voltage coefficient, C(v) = C*(1 + KVC*v^2), KVC = 1e-4 /V^2 (film-like)',
        ';MECH 5: + capacitor voltage coefficient, KVC = 1e-3 /V^2 (C drops 1 % at 3.2 V: X7R-like)',
        ';Capacitors are written as charge: Q = x*C*(1 + KVC*x^2/3)  ->  dQ/dx = C*(1 + KVC*x^2)'])]))

# ---------------------------------------------------------------- T2c: two-tone IMD
meas = []
for t in tags:
    meas += fourier(t, ['FT', 'FT+200', 'FT-200', 'FT+400'])
    meas += [f'!.meas TRAN IMD3_low_dBc_{t} PARAM 20*log10(h3_{t}/h1_{t})',
             f'!.meas TRAN IMD3_high_dBc_{t} PARAM 20*log10(h4_{t}/h1_{t})']
files.append(build('T2_IMD.asc', 'TEST 2c  |  Two-tone IMD (tones FT and FT+200 Hz, products at FT-200 and FT+400)',
    [(tp, t, op_nl(), f'{FL.NAMES[tp]}  |  FOPAMP_NL', None) for tp, t in TOPOS], 'IMD',
    [NL_PARAMS, '!.param AMP=1 FT=1k'] + TRAN + ['!.step param AMP list 0.5 1 2', '!.step param FT list 1k 5k'] + save_line(tags, 4), 'FOPAMP_NL', meas))

# ================================================================ T3: noise (ideal op-amp with white noise)
NOISE_MEAS = ['!.meas NOISE en_1k FIND V(onoise) AT 1k', '!.meas NOISE vn_audio INTEG V(onoise) FROM 20 TO 20k',
              '!.meas NOISE vn_total INTEG V(onoise) FROM 1 TO 10Meg']
files.append(build('T3_Noise.asc', 'TEST 3  |  Output noise vs. resistor level (capacitors scale as 1/R, so fc stays 10 kHz)',
    [(tp, t, op_noise(), f'{FL.NAMES[tp]}  |  FOPAMP_N', None) for tp, t in TOPOS], 'AC',
    ['!.param GBW=1Meg AOL=100k ROUT=50 ENOISE=10n SEL=1', '!.step param SEL list 1 2 3',
     '!.step param R list 1k 2.2k 4.7k 10k 22k 47k 100k', '!.step param ENOISE list 0 10n',
     '!.noise V(osel) V1 dec 100 1 10Meg'], 'FOPAMP_N',
    selector(tags) + NOISE_MEAS + ['!.meas NOISE DR_dB PARAM 20*log10(4.5/sqrt(2)/vn_total)']))

# ================================================================ T4: Monte Carlo
meas = []
for t in tags:
    meas += [f'!.meas AC gdc_{t} FIND mag(V(out_{t})) AT 10', f'!.meas AC fc_{t} WHEN mag(V(out_{t}))=gdc_{t}*0.70711 FALL=1',
             f'!.meas AC peak_{t} MAX mag(V(out_{t}))', f'!.meas AC g20k_{t} FIND mag(V(out_{t})) AT 20k']
files.append(build('T4_MonteCarlo.asc',
    'TEST 4  |  Monte Carlo, 1000 runs per mode  |  MCMODE 1: R 1 % and C 5 %,  2: R only,  3: C only  (uniform, mc())',
    [(tp, t, op_ideal(), f'{FL.NAMES[tp]}  |  FOPAMP', None) for tp, t in TOPOS], 'AC',
    ['!.param AOL=1Meg ROUT=50 GBW=100Meg MCMODE=1', '!.param TR={if(MCMODE==3,0,0.01)} TC={if(MCMODE==2,0,0.05)}',
     '!.step param MCMODE list 1 2 3', '!.step param run 1 1000 1', '!.ac dec 100 10 1Meg'], 'FOPAMP', meas, Vf=V_mc))

# ================================================================ T5: real op-amps (TT with 22 pF across the inverter resistor)
rt = [f'{t}_{oa.lower()}' for oa in REAL for _, t in TOPOS]
meas = []
for t in rt:
    meas += [f'!.meas AC fc_{t} WHEN mag(V(out_{t}))=0.70711 FALL=1', f'!.meas AC peak_{t} MAX mag(V(out_{t}))',
             f'!.meas AC g100k_{t} FIND mag(V(out_{t})) AT 100k', f'!.meas AC g1M_{t} FIND mag(V(out_{t})) AT 1Meg',
             f'!.meas AC g10M_{t} FIND mag(V(out_{t})) AT 10Meg']
files.append(build('T5_Real_AC.asc', 'TEST 5a  |  AC response with LT1128 and LT1792 (real output impedance, stopband feedthrough)',
    real_rows('{CF}'), 'AC', ['!.param CF=22p', '!.ac dec 200 10 10Meg'], 'REAL', meas))

meas = sum((thd_meas(t) for t in rt), [])
files.append(build('T5_Real_THD.asc', 'TEST 5b  |  THD with LT1128 and LT1792, up to 8 V peak',
    real_rows('{CF}'), 'THD', ['!.param CF=22p AMP=1 FIN=1k'] + TRAN +
    ['!.step param AMP list 0.5 2 8', '!.step param FIN list 1k 5k'] + save_line(rt, 5), 'REAL', meas))

files.append(build('T5_Real_Noise.asc', 'TEST 5c  |  Output noise with LT1128 and LT1792 vs. resistor level',
    real_rows('{CF*10k/R}'), 'AC',
    ['!.param CF=22p SEL=1', '!.step param SEL list 1 2 3 4 5 6', '!.step param R list 1k 2.2k 4.7k 10k 22k 47k 100k',
     '!.noise V(osel) V1 dec 100 1 10Meg'], 'REAL',
    selector(rt) + NOISE_MEAS + ['!.meas NOISE DR_dB PARAM 20*log10(10/sqrt(2)/vn_total)']))

# ---------------------------------------------------------------- T5d: loop gain at the stage-1 inverter output
tt = [f'tt_{oa.lower()}' for oa in REAL]
rows = [('TT', t, op_real(oa), f'TOW-THOMAS  |  {oa}  |  loop broken at U3 output for injection', {'cf': '{CF}', 'inject': True})
        for t, oa in zip(tt, REAL)]
meas = []
for i, t in enumerate(tt, 1):
    meas += [f'!Vinj{i} v3_1_{t} a_inj_{t} 0 AC 1',
             f'!.meas AC f_cross_{t} WHEN mag(V(a_inj_{t})/V(v3_1_{t}))=1 FALL=1',
             f'!.meas AC PM_deg_{t} FIND V(a_inj_{t})/V(v3_1_{t}) AT f_cross_{t}']
files.append(build('T5_TT_LoopGain.asc',
    'TEST 5d  |  Tow-Thomas: loop gain measured at the stage-1 inverter (U3) output, Middlebrook voltage injection',
    rows, 'NONE', ['!.param CF=22p', '!.step param CF list 1f 2p 5p 10p 22p 47p', '!.ac dec 400 1k 200Meg'], 'REAL',
    meas + [';T = -V(a_inj)/V(v3_1). The injection breaks the inverter loop AND the outer biquad loop at this node,',
            ';so this is the loop gain at U3 output (not the inverter alone). The phase printed for PM_deg is the phase margin.']))

# ---------------------------------------------------------------- T5e: step check (ringing and oscillation)
meas = []
for t in tt:
    meas += [f'!Bb_{t} b_{t} 0 V=V(v3_1_{t})', f'!Chp_{t} b_{t} h_{t} 1.5915n', f'!Rhp_{t} h_{t} 0 1k',
             f'!.meas TRAN ring_pp_{t} PP V(h_{t}) FROM 10.05u TO 40u',
             f'!.meas TRAN osc_pp_{t} PP V(h_{t}) FROM 0.3m TO 0.4m',
             f'!.meas TRAN pp_out_{t} PP V(out_{t}) FROM 0.3m TO 0.4m',
             f'!.meas TRAN peak_out_{t} MAX V(out_{t}) FROM 10u TO 0.4m']
rows = [('TT', t, op_real(oa), f'TOW-THOMAS  |  {oa}  |  C_F stepped', {'cf': '{CF}'}) for t, oa in zip(tt, REAL)]
files.append(build('T5_TT_StepCheck.asc',
    'TEST 5e  |  Tow-Thomas step response: ringing (100 kHz high-pass of U3 output) and sustained oscillation',
    rows, 'STEP', ['!.param CF=22p', '!.step param CF list 1f 10p 22p', '!.tran 0 0.4m 0 5n', '!.options plotwinsize=0'],
    'REAL', meas + [';ring_pp: ringing right after the step.  osc_pp: anything still oscillating at 0.3-0.4 ms (must be ~0).']))

# ---------------------------------------------------------------- T5f: op-amp characterisation
def char_fixture(s, x0, y0, oa, tag):
    s.T(x0, y0 - 56, f';{oa}: open-loop gain and phase', 3)
    ox, oy = x0 + 560, y0 + 160
    inv, ninv, out = s.opamp(ox, oy, op_real(oa)); s.gnd_ninv(ox, oy)
    s.W(inv, (ox - 96, oy + 48)); s.F((ox - 96, oy + 48), f'inv_{tag}')
    s.W((ox - 96, oy + 48), (ox - 96, oy + 16))                                   # inv -> bottom of L
    s.Lv((ox - 96, oy - 64), '1e9', side='L')                                    # L: output -> inv (closes the DC loop)
    s.W(out, (ox + 96, oy + 64)); s.F((ox + 96, oy + 64), f'oc_{tag}')
    s.W((ox - 96, oy - 64), (ox - 96, oy - 96), (ox + 96, oy - 96), (ox + 96, oy + 64))
    s.W((ox - 96, oy + 48), (ox - 224, oy + 48))
    s.Ch((ox - 288, oy + 48), '1e9')                                             # C from source to inv (AC path)
    vt = s.Vsrc(x0 + 96, oy + 32, '0', ('SYMATTR Value2 AC 1 0',))
    s.W((x0 + 96, oy + 48), (ox - 288, oy + 48)); s.F((x0 + 96, oy + 128), '0')
    s.box(x0, y0, ox + 240, y0 + 400, f'FIXTURE: {oa} (big L closes the DC loop, big C passes the AC test signal)')
    return vt


def follower_fixture(s, x0, y0, oa, tag):
    """Unity follower driven through RS = 1 Meg: the + input capacitance forms a pole at 1/(2 pi RS C)."""
    s.T(x0, y0 - 56, f';{oa}: input capacitance at the + input of a follower (as in Sallen-Key)', 3)
    ox, oy = x0 + 560, y0 + 160
    inv, ninv, out = s.opamp(ox, oy, op_real(oa))
    s.W(out, (ox + 96, oy + 64)); s.F((ox + 96, oy + 64), f'of_{tag}')
    s.W(inv, (ox - 48, oy + 48), (ox - 48, oy - 16), (ox + 96, oy - 16), (ox + 96, oy + 64))
    s.W(ninv, (ox - 128, oy + 80)); s.F((ox - 128, oy + 80), f'p_{tag}')
    e = s.Rh((ox - 288, oy + 80), '1Meg'); s.W(e, (ox - 128, oy + 80))
    s.Vsrc(x0 + 96, oy + 64, '0', ('SYMATTR Value2 AC 1 0',))
    s.W((x0 + 96, oy + 80), (ox - 288, oy + 80)); s.F((x0 + 96, oy + 160), '0')
    s.box(x0, y0, ox + 240, y0 + 400, f'FIXTURE: {oa} follower, 1 Meg source resistance')


def build_char():
    s = Sch(); s.T(0, -260, ';TEST 5f  |  Op-amp characterisation: open-loop gain/phase and + input capacitance', 3)
    meas = []
    for i, oa in enumerate(REAL):
        tag = oa.lower(); char_fixture(s, 0, i * 600, oa, tag)
        A = f'(-V(oc_{tag})/V(inv_{tag}))'
        meas += [f'!.meas AC aol_1k_{tag} FIND mag{A} AT 1k', f'!.meas AC ugf_{tag} WHEN mag{A}=1 FALL=1',
                 f'!.meas AC aol_at_ugf_{tag} FIND {A} AT ugf_{tag}',
                 f'!.meas AC aol_1M_{tag} FIND {A} AT 1Meg', f'!.meas AC aol_2M_{tag} FIND {A} AT 2Meg']
    for i, oa in enumerate(REAL):
        tag = oa.lower(); follower_fixture(s, 1700, i * 600, oa, tag)
        meas += [f'!.meas AC f3_in_{tag} WHEN mag(V(p_{tag}))=0.70711 FALL=1',
                 f'!.meas AC Cin_pF_{tag} PARAM 1e12/(2*pi*1e6*f3_in_{tag})']
    y = 1260
    x, b = s.lines_box(0, y, ['!.ac dec 100 10 200Meg', '!.options gfarad=0'], 'SIMULATION COMMANDS')
    x, b3 = s.lines_box(x + 64, y, ['!.include opamps.lib'] + MODEL_TEXT['REAL'], 'OP-AMP MODEL')
    x, bb = s.lines_box(0, max(b, b3) + 64, meas + [
        ';Open-loop gain A = -V(out)/V(inv) with the + input grounded (big L closes the DC loop, big C passes the AC signal).',
        ';Phase of A at ugf = phase margin as a unity follower.',
        ';Cin_pF: capacitance at the + input of a follower, from the pole formed with the 1 Meg source resistor.'], 'MEASUREMENTS')
    s.write(os.path.join(OUT, 'T5_OpAmp_Char.asc'), w=3400, h=bb + 400)
    return 'T5_OpAmp_Char.asc'
files.append(build_char())

# ================================================================ T6: high-Q single biquad (Q = 1, 2, 5, 10)
def hq_rows(op, model):
    return [(tp, t, op, f'{FL.NAMES[tp]}  |  single 2nd-order stage, f0 = 10 kHz  |  {model}', None) for tp, t in TOPOS]
meas = []
for t in tags:
    meas += [f'!.meas AC gdc_{t} FIND mag(V(out_{t})) AT 10',
             f'!.meas AC f0_{t} WHEN re(V(out_{t}))=0 CROSS=1',
             f'!.meas AC gf0_{t} FIND mag(V(out_{t})) AT f0_{t}',
             f'!.meas AC peak_{t} MAX mag(V(out_{t}))']
HQ_NOTE = [';f0: frequency where Re(H) = 0 (phase -90 deg; +90 deg for the inverting MFB).',
           ';gf0: gain at f0; for an ideal biquad |H(f0)| = Q, so Q_measured = gf0/gdc.']
files.append(build('T6_HighQ_AC.asc', 'TEST 6a  |  High-Q single biquad: f0 and Q accuracy vs. Q and op-amp GBW',
    hq_rows(op_ideal(), 'FOPAMP'), 'AC',
    ['!.param AOL=1Meg ROUT=50 GBW=100Meg', '!.step param QH list 1 2 5 10', '!.step param GBW list 1Meg 3Meg 10Meg 100Meg',
     '!.ac dec 400 10 1Meg'], 'FOPAMP', meas + HQ_NOTE, stages=HIGHQ))

meas = [m for m in meas if 'peak_' not in m]
op_mc = {'val': 'FOPAMP', 'attr': ('SYMATTR SpiceLine GB={mc(GBW,TG)} AV={AOL} RO={ROUT}',)}
files.append(build('T6_HighQ_MC.asc',
    'TEST 6b  |  High-Q single biquad: Monte Carlo of f0 and Q  |  MCMODE 1: R 1 %, C 5 %   2: op-amp GBW +/-30 % (3 MHz nominal)',
    hq_rows(op_mc, 'FOPAMP, GBW varies per op-amp in MCMODE 2'), 'AC',
    ['!.param AOL=1Meg ROUT=50 GBW=3Meg MCMODE=1', '!.param TR={if(MCMODE==1,0.01,0)} TC={if(MCMODE==1,0.05,0)} TG={if(MCMODE==2,0.3,0)}',
     '!.step param MCMODE list 1 2', '!.step param QH list 2 5 10', '!.step param run 1 300 1',
     '!.ac dec 1000 10 100k'], 'FOPAMP', meas + HQ_NOTE, stages=HIGHQ, Vf=V_mc))

files.append(build('T6_HighQ_Noise.asc', 'TEST 6c  |  High-Q single biquad: output noise vs. Q (R = 10k, op-amp 10 nV/rtHz)',
    hq_rows(op_noise(), 'FOPAMP_N'), 'AC',
    ['!.param GBW=10Meg AOL=1Meg ROUT=50 ENOISE=10n SEL=1', '!.step param SEL list 1 2 3', '!.step param QH list 1 2 5 10',
     '!.noise V(osel) V1 dec 100 1 10Meg'], 'FOPAMP_N', selector(tags) + NOISE_MEAS, stages=HIGHQ))

print('\n'.join(files)); print(len(files), 'schematics')
