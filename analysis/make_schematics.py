"""Draw the three second-order low-pass sections used in the study.

Usage:  python analysis/make_schematics.py [output_folder]   (default: figures)
Needs:  schemdraw, matplotlib
Writes: circuit_sallen_key.png, circuit_mfb.png, circuit_tow_thomas.png
"""
import os
import sys

import schemdraw
import schemdraw.elements as elm
from schemdraw.util import Point

schemdraw.use('matplotlib')
FS = 11


def sallen_key(d):
    d.config(fontsize=FS, unit=2.2, lw=1.2)
    d.add(elm.Dot(open=True).label('$v_i$', 'left'))
    d.add(elm.Resistor().right().label('$R$'))
    a = d.add(elm.Dot())
    d.add(elm.Resistor().right().label('$R$'))
    b = d.add(elm.Dot())
    d.add(elm.Line().right(0.6))
    op = d.add(elm.Opamp(leads=True).anchor('in2').scale(0.8))
    d.add(elm.Capacitor().at(b.center).down().label('$C_2$', loc='bottom'))
    d.add(elm.Ground())
    d.add(elm.Line().at(op.out).right(0.6))
    o = d.add(elm.Dot())
    d.add(elm.Dot(open=True).at(o.center).label('$v_o$', 'right'))
    d.add(elm.Line().at(op.in1).up(0.9))
    d.add(elm.Line().tox(o.center))
    d.add(elm.Line().toy(o.center))
    d.add(elm.Capacitor().at(a.center).up(2.4).label('$C_1$', loc='bottom'))
    d.add(elm.Line().tox(o.center))
    d.add(elm.Line().toy(o.center))


def mfb(d):
    d.config(fontsize=FS, unit=2.2, lw=1.2)
    d.add(elm.Dot(open=True).label('$v_i$', 'left'))
    d.add(elm.Resistor().right().label('$R$'))
    a = d.add(elm.Dot())
    d.add(elm.Resistor().right().label('$R$'))
    n = d.add(elm.Dot())
    d.add(elm.Line().right(0.6))
    op = d.add(elm.Opamp(leads=True).anchor('in1').scale(0.8))
    d.add(elm.Line().at(op.in2).down(0.5))
    d.add(elm.Ground())
    d.add(elm.Capacitor().at(a.center).down().label('$C_1$', loc='bottom'))
    d.add(elm.Ground())
    d.add(elm.Line().at(op.out).right(0.6))
    o = d.add(elm.Dot())
    d.add(elm.Dot(open=True).at(o.center).label('$v_o$', 'right'))
    d.add(elm.Line().at(n.center).up(1.2))
    d.add(elm.Capacitor().tox(o.center).label('$C_2$'))
    d.add(elm.Line().toy(o.center))
    d.add(elm.Line().at(a.center).up(2.6))
    d.add(elm.Resistor().tox(o.center).label('$R$'))
    d.add(elm.Line().toy(o.center))


def inverting_stage(d, start, feedback, name):
    d.add(elm.Resistor().at(start).right().label('$R$'))
    n = d.add(elm.Dot())
    d.add(elm.Line().right(0.6))
    op = d.add(elm.Opamp(leads=True).anchor('in1').scale(0.8).label(name, 'center', fontsize=FS - 2))
    d.add(elm.Line().at(op.in2).down(0.5))
    d.add(elm.Ground())
    d.add(elm.Line().at(op.out).right(0.6))
    o = d.add(elm.Dot())
    for part, label, height in feedback:
        d.add(elm.Line().at(n.center).up(height))
        d.add(part().tox(o.center).label(label))
        d.add(elm.Line().toy(o.center))
    return o


def tow_thomas(d):
    d.config(fontsize=FS, unit=2.2, lw=1.2)
    d.add(elm.Dot(open=True).label('$v_i$', 'left'))
    d.add(elm.Resistor().right().label('$R$'))
    p = d.add(elm.Dot())
    d.add(elm.Line().right(1.0))
    n1 = d.add(elm.Dot())
    d.add(elm.Line().right(0.6))
    op1 = d.add(elm.Opamp(leads=True).anchor('in1').scale(0.8).label('U1', 'center', fontsize=FS - 2))
    d.add(elm.Line().at(op1.in2).down(0.5))
    d.add(elm.Ground())
    d.add(elm.Line().at(op1.out).right(0.6))
    o1 = d.add(elm.Dot())
    d.add(elm.Line().at(n1.center).up(1.2))
    d.add(elm.Capacitor().tox(o1.center).label('$C$'))
    d.add(elm.Line().toy(o1.center))
    d.add(elm.Line().at(n1.center).up(2.4))
    d.add(elm.Resistor().tox(o1.center).label('$R_Q = QR$'))
    d.add(elm.Line().toy(o1.center))
    o2 = inverting_stage(d, o1.center, [(elm.Capacitor, '$C$', 1.2)], 'U2')
    d.add(elm.Line().at(o2.center).down(1.6))
    d.add(elm.Line().right(1.2))
    d.add(elm.Dot(open=True).label('$v_o$', 'right'))
    o3 = inverting_stage(d, o2.center, [(elm.Resistor, '$R$', 1.2), (elm.Capacitor, '$C_F$', 2.4)], 'U3')
    d.add(elm.Line().at(o3.center).toy(Point((0, n1.center[1] + 3.5))))
    d.add(elm.Line().tox(p.center))
    d.add(elm.Resistor().toy(p.center).label('$R$', loc='bottom'))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'figures'
    os.makedirs(out, exist_ok=True)
    for draw, name in ((sallen_key, 'circuit_sallen_key'), (mfb, 'circuit_mfb'), (tow_thomas, 'circuit_tow_thomas')):
        d = schemdraw.Drawing(show=False, inches_per_unit=0.45)
        draw(d)
        d.draw(show=False)
        d.save(os.path.join(out, name + '.png'), dpi=200)
        print('wrote', os.path.join(out, name + '.png'))


if __name__ == '__main__':
    main()
