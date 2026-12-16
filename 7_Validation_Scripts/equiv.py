"""Proves two .asc files describe the identical circuit and simulation (layout ignored)."""
import sys
PINS={'res':[(16,16),(16,96)],'cap':[(16,0),(16,64)],'voltage':[(0,16),(0,96)],'OpAmps\\\\opamp':[(-32,48),(-32,80),(32,64)]}
ROT={'R0':lambda x,y:(x,y),'R90':lambda x,y:(-y,x),'R180':lambda x,y:(-x,-y),'R270':lambda x,y:(y,-x)}
def load(fn):
    W=[];F=[];S=[];T=[]
    for L in open(fn,newline='').read().split('\r\n'):
        t=L.split(' ')
        if t[0]=='WIRE': W.append(((int(t[1]),int(t[2])),(int(t[3]),int(t[4]))))
        elif t[0]=='FLAG': F.append(((int(t[1]),int(t[2])),t[3]))
        elif t[0]=='SYMBOL': S.append({'kind':t[1],'x':int(t[2]),'y':int(t[3]),'rot':t[4],'attr':[]})
        elif L.startswith('SYMATTR '):
            k=t[1]; v=L[len('SYMATTR ')+len(k)+1:]
            if k=='InstName': S[-1]['name']=v
            else: S[-1]['attr'].append((k,v))
        elif t[0]=='TEXT': T.append(' '.join(t[5:]))
    par={}
    def f(a):
        par.setdefault(a,a)
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    def u(a,b): par[f(a)]=f(b)
    pts=set()
    for a,b in W: u(a,b); pts|={a,b}
    for s in S:
        s['pins']=[tuple(p+q for p,q in zip((s['x'],s['y']),ROT[s['rot']](*pp))) for pp in PINS[s['kind']]]
        pts|=set(s['pins'])
    # points lying inside a wire segment connect in LTspice too
    for p in list(pts)+[p for p,_ in F]:
        for a,b in W:
            if p in (a,b): continue
            if (a[0]==b[0]==p[0] and min(a[1],b[1])<p[1]<max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<p[0]<max(a[0],b[0])): u(p,a)
    byname={}
    for p,n in F: byname.setdefault(n,[]).append(p); f(p)
    for n,ps in byname.items():
        for p in ps[1:]: u(p,ps[0])
    names={}
    for p,n in F: names.setdefault(f(p),set()).add(n)
    members={}
    for s in S:
        for i,p in enumerate(s['pins']): members.setdefault(f(p),set()).add((s['name'],i))
    def netid(p):
        r=f(p); return (frozenset(members.get(r,())),frozenset(names.get(r,())))
    comps={s['name']:(s['kind'],s['rot'] in('R0','R180') or s['kind']!='res',tuple(sorted(s['attr'])),tuple(netid(p) for p in s['pins'])) for s in S}
    comps={k:(v[0],v[2],v[3]) for k,v in comps.items()}
    directives=sorted(t for t in T if t.startswith('!'))
    return comps,directives
def same(a,b):
    ca,da=load(a); cb,db=load(b)
    probs=[]
    if set(ca)!=set(cb): probs.append(f'component sets differ: {set(ca)^set(cb)}')
    for k in set(ca)&set(cb):
        if ca[k][0]!=cb[k][0]: probs.append(f'{k}: kind')
        if ca[k][1]!=cb[k][1]: probs.append(f'{k}: attributes {ca[k][1]} vs {cb[k][1]}')
        if ca[k][2]!=cb[k][2]: probs.append(f'{k}: connections differ')
    if da!=db: probs.append(f'directives differ: {set(da)^set(db)}')
    return probs
if __name__=='__main__':
    print(same(sys.argv[1],sys.argv[2]) or 'IDENTICAL')
