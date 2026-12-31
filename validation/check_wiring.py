"""Wiring and value check of every generated schematic.

For each .asc: rebuild the circuit from its wires (netlist.py), evaluate the component values from the
schematic's own .param lines, solve its AC response with the MNA solver, and compare every filter output
with a reference circuit built straight from the design equations (ref.py). Identical circuits agree
to rounding error (< 1e-9 relative).
"""
import sys, glob, os, re, math
import numpy as np
import mna, netlist as NL, ref

GB_REAL = {'OA_LT1128': 20e6, 'OA_LT1792': 5.6e6}     # linear stand-ins for the wiring check only


def opspec(el, P):
    v = el['value']
    if v in GB_REAL: return dict(GB=GB_REAL[v], AV=1e6, RO=50)
    a = el['attr'].get('SpiceLine', '') + ' ' + el['attr'].get('SpiceLine2', '')
    d = {k: NL.ev(x, P) for k, x in re.findall(r'(\w+)=(\{[^}]*\}|\S+)', a)}
    return dict(GB=d['GB'], AV=d.get('AV', 1e6), RO=d.get('RO', 50))


def capval(v, P):
    if v.startswith('Q='):                      # Q=x*NAME*(1+KVC*x*x/3) -> small-signal C at 0 V = NAME
        return NL.ev(re.match(r'Q=x\*(\w+)\*', v).group(1), P)
    return NL.ev(v, P)


def to_mna(els, dirs, P):
    E = []; ops = []
    for el in els:
        k, n = el['kind'], el['nodes']
        if k == 'res': E.append(('R', n[0], n[1], NL.ev(el['value'], P)))
        elif k == 'cap': E.append(('C', n[0], n[1], capval(el['value'], P)))
        elif k == 'voltage': E.append(('V', n[0], n[1], 1.0 if n[0] == 'in' else 0.0))
        elif k == 'ind': return None, None
        else:
            o = opspec(el, P); ops.append((el['value'], o['GB']))
            E += ref.op_lin(el['name'] + '_', n[1], n[0], n[2], o['GB'], o['AV'], o['RO'])
    for d in dirs:                               # injection sources: AC 0 for the comparison (closes the loop)
        m = re.match(r'(Vinj\d+) (\S+) (\S+) 0 AC 1', d)
        if m: E.append(('V', m.group(2).lower(), m.group(3).lower(), 0.0))
    return E, ops


def reference(tag, P, opfn, cf):
    Qs = [P['qh']] if 'qh' in P else [P['q1'], P['q2']]
    topo = tag.split('_')[0]
    if topo == 'tt': return ref.tt(Qs, P['r'], P['f0'], opfn, tag, cf)
    return {'sk': ref.sk, 'mfb': ref.mfb}[topo](Qs, P['r'], P['f0'], opfn, tag)


def check(fn, overrides=None):
    els, dirs, warn = NL.netlist(fn)
    P = {k.lower(): v for k, v in NL.params(dirs, overrides).items()}
    E, ops = to_mna(els, dirs, P)
    name = os.path.basename(fn)
    if E is None:
        return name, warn, 'fixture (not a filter): wiring only', None
    tags = sorted({n[4:] for el in els for n in el['nodes'] if n.startswith('out_')})
    f = np.logspace(1, 7, 121); worst = 0; res = {}
    for tag in tags:
        sub = [el for el in els if el['kind'] == 'OpAmps\\\\opamp' and any(n.endswith('_' + tag) or n == 'out_' + tag for n in el['nodes'])]
        opv = sub[0]['value'] if sub else 'FOPAMP'
        o = opspec(sub[0], P) if sub else dict(GB=1e8, AV=1e6, RO=50)
        opfn = lambda p, inp, inn, out: ref.op_lin(p, inp, inn, out, o['GB'], o['AV'], o['RO'])
        cf = 0
        if tag.startswith('tt') and 'cf' in P:
            cf = P['cf'] * (10e3 / P['r'] if 'Noise' in name else 1)
        Rf = reference(tag, P, opfn, cf) + [('V', 'in', '0', 1.0)]
        h1 = mna.solve(E, f, 'out_' + tag); h2 = mna.solve(Rf, f, 'out_' + tag)
        d = np.max(np.abs(h1 - h2) / np.maximum(np.abs(h2), 1e-12)); worst = max(worst, d)
        res[tag] = (h1, f)
    return name, warn, f'{len(tags)} filters, {len(ops)} op-amps, max deviation from reference {worst:.1e}', res


if __name__ == '__main__':
    files = sorted(glob.glob(sys.argv[1] + '/*.asc'))
    for fn in files:
        name, warn, msg, _ = check(fn)
        print(f'{name:26} warnings: {len(warn)}  {msg}')
        for w in warn[:10]: print('     ', w)
