# Independent Monte Carlo using exact biquad formulas (ideal op-amp; GBW=100 MHz differs by <0.02%)
import numpy as np
rng=np.random.default_rng(1); N=20000; TR=0.01; TC=0.05
u=lambda nom,tol: nom*(1+tol*rng.uniform(-1,1,N))   # same as LTspice mc(): uniform
f=np.concatenate([[10.0],np.linspace(1e3,30e3,5801)]); s=2j*np.pi*f[None,:]
R=10e3
def sk_stage(cf,cg):
    R1,R2,C1,C2=u(R,TR),u(R,TR),u(cf,TC),u(cg,TC)
    return 1/(s**2*(R1*R2*C1*C2)[:,None]+s*(C2*(R1+R2))[:,None]+1)
def mfb_stage(cg,cf):
    R1,R2,R3,C1,C2=u(R,TR),u(R,TR),u(R,TR),u(cg,TC),u(cf,TC)
    num=-1/(R1*R3*C1*C2); a1=(1/C1)*(1/R1+1/R2+1/R3); a0=1/(R2*R3*C1*C2)
    return num[:,None]/(s**2+s*a1[:,None]+a0[:,None])
def tt_stage(RQn):
    Rin,Rf,Ri,Ra,Rb=[u(R,TR) for _ in range(5)]; RQ=u(RQn,TR); Cq,Ci=u(1.592e-9,TC),u(1.592e-9,TC)
    num=1/(Rin*Ri*Ci*Cq); a1=1/(RQ*Cq); a0=Rb/(Ra*Rf*Ri*Ci*Cq)
    return num[:,None]/(s**2+s*a1[:,None]+a0[:,None])
def stats(H,name):
    m=abs(H); gdc=m[:,0]; m=m[:,1:]; ff=f[1:]
    rel=m/gdc[:,None]
    idx=np.argmax(rel<=0.70711,axis=1)
    fc=ff[idx-1]+(ff[idx]-ff[idx-1])*(rel[np.arange(N),idx-1]-0.70711)/(rel[np.arange(N),idx-1]-rel[np.arange(N),idx])
    pk=20*np.log10(m.max(axis=1)); g20=20*np.log10(m[:,np.searchsorted(ff,20e3)])
    gd=20*np.log10(gdc)
    print(f"{name:11} fc mean {fc.mean()/1e3:7.3f} kHz  sd {fc.std()/1e3:6.3f} kHz ({fc.std()/fc.mean()*100:4.2f}%)  "
          f"min/max {fc.min()/1e3:6.2f}/{fc.max()/1e3:6.2f} | DC gain sd {gd.std():5.3f} dB | "
          f"peak mean {pk.mean():5.3f} sd {pk.std():5.3f} dB max {pk.max():5.2f} | g20k mean {g20.mean():6.2f} sd {g20.std():5.2f} dB")
    return fc
nom=1/(s**2); 
stats(sk_stage(1.723e-9,1.470e-9)*sk_stage(4.159e-9,0.609e-9),'Sallen-Key')
stats(mfb_stage(2.584e-9,0.980e-9)*mfb_stage(6.238e-9,0.406e-9),'MFB')
stats(tt_stage(5.41e3)*tt_stage(13.07e3),'Tow-Thomas')
