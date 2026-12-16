# Independent noise analysis (exact, small-signal) of the three filters with op-amp voltage noise.
import numpy as np, circuits
K=1.380649e-23; T=300.15; FOURKT=4*K*T
GB=1e6; AV=1e5; RO=50; RN=1e-16/FOURKT   # Rn gives 10 nV/rtHz
def opamp_n(EN):
    def f(p,inp,inn,out,G=None):
        x,ip,n1,n2=p+'x',p+'ip',p+'n1',p+'n2'
        return [('E',ip,inp,x,'0',EN/10e-9),('R',x,'0',RN),
                ('G','0',n1,ip,inn,1.0),('R',n1,'0',AV),('C',n1,'0',1/(2*np.pi*GB)),
                ('E',n2,'0',n1,'0',1.0),('R',n2,out,RO)]
    return f
def build(topo,Rv,EN):
    s=Rv/10e3
    circuits.R=Rv
    circuits.SK=[(1.723e-9/s,1.470e-9/s),(4.159e-9/s,0.609e-9/s)]
    circuits.MFB=[(2.584e-9/s,0.980e-9/s),(6.238e-9/s,0.406e-9/s)]
    circuits.TT_C=1.592e-9/s; circuits.TT_RQ=[5.41e3*s,13.07e3*s]
    circuits.opamp=opamp_n(EN)
    return {'SK':circuits.sallen_key,'MFB':circuits.mfb,'TT':circuits.tow_thomas}[topo](None)
def noise(elems,f):
    nodes=sorted({x for e in elems for x in e[1:] if isinstance(x,str)}-{'0'})
    idx={n:i for i,n in enumerate(nodes)}; vs=[e for e in elems if e[0] in 'VE']
    N=len(nodes)+len(vs); Rs=[e for e in elems if e[0]=='R']
    psd=np.zeros(len(f)); gain=np.zeros(len(f))
    for fi,fr in enumerate(f):
        s=2j*np.pi*fr; A=np.zeros((N,N),complex); b=np.zeros((N,len(Rs)+1),complex)
        def stamp(a,c,y):
            if a!='0': A[idx[a],idx[a]]+=y
            if c!='0': A[idx[c],idx[c]]+=y
            if a!='0' and c!='0': A[idx[a],idx[c]]-=y; A[idx[c],idx[a]]-=y
        k=len(nodes)
        for e in elems:
            t=e[0]
            if t=='R': stamp(e[1],e[2],1/e[3])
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
                if t=='V': b[k,-1]=1
                else:
                    if e[3]!='0': A[k,idx[e[3]]]-=e[5]
                    if e[4]!='0': A[k,idx[e[4]]]+=e[5]
                k+=1
        for j,(_,a,c,r) in enumerate(Rs):
            if a!='0': b[idx[a],j]+=1
            if c!='0': b[idx[c],j]-=1
        x=np.linalg.solve(A,b)
        z=x[idx['out'],:-1]; psd[fi]=np.sum(FOURKT/np.array([r[3] for r in Rs])*abs(z)**2)
        gain[fi]=abs(x[idx['out'],-1])
    return np.sqrt(psd),gain
if __name__=='__main__':
    f=np.logspace(0,7,1401)
    def integ(d,lo,hi):
        m=(f>=lo)&(f<=hi); return np.sqrt(np.trapezoid(d[m]**2,f[m]))
    print(f"{'Topo':4}{'R':>6}{'EN':>7}{'en@1k nV':>10}{'audio uV':>10}{'total uV':>10}{'DR dB':>8}")
    for topo in ('SK','MFB','TT'):
        for Rv in (1e3,10e3,100e3):
            for EN in (0,10e-9):
                d,g=noise(build(topo,Rv,EN),f)
                tot=integ(d,1,10e6)
                print(f"{topo:4}{Rv/1e3:5.0f}k{EN*1e9:6.0f}n{np.interp(3,np.log10(f),d)*1e9:10.2f}{integ(d,20,20e3)*1e6:10.3f}{tot*1e6:10.3f}{20*np.log10(4.5/np.sqrt(2)/tot):8.1f}")
