"""The three filter topologies, drawn on a sheet at a given position.

Every builder takes:
  s      the Sch sheet
  x0,y0  top-left corner of the filter row
  tag    suffix for this filter's nets (output = out_<tag>, internal nets carry _<tag>)
  op     op-amp spec: {'val': subcircuit name, 'attr': (SpiceLine attributes)}
  V      value function V(param_name, kind) -> value text for the component ('R' or 'C')
  stages list of (Q_param_name, Q_label) - one entry per biquad (2 for the 4th-order filter)
The input of every filter is the shared net 'in'.
Component values come from the design-equation parameters defined in the schematic:
  Sallen-Key (equal R, unity gain):  CSKF<i> = 2Q/(w0 R),  CSKG<i> = 1/(2Q w0 R)
  MFB (all R equal, gain -1):        CMG<i>  = 3Q/(w0 R),  CMF<i>  = 1/(3Q w0 R)
  Tow-Thomas:                        CTT = 1/(w0 R),  RQ<i> = Q R
Returns the width of the drawn row.
"""
ROW_LABEL_DY = -56


def label(s, x0, y0, text):
    s.T(x0, y0 + ROW_LABEL_DY, ';' + text, 3)


def sallen_key(s, x0, y0, tag, op, V, stages, title):
    label(s, x0, y0, title)
    ox, oy = x0 + 416, y0 + 224
    s.F((ox - 384, oy + 80), 'in')
    for i, (q, qlab) in enumerate(stages, 1):
        inv, ninv, out = s.opamp(ox, oy, op)
        Pin = (ox - 384, oy + 80)
        s.W(Pin, (ox - 320, oy + 80)); e = s.Rh((ox - 320, oy + 80), V('R', 'R')); A = (ox - 208, oy + 80); s.W(e, A)
        s.W(A, (ox - 176, oy + 80)); e = s.Rh((ox - 176, oy + 80), V('R', 'R')); B = (ox - 64, oy + 80); s.W(e, B); s.W(B, ninv)
        s.W(B, (ox - 64, oy + 112)); bot = s.Cv((ox - 64, oy + 112), V(f'CSKG{q}', 'C')); s.W(bot, (ox - 64, oy + 208))
        s.F((ox - 64, oy + 208), '0')
        s.W(A, (ox - 208, oy - 32)); s.Cv((ox - 208, oy - 96), V(f'CSKF{q}', 'C'), side='L')
        Pout = (ox + 96, oy + 64); J = (ox + 64, oy + 64)
        s.W((ox - 208, oy - 96), (ox - 208, oy - 128), (ox + 96, oy - 128), Pout)
        s.W(out, J, Pout); s.W(inv, (ox - 48, oy + 48), (ox - 48, oy + 0), (ox + 64, oy + 0), J)
        s.box(ox - 416, oy - 224, ox + 144, oy + 272, f'STAGE {i}  (Q = {qlab}, unity-gain Sallen-Key)')
        last = i == len(stages)
        if last:
            s.F(Pout, f'out_{tag}')
        else:
            s.W(Pout, (ox + 176, oy + 64), (ox + 176, oy + 80), (ox + 192, oy + 80))
            ox += 576
    return ox + 144 - x0


def mfb(s, x0, y0, tag, op, V, stages, title):
    label(s, x0, y0, title)
    ox, oy = x0 + 416, y0 + 256
    s.F((ox - 384, oy + 48), 'in')
    for i, (q, qlab) in enumerate(stages, 1):
        inv, ninv, out = s.opamp(ox, oy, op); s.gnd_ninv(ox, oy)
        Pin = (ox - 384, oy + 48)
        s.W(Pin, (ox - 320, oy + 48)); e = s.Rh((ox - 320, oy + 48), V('R', 'R')); A = (ox - 208, oy + 48); s.W(e, A)
        s.W(A, (ox - 176, oy + 48)); e = s.Rh((ox - 176, oy + 48), V('R', 'R')); N = (ox - 64, oy + 48); s.W(e, N); s.W(N, inv)
        s.W(A, (ox - 208, oy + 112)); bot = s.Cv((ox - 208, oy + 112), V(f'CMG{q}', 'C'), side='L')
        s.W(bot, (ox - 208, oy + 208)); s.F((ox - 208, oy + 208), '0')
        s.W(N, (ox - 64, oy - 16)); s.Cv((ox - 64, oy - 80), V(f'CMF{q}', 'C'))
        Xo = ox + 160; Pout = (Xo, oy + 64)
        s.W((ox - 64, oy - 80), (ox - 64, oy - 112), (Xo, oy - 112))
        s.W(A, (ox - 208, oy - 16)); s.Rv((ox - 208, oy - 16), V('R', 'R'), side='L')
        s.W((ox - 208, oy - 96), (ox - 208, oy - 176), (Xo, oy - 176), (Xo, oy - 112), Pout); s.W(out, Pout)
        s.box(ox - 416, oy - 256, ox + 208, oy + 256, f'STAGE {i}  (Q = {qlab}, inverting MFB)')
        if i == len(stages):
            s.F(Pout, f'out_{tag}')
        else:
            s.W(Pout, (ox + 224, oy + 64), (ox + 224, oy + 48), (ox + 256, oy + 48))
            ox += 640
    return ox + 208 - x0


def _inverting(s, ox, oy, op, feedback, break_out=None):
    """Inverting op-amp; feedback rows above it. break_out: net name to put on the output instead of wiring it."""
    inv, ninv, out = s.opamp(ox, oy, op); s.gnd_ninv(ox, oy)
    Pn = (ox - 64, oy + 48); Pout = (ox + 160, oy + 64)
    s.W(Pn, inv)
    if break_out:
        s.F(out, break_out)
    else:
        s.W(out, Pout)
    prevn, prevo = Pn, Pout
    for k, (typ, val) in enumerate(feedback):
        y = oy - 32 - 96 * k; J = (ox - 64, y); K = (ox + 160, y)
        s.W(prevn, J); s.W(prevo, K)
        if typ == 'C':
            s.W(J, (ox + 16, y)); e = s.Ch((ox + 16, y), val); s.W(e, K)
        else:
            s.W(J, (ox + 8, y)); e = s.Rh((ox + 8, y), val); s.W(e, K)
        prevn, prevo = J, K
    return Pn, Pout, prevn


def _input_r(s, ox, oy, Pn, V):
    Pi = (ox - 320, oy + 48); s.W(Pi, (ox - 224, oy + 48)); e = s.Rh((ox - 224, oy + 48), V('R', 'R')); s.W(e, Pn)
    return Pi


def tow_thomas(s, x0, y0, tag, op, V, stages, title, cf=None, inject=False):
    """cf: value text of the capacitor across the inverter feedback resistor (None = no capacitor).
    inject: break stage 1's inverter output (net a_inj_<tag>) for the loop-gain test."""
    label(s, x0, y0, title)
    ox, oy = x0 + 368, y0 + 336
    src = 'in'
    for st, (q, qlab) in enumerate(stages, 1):
        Pn, PoA, Jtop = _inverting(s, ox, oy, op, [('C', V('CTT', 'C')), ('R', V(f'RQ{q}', 'R'))])   # lossy integrator
        Pi = _input_r(s, ox, oy, Pn, V); s.F(Pi, src)
        J3 = (ox - 64, oy - 224); s.W(Jtop, J3); s.W((ox - 320, oy - 224), (ox - 224, oy - 224))
        e = s.Rh((ox - 224, oy - 224), V('R', 'R')); s.W(e, J3); s.F((ox - 320, oy - 224), f'v3_{st}_{tag}')
        oxB = ox + 512
        PnB, PoB, _ = _inverting(s, oxB, oy, op, [('C', V('CTT', 'C'))])                            # integrator
        s.W(PoA, (ox + 176, oy + 64), (ox + 176, oy + 48), (oxB - 320, oy + 48)); _input_r(s, oxB, oy, PnB, V)
        oxC = oxB + 512
        fb = [('R', V('R', 'R'))] + ([('C', cf)] if cf else [])
        PnC, PoC, _ = _inverting(s, oxC, oy, op, fb,
                                 break_out=f'a_inj_{tag}' if (inject and st == 1) else None)          # inverter
        s.W(PoB, (oxB + 176, oy + 64), (oxB + 176, oy + 48), (oxC - 320, oy + 48)); _input_r(s, oxC, oy, PnC, V)
        s.F(PoC, f'v3_{st}_{tag}')
        last = st == len(stages)
        src = f'out_{tag}' if last else f'v2_{st}_{tag}'
        s.F(PoB, src)
        s.box(ox - 368, oy - 336, oxC + 240, oy + 192,
              f'STAGE {st}  (Q = {qlab}):  lossy integrator  ->  integrator  ->  inverter')
        if not last:
            ox = oxC + 640
    return oxC + 240 - x0


BUILDERS = {'SK': sallen_key, 'MFB': mfb, 'TT': tow_thomas}
NAMES = {'SK': 'SALLEN-KEY', 'MFB': 'MFB', 'TT': 'TOW-THOMAS'}
