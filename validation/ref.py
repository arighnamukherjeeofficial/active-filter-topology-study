"""Reference circuits written directly from the design equations (no .asc involved)."""
import math
def op_lin(p, inp, inn, out, GB, AV=1e6, RO=50):
    n1, n2 = p + 'n1', p + 'n2'
    return [('G', '0', n1, inp, inn, 1.0), ('R', n1, '0', AV), ('C', n1, '0', 1 / (2 * math.pi * GB)),
            ('E', n2, '0', n1, '0', 1.0), ('R', n2, out, RO)]
def caps(Q, R, F0):
    w = 2 * math.pi * F0
    return dict(skf=2*Q/(w*R), skg=1/(2*Q*w*R), mg=3*Q/(w*R), mf=1/(3*Q*w*R), ctt=1/(w*R), rq=Q*R)
def sk(Qs, R, F0, op, tag):
    e = []; src = 'in'
    for i, Q in enumerate(Qs, 1):
        c = caps(Q, R, F0); a, b = f'a{i}{tag}', f'b{i}{tag}'; o = f'out_{tag}' if i == len(Qs) else f'o{i}{tag}'
        e += [('R', src, a, R), ('R', a, b, R), ('C', a, o, c['skf']), ('C', b, '0', c['skg'])] + op(f'U{i}{tag}', b, o, o)
        src = o
    return e
def mfb(Qs, R, F0, op, tag):
    e = []; src = 'in'
    for i, Q in enumerate(Qs, 1):
        c = caps(Q, R, F0); a, n = f'a{i}{tag}', f'n{i}{tag}'; o = f'out_{tag}' if i == len(Qs) else f'o{i}{tag}'
        e += [('R', src, a, R), ('R', a, n, R), ('R', a, o, R), ('C', a, '0', c['mg']), ('C', n, o, c['mf'])] + op(f'U{i}{tag}', '0', n, o)
        src = o
    return e
def tt(Qs, R, F0, op, tag, cf=0):
    e = []; src = 'in'
    for i, Q in enumerate(Qs, 1):
        c = caps(Q, R, F0)
        n1, v1, n2, v2, n3, v3 = [f'{x}{i}{tag}' for x in ('n1', 'v1', 'n2', 'v2', 'n3', 'v3')]
        if i == len(Qs): v2 = f'out_{tag}'
        e += [('R', src, n1, R), ('C', n1, v1, c['ctt']), ('R', n1, v1, c['rq']), ('R', v3, n1, R),
              ('R', v1, n2, R), ('C', n2, v2, c['ctt']), ('R', v2, n3, R), ('R', n3, v3, R)]
        if cf: e.append(('C', n3, v3, cf))
        e += op(f'A{i}{tag}', '0', n1, v1) + op(f'B{i}{tag}', '0', n2, v2) + op(f'C{i}{tag}', '0', n3, v3)
        src = v2
    return e
