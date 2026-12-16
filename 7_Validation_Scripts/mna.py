import numpy as np
# Small exact AC solver (MNA). Elements: ('R',a,b,val) ('C',a,b,val) ('G',p,n,cp,cn,gm) ('E',p,n,cp,cn,gain) ('V',p,n,acval)
def solve(elems, freqs, out):
    nodes=sorted({x for e in elems for x in e[1:-1] if isinstance(x,str)}-{'0'})
    idx={n:i for i,n in enumerate(nodes)}
    vs=[e for e in elems if e[0] in 'VE']
    N=len(nodes)+len(vs); res=[]
    for f in freqs:
        s=2j*np.pi*f; A=np.zeros((N,N),complex); b=np.zeros(N,complex)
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
            elif t in 'VE':
                p,n=e[1],e[2]
                if p!='0': A[idx[p],k]+=1; A[k,idx[p]]+=1
                if n!='0': A[idx[n],k]-=1; A[k,idx[n]]-=1
                if t=='V': b[k]=e[3]
                else:
                    cp,cn,gain=e[3],e[4],e[5]
                    if cp!='0': A[k,idx[cp]]-=gain
                    if cn!='0': A[k,idx[cn]]+=gain
                k+=1
        x=np.linalg.solve(A,b); res.append(x[idx[out]])
    return np.array(res)

AOL=1e6; ROUT=50
def opamp(pfx,inp,inn,out,GBW):
    n1,n2=pfx+'n1',pfx+'n2'
    # G1 0 n1 inp inn 1 : current gm*(vinp-vinn) flows from 0 into n1 -> injects into n1
    return [('G','0',n1,inp,inn,1.0),('R',n1,'0',AOL),('C',n1,'0',1/(2*np.pi*GBW)),
            ('E',n2,'0',n1,'0',1.0),('R',n2,out,ROUT)]
