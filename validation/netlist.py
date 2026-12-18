"""Reads an LTspice .asc file back into a netlist, from the wires and pin positions only.

Independent of the generator: it uses LTspice's pin geometry and connectivity rules
(wires, junctions at wire ends, flags with equal names joined).
"""
import re, math

PINS = {'res': [(16, 16), (16, 96)], 'cap': [(16, 0), (16, 64)], 'ind': [(16, 16), (16, 96)],
        'voltage': [(0, 16), (0, 96)], 'OpAmps\\\\opamp': [(-32, 48), (-32, 80), (32, 64)]}
ROT = {'R0': lambda x, y: (x, y), 'R90': lambda x, y: (-y, x), 'R180': lambda x, y: (-x, -y), 'R270': lambda x, y: (y, -x)}


def parse(fn):
    W, F, S, T = [], [], [], []
    for L in open(fn, newline='').read().split('\r\n'):
        t = L.split(' ')
        if t[0] == 'WIRE': W.append(((int(t[1]), int(t[2])), (int(t[3]), int(t[4]))))
        elif t[0] == 'FLAG': F.append(((int(t[1]), int(t[2])), t[3]))
        elif t[0] == 'SYMBOL': S.append({'kind': t[1], 'x': int(t[2]), 'y': int(t[3]), 'rot': t[4], 'attr': {}})
        elif t[0] == 'SYMATTR': S[-1]['attr'][t[1]] = L.split(' ', 2)[2] if len(t) > 2 else ''
        elif t[0] == 'TEXT': T.append(L.split(' ', 5)[5])
    for s in S:
        s['name'] = s['attr']['InstName']
        s['pins'] = [tuple(a + b for a, b in zip((s['x'], s['y']), ROT[s['rot']](*p))) for p in PINS[s['kind']]]
    return W, F, S, T


def onseg(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if p in (a, b): return False
    if x1 == x2 == x: return min(y1, y2) < y < max(y1, y2)
    if y1 == y2 == y: return min(x1, x2) < x < max(x1, x2)
    return False


def nets(W, F, S):
    par = {}
    def f(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    def u(a, b): par[f(a)] = f(b)
    for a, b in W: u(a, b)
    pts = {p for w in W for p in w} | {p for p, _ in F} | {p for s in S for p in s['pins']}
    warn = []
    for p in pts:
        for a, b in W:
            if onseg(p, a, b): warn.append(f'point {p} lies inside wire {a}-{b}')
    byname = {}
    for p, n in F: byname.setdefault(n.lower(), []).append(p)
    for n, ps in byname.items():
        for p in ps[1:]: u(p, ps[0])
    name = {}
    for p, n in F:
        r = f(p)
        if r in name and name[r] != n.lower(): warn.append(f'net has two names: {name[r]} and {n}')
        name[r] = n.lower()
    cnt = {}
    for p in pts: cnt[f(p)] = 0
    for s in S:
        for p in s['pins']: cnt[f(p)] += 1
    for a, b in W: cnt[f(a)] += 1
    for p, _ in F: cnt[f(p)] += 1
    for s in S:
        for p in s['pins']:
            if cnt[f(p)] < 2: warn.append(f"{s['name']} pin {p} unconnected")
    def net(p):
        r = f(p); return name.get(r, f'N{r[0]}_{r[1]}'.replace('-', 'm'))
    return net, warn


def netlist(fn):
    """Returns (elements, directives, warnings). Element: dict(kind, name, nodes, value, attr)."""
    W, F, S, T = parse(fn); net, warn = nets(W, F, S)
    els = []
    for s in S:
        els.append({'kind': s['kind'], 'name': s['name'], 'nodes': [net(p) for p in s['pins']],
                    'value': s['attr'].get('Value', ''), 'attr': s['attr']})
    dirs = [t[1:] for t in T if t.startswith('!')]
    return els, dirs, warn


# ---------------------------------------------------------------- expression evaluation (LTspice syntax subset)
SUF = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'meg': 1e6, 'g': 1e9, 't': 1e12}
NUM = re.compile(r'(?<![A-Za-z_\d.])(\d+\.?\d*(?:[eE][-+]?\d+)?)(meg|[fpnumkgt])?(?![A-Za-z_\d])', re.I)


def py_expr(e):
    e = e.strip()
    if e.startswith('{') and e.endswith('}'): e = e[1:-1]
    e = NUM.sub(lambda m: repr(float(m.group(1)) * (SUF[m.group(2).lower()] if m.group(2) else 1)), e)
    return e.replace('**', '^').replace('^', '**')


def ev(e, P):
    """Evaluates an LTspice expression; parameter names are case-insensitive. mc(x,tol) -> nominal x."""
    env = {k.lower(): v for k, v in P.items()}
    env.update(pi=math.pi, sqrt=math.sqrt, log10=math.log10, abs=abs, mc=lambda x, t: x,
               _if=lambda c, a, b: a if c else b)
    e = re.sub(r'\bif\(', '_if(', py_expr(e).lower())
    return eval(e, {'__builtins__': {}}, env)


def params(dirs, overrides=None):
    """Evaluates all .param lines (in order, repeatedly so forward references resolve)."""
    raw = {}
    for d in dirs:
        if d.lower().startswith('.param'):
            for k, v in re.findall(r'(\w+)=(\{[^}]*\}|\S+)', d[6:]): raw[k] = v
    if overrides: raw.update({k: repr(v) for k, v in overrides.items()})
    P = {}
    for _ in range(10):
        for k, v in raw.items():
            try: P[k] = ev(v, P)
            except Exception: pass
    return P


def steps(dirs):
    out = []
    for d in dirs:
        m = re.match(r'\.step param (\w+) list (.*)', d, re.I)
        if m: out.append((m.group(1), [ev(x, {}) for x in m.group(2).split()]))
        m = re.match(r'\.step param (\w+) ([\d.]+) ([\d.]+) ([\d.]+)$', d, re.I)
        if m: out.append((m.group(1), list(range(int(m.group(2)), int(m.group(3)) + 1, int(m.group(4))))))
    return out
