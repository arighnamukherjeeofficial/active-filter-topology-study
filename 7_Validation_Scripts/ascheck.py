import sys,re,numpy as np
from mna import solve,opamp
PINS={'res':[(16,16),(16,96)],'cap':[(16,0),(16,64)],'voltage':[(0,16),(0,96)],'OpAmps\\\\opamp':[(-32,48),(-32,80),(32,64)]}
ROT={'R0':lambda x,y:(x,y),'R90':lambda x,y:(-y,x),'R180':lambda x,y:(-x,-y),'R270':lambda x,y:(y,-x)}
def parse(fn):
    W=[];F=[];S=[];T=[]
    for L in open(fn,newline='').read().split('\r\n'):
        t=L.split(' ')
        if t[0]=='WIRE': W.append(((int(t[1]),int(t[2])),(int(t[3]),int(t[4]))))
        elif t[0]=='FLAG': F.append(((int(t[1]),int(t[2])),t[3]))
        elif t[0]=='SYMBOL': S.append({'kind':t[1],'x':int(t[2]),'y':int(t[3]),'rot':t[4]})
        elif L.startswith('SYMATTR InstName'): S[-1]['name']=t[2]
        elif L.startswith('SYMATTR Value '): S[-1]['val']=t[2]
        elif t[0]=='TEXT': T.append(' '.join(t[5:]))
    for s in S: s['pins']=[tuple(a+b for a,b in zip((s['x'],s['y']),ROT[s['rot']](*p))) for p in PINS[s['kind']]]
    return W,F,S,T
def onseg(p,a,b):
    (x,y),(x1,y1),(x2,y2)=p,a,b
    if p in (a,b): return False
    if x1==x2==x: return min(y1,y2)<y<max(y1,y2)
    if y1==y2==y: return min(x1,x2)<x<max(x1,x2)
    return False
def nets(W,F,S):
    par={}
    def f(a):
        par.setdefault(a,a)
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    def u(a,b): par[f(a)]=f(b)
    for a,b in W: u(a,b)
    pts={p for w in W for p in w}|{p for p,_ in F}|{p for s in S for p in s['pins']}
    warn=[]
    for p in pts:
        for a,b in W:
            if onseg(p,a,b): warn.append(f'point {p} lies inside wire {a}-{b}')
    byname={}
    for p,n in F: byname.setdefault(n,[]).append(p)
    for n,ps in byname.items():
        for p in ps[1:]: u(p,ps[0])
    name={}
    for p,n in F: name[f(p)]=n
    def net(p): r=f(p); return name.get(r,f'N{r[0]}_{r[1]}'.replace('-','m'))
    # dangling pins: pin not touching anything else
    cnt={}
    for p in pts: cnt[f(p)]=0
    for s in S:
        for p in s['pins']: cnt[f(p)]+=1
    for a,b in W: cnt[f(a)]+=1
    for p,_ in F: cnt[f(p)]+=1
    for s in S:
        for p in s['pins']:
            if cnt[f(p)]<2: warn.append(f"{s['name']} pin {p} unconnected")
    return net,warn
def value(v,P):
    v=v.strip('{}')
    if v in P: return P[v]
    m=re.match(r'([\d.]+)([a-zA-Z]*)',v); return float(m.group(1))*{'k':1e3,'n':1e-9,'':1,'meg':1e6}[m.group(2).lower()]
def build(fn,GBW):
    W,F,S,T=parse(fn); net,warn=nets(W,F,S)
    P={'R':10e3,'C':1.592e-9}
    e=[]
    for s in S:
        n=[net(p) for p in s['pins']]
        if s['kind']=='res': e.append(('R',n[0],n[1],value(s['val'],P)))
        elif s['kind']=='cap': e.append(('C',n[0],n[1],value(s['val'],P)))
        elif s['kind']=='voltage': e.append(('V',n[0],n[1],1.0))
        else: e+=opamp(s['name']+'_',n[1],n[0],n[2],GBW)   # symbol order: inv, noninv, out
    return e,warn
if __name__=='__main__':
    f=np.logspace(1,7,6001)
    for fn in sys.argv[1:]:
        e,warn=build(fn,1e5); print(fn,'warnings:',warn or 'none')
        for GBW in (1e5,3e5,1e6,3e6,1e7,1e8):
            e,_=build(fn,GBW); db=20*np.log10(abs(solve(e,f,'out')))
            i=np.where(db<=-3.0103)[0][0]; fc=np.interp(-3.0103,[db[i],db[i-1]],[f[i],f[i-1]])
            print(f'  GBW {GBW/1e6:6.1f}M  fc {fc/1e3:7.3f} kHz  peak {db.max():6.3f} dB  @100k {np.interp(5,np.log10(f),db):6.1f}')
