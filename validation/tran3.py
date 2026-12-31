# Independent transient simulator (MNA + trapezoidal), same non-linear op-amp model as opamps.lib FOPAMP_NL:
# tanh slew-limited input stage + common-mode distortion CMK*(Vcm^2+Vcm^3); optional capacitor voltage coefficient KVC.
import numpy as np, scipy.linalg as sl
GB=1e6; AV=1e5; RO=50; SR=0.3e6; VS=4.5
CMK=0.0; KVC=0.0      # scalars or arrays (one value per batch column)
IMAX=SR/(2*np.pi*GB)
def opamp_nl(p,inp,inn,out):
    n1,n2=p+'n1',p+'n2'
    return [('GT','0',n1,inp,inn),('R',n1,'0',AV),('C',n1,'0',1/(2*np.pi*GB)),
            ('E',n2,'0',n1,'0',1.0),('R',n2,out,RO)]
def simulate(elems, srcfun, t_end=12e-3, dt=0.1e-6, outs=('out',), win=(2e-3,12e-3), freqs=None):
    """srcfun(t)-> array(batch) input voltage. Returns Fourier coefficient integrals of outs over win at freqs (array batch x K)."""
    nodes=sorted({x for e in elems for x in e[1:] if isinstance(x,str)}-{'0'})
    idx={n:i for i,n in enumerate(nodes)}; vs=[e for e in elems if e[0] in 'VE']
    N=len(nodes)+len(vs); A=np.zeros((N,N))
    def stamp(a,c,y):
        if a!='0': A[idx[a],idx[a]]+=y
        if c!='0': A[idx[c],idx[c]]+=y
        if a!='0' and c!='0': A[idx[a],idx[c]]-=y; A[idx[c],idx[a]]-=y
    caps=[]; gts=[]; k=len(nodes); vrow=None; erows=[]; nlc=[]
    for e in elems:
        t=e[0]
        if t=='R': stamp(e[1],e[2],1/e[3])
        elif t=='C':
            stamp(e[1],e[2],2*e[3]/dt); caps.append(e)
            if len(e)>4: nlc.append((idx.get(e[1]),idx.get(e[2]),e[3]))   # filter capacitor: voltage coefficient applies
        elif t=='GT':  # linear part gm=1, current into n (e[2]) = vd
            _,p,n,cp,cn=e; gts.append((idx[n],idx[cp] if cp!='0' else None,idx[cn] if cn!='0' else None))
            for node,sg in ((p,1),(n,-1)):
                if node=='0': continue
                if cp!='0': A[idx[node],idx[cp]]+=sg
                if cn!='0': A[idx[node],idx[cn]]-=sg
        elif t in 'VE':
            p,n=e[1],e[2]
            if p!='0': A[idx[p],k]+=1; A[k,idx[p]]+=1
            if n!='0': A[idx[n],k]-=1; A[k,idx[n]]-=1
            if t=='V': vrow=k
            else:
                if e[3]!='0': A[k,idx[e[3]]]-=e[5]
                if e[4]!='0': A[k,idx[e[4]]]+=e[5]
                erows.append(idx[e[3]])
            k+=1
    lu=sl.lu_factor(A)
    B=len(srcfun(0.0)); x=np.zeros((N,B))
    ci=[(idx.get(c[1]),idx.get(c[2]),2*c[3]/dt) for c in caps]; ic=[np.zeros(B) for _ in caps]
    oi=[idx[o] for o in outs]
    acc=np.zeros((len(outs),B,len(freqs[0]),2))  # integrals
    nsteps=int(round(t_end/dt)); vmax=0
    def vd(xx,g):
        n,cp,cn=g; a=(xx[cp] if cp is not None else 0); b=(xx[cn] if cn is not None else 0)
        vcm=(a+b)/2
        return a-b-CMK*(vcm*vcm+vcm*vcm*vcm), a-b
    V=lambda xx,i: xx[i] if i is not None else 0
    qn=lambda v,C: C*KVC*v**3/3                      # extra charge of a capacitor C(v)=C(1+KVC v^2)
    inl=[np.zeros(B) for _ in nlc]
    prev_vals=None
    for s in range(1,nsteps+1):
        t=s*dt; b=np.zeros((N,B)); b[vrow]=srcfun(t)
        for (a,c,g),i0 in zip(ci,ic):
            va=x[a] if a is not None else 0; vc=x[c] if c is not None else 0
            hist=g*(va-vc)+i0
            if a is not None: b[a]+=hist
            if c is not None: b[c]-=hist
        xn=x
        for it in range(20):
            bb=b.copy()
            for g in gts:
                d,dlin=vd(xn,g); bb[g[0]]+=IMAX*np.tanh(d/IMAX)-dlin
            for (a,c,C),i0 in zip(nlc,inl):
                inew=2/dt*(qn(V(xn,a)-V(xn,c),C)-qn(V(x,a)-V(x,c),C))-i0
                if a is not None: bb[a]-=inew
                if c is not None: bb[c]+=inew
            xnew=sl.lu_solve(lu,bb)
            if np.max(abs(xnew-xn))<1e-13: xn=xnew; break
            xn=xnew
        else: raise RuntimeError('no convergence')
        for j,((a,c,C),i0) in enumerate(zip(nlc,inl)):
            inl[j]=2/dt*(qn(V(xn,a)-V(xn,c),C)-qn(V(x,a)-V(x,c),C))-i0
        # update cap currents (trapezoidal)
        for j,((a,c,g),i0) in enumerate(zip(ci,ic)):
            vo=(x[a] if a is not None else 0)-(x[c] if c is not None else 0)
            vn=(xn[a] if a is not None else 0)-(xn[c] if c is not None else 0)
            ic[j]=g*(vn-vo)-i0
        vmax=max(vmax,max(abs(xn[r]).max() for r in erows))
        x=xn
        # trapezoidal Fourier integration over window
        if win[0]-1e-12<=t<=win[1]+1e-12:
            w=0.5 if (abs(t-win[0])<1e-12 or abs(t-win[1])<1e-12) else 1.0
            for oo,o in enumerate(oi):
                v=x[o]
                for kk in range(len(freqs[0])):
                    ph=2*np.pi*np.array([fr[kk] for fr in freqs])*t
                    acc[oo,:,kk,0]+=w*dt*v*np.cos(ph); acc[oo,:,kk,1]+=w*dt*v*np.sin(ph)
    if vmax>=VS: print('WARNING: op-amp output reached clip level',vmax)
    T=win[1]-win[0]
    return 2/T*np.sqrt(acc[...,0]**2+acc[...,1]**2), vmax
