# Approximate noise of the filters with real op-amps, from datasheet noise specs (white + 1/f)
import numpy as np, circuits
K=1.380649e-23; T=300.15; FOURKT=4*K*T
OPS={'LT1128':dict(GB=20e6,AV=2e7,RO=80,en=0.85e-9,fce=3.9,inn=1.0e-12,fci=213),
     'LT1792':dict(GB=5.6e6,AV=4.8e6,RO=50,en=4.2e-9,fce=29.3,inn=10e-15,fci=0)}
def opamp_real(op):
    p_=OPS[op]
    def f(p,inp,inn,out,G=None):
        x,ip,n1,n2=p+'x',p+'ip',p+'n1',p+'n2'
        return [('E',ip,inp,x,'0',1.0),('RD',x,'0',1.0),
                ('G','0',n1,ip,inn,1.0),('R',n1,'0',p_['AV']),('C',n1,'0',1/(2*np.pi*p_['GB'])),
                ('E',n2,'0',n1,'0',1.0),('R',n2,out,p_['RO']),
                ('NV',x,'0',lambda fr: p_['en']**2*(1+p_['fce']/fr)),
                ('NI',inp,'0',lambda fr: p_['inn']**2*(1+p_['fci']/fr)),
                ('NI',inn,'0',lambda fr: p_['inn']**2*(1+p_['fci']/fr))]
    return f
def build(topo,Rv,op):
    s=Rv/10e3; circuits.R=Rv
    circuits.SK=[(1.723e-9/s,1.470e-9/s),(4.159e-9/s,0.609e-9/s)]
    circuits.MFB=[(2.584e-9/s,0.980e-9/s),(6.238e-9/s,0.406e-9/s)]
    circuits.TT_C=1.592e-9/s; circuits.TT_RQ=[5.41e3*s,13.07e3*s]
    circuits.opamp=opamp_real(op)
    return {'SK':circuits.sallen_key,'MFB':circuits.mfb,'TT':circuits.tow_thomas}[topo](None)
def noise(elems,f):
    lin=[e for e in elems if e[0] not in ('NV','NI')]
    nodes=sorted({x for e in lin for x in e[1:] if isinstance(x,str)}-{'0'})
    idx={n:i for i,n in enumerate(nodes)}; nv=[e for e in lin if e[0] in 'VE']
    N=len(nodes)+len(nv)
    srcs=[(e[1],e[2],(lambda r: (lambda fr: FOURKT/r))(e[3])) for e in lin if e[0]=='R']
    srcs+=[(e[1],e[2],e[3]) for e in elems if e[0] in ('NV','NI')]  # NV through 1 ohm: current PSD = en^2
    psd=np.zeros(len(f))
    for fi,fr in enumerate(f):
        s=2j*np.pi*fr; A=np.zeros((N,N),complex); b=np.zeros((N,len(srcs)),complex)
        def stamp(a,c,y):
            if a!='0': A[idx[a],idx[a]]+=y
            if c!='0': A[idx[c],idx[c]]+=y
            if a!='0' and c!='0': A[idx[a],idx[c]]-=y; A[idx[c],idx[a]]-=y
        k=len(nodes)
        for e in lin:
            t=e[0]
            if t in ('R','RD'): stamp(e[1],e[2],1/e[3])
            elif t=='C': stamp(e[1],e[2],s*e[3])
            elif t=='G':
                _,p,n,cp,cn,g=e
                for node,sg in ((p,1),(n,-1)):
                    if node=='0': continue
                    if cp!='0': A[idx[node],idx[cp]]+=sg*g
                    if cn!='0': A[idx[node],idx[cn]]-=sg*g
            else:
                p,n=e[1],e[2]
                if p!='0': A[idx[p],k]+=1; A[k,idx[p]]+=1
                if n!='0': A[idx[n],k]-=1; A[k,idx[n]]-=1
                if t=='E':
                    if e[3]!='0': A[k,idx[e[3]]]-=e[5]
                    if e[4]!='0': A[k,idx[e[4]]]+=e[5]
                k+=1
        for j,(a,c,_) in enumerate(srcs):
            if a!='0': b[idx[a],j]+=1
            if c!='0': b[idx[c],j]-=1
        z=np.linalg.solve(A,b)[idx['out']]
        psd[fi]=sum(abs(z[j])**2*srcs[j][2](fr) for j in range(len(srcs)))
    return np.sqrt(psd)
if __name__=='__main__':
    f=np.logspace(0,7,701)
    integ=lambda d,lo,hi: np.sqrt(np.trapezoid(d[(f>=lo)&(f<=hi)]**2,f[(f>=lo)&(f<=hi)]))
    print(f"{'Op-amp':7}{'Topo':5}{'R':>6}{'en@1k nV':>10}{'audio uV':>10}{'total uV':>10}{'DR dB':>8}")
    for op in OPS:
        for topo in ('SK','MFB','TT'):
            for Rv in (1e3,10e3,100e3):
                d=noise(build(topo,Rv,op),f); tot=integ(d,1,1e7)
                print(f"{op:7}{topo:5}{Rv/1e3:5.0f}k{np.interp(3,np.log10(f),d)*1e9:10.2f}{integ(d,20,20e3)*1e6:10.3f}{tot*1e6:10.3f}{20*np.log10(10/np.sqrt(2)/tot):8.1f}")
