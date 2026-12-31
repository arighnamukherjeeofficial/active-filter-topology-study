"""Schematic drawing primitives for LTspice .asc files.

Pin geometry is taken from LTspice's own symbols (res.asy, cap.asy, ind.asy, voltage.asy,
OpAmps/opamp.asy). One Sch object = one .asc sheet; any number of filters can be placed on it.
"""
CH = 11   # approximate width of one character of size-2 text (schematic units)


class Sch:
    def __init__(s):
        s.wires, s.flags, s.syms, s.texts, s.rects = [], [], [], [], []
        s.n = {}

    # ---------------- basic elements
    def W(s, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                s.wires.append((a, b))

    def F(s, p, name):
        s.flags.append((p, name))

    def sym(s, kind, x, y, rot, pref, val, extra=(), win=()):
        s.n[pref] = s.n.get(pref, 0) + 1
        name = f'{pref}{s.n[pref]}'
        s.syms.append((kind, x, y, rot, name, val, extra, win))
        return name

    def T(s, x, y, text, size=2):
        s.texts.append((x, y, text, size))

    def box(s, x1, y1, x2, y2, title=None):
        s.rects.append((x1, y1, x2, y2))
        if title:
            s.T(x1 + 16, y1 + 24, ';' + title)

    # ---------------- two-terminal parts
    def Rh(s, L, val):        # horizontal resistor from left point L, length 80
        x, y = L
        s.sym('res', x + 96, y - 16, 'R90', 'R', val, win=('WINDOW 0 0 56 VBottom 2', 'WINDOW 3 32 56 VTop 2'))
        return (x + 80, y)

    def Ch(s, L, val):        # horizontal capacitor from left point L, length 64
        x, y = L
        s.sym('cap', x + 64, y - 16, 'R90', 'C', val, win=('WINDOW 0 0 32 VBottom 2', 'WINDOW 3 32 32 VTop 2'))
        return (x + 64, y)

    def Rv(s, B, val, side='R'):   # vertical resistor, bottom pin at B, length 80
        x, y = B
        w = () if side == 'R' else ('WINDOW 0 -4 40 Right 2', 'WINDOW 3 -4 76 Right 2')
        s.sym('res', x - 16, y - 96, 'R0', 'R', val, win=w)
        return (x, y - 80)

    def Cv(s, T, val, side='R'):   # vertical capacitor, top pin at T, length 64
        x, y = T
        w = () if side == 'R' else ('WINDOW 0 -8 8 Right 2', 'WINDOW 3 -8 56 Right 2')
        s.sym('cap', x - 16, y, 'R0', 'C', val, win=w)
        return (x, y + 64)

    def Lv(s, T, val, side='R'):   # vertical inductor, top pin at T, length 80
        x, y = T
        w = () if side == 'R' else ('WINDOW 0 -8 40 Right 2', 'WINDOW 3 -8 76 Right 2')
        s.sym('ind', x - 16, y - 16, 'R0', 'L', val, win=w)
        return (x, y + 80)

    def Vsrc(s, x, y, val, extra=()):   # + pin (x, y+16), - pin (x, y+96)
        return s.sym('voltage', x, y, 'R0', 'V', val, extra)

    # ---------------- op-amp: returns (inverting, non-inverting, output) pin points
    def opamp(s, ox, oy, op):
        s.sym('OpAmps\\\\opamp', ox, oy, 'R0', 'U', op['val'], op.get('attr', ()))
        return (ox - 32, oy + 48), (ox - 32, oy + 80), (ox + 32, oy + 64)

    def gnd_ninv(s, ox, oy):
        s.W((ox - 32, oy + 80), (ox - 48, oy + 80), (ox - 48, oy + 112))
        s.F((ox - 48, oy + 112), '0')

    # ---------------- text blocks
    def lines_box(s, x, y, lines, title, maxrows=48):
        """Directive or comment lines in a titled box, split into columns of maxrows. Returns (right, bottom)."""
        cols = [lines[i:i + maxrows] for i in range(0, len(lines), maxrows)] or [[]]
        cx = x; bottom = y
        for k, col in enumerate(cols):
            w = max(len(l) for l in col) * CH + 48; h = len(col) * 32 + 72
            s.box(cx, y, cx + w, y + h, title if k == 0 else title + ' (continued)')
            for i, l in enumerate(col):
                s.T(cx + 16, y + 64 + 32 * i, l)
            cx += w + 32; bottom = max(bottom, y + h)
        return cx - 32, bottom

    def write(s, fn, w=6400, h=6000):
        L = ['Version 4', f'SHEET 1 {w} {h}']
        L += [f'WIRE {a[0]} {a[1]} {b[0]} {b[1]}' for a, b in s.wires]
        L += [f'FLAG {p[0]} {p[1]} {n}' for p, n in s.flags]
        for kind, x, y, rot, name, val, extra, win in s.syms:
            L.append(f'SYMBOL {kind} {x} {y} {rot}'); L += list(win)
            L.append(f'SYMATTR InstName {name}')
            if val:
                L.append(f'SYMATTR Value {val}')
            L += list(extra)
        L += [f'RECTANGLE Normal {x1} {y1} {x2} {y2}' for x1, y1, x2, y2 in s.rects]
        L += [f'TEXT {x} {y} Left {sz} {t}' for x, y, t, sz in s.texts]
        open(fn, 'w', newline='').write('\r\n'.join(L) + '\r\n')
