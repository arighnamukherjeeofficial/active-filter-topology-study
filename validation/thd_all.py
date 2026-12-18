import json, numpy as np
from thd_expect import run
out={}
db=lambda x: float(20*np.log10(x))
# 2a: THD sweep
A=np.array([0.1,0.5,1,2]*3); F=np.repeat([1e3,2e3,5e3],4)
for tp in ('sk','mfb','tt'):
    H,vm=run(tp,A,F)
    for i in range(len(A)):
        h=H[i]; out[f'T2_THD|amp={A[i]:g}|fin={F[i]:g}|thd_db_{tp}']=db(np.sqrt((h[1:]**2).sum())/h[0])
        out[f'T2_THD|amp={A[i]:g}|fin={F[i]:g}|h2_db_{tp}']=db(h[1]/h[0]); out[f'T2_THD|amp={A[i]:g}|fin={F[i]:g}|h3_db_{tp}']=db(h[2]/h[0])
    print('2a',tp,flush=True)
# 2b: mechanisms
M=np.repeat([1,2,3,4,5],4); A2=np.tile(np.repeat([1,2],2),5).astype(float); F2=np.tile([1e3,5e3],10)
cmk=np.where(M==2,1e-5,np.where(M==3,1e-4,0)); kvc=np.where(M==4,1e-4,np.where(M==5,1e-3,0))
for tp in ('sk','mfb','tt'):
    H,vm=run(tp,A2,F2,cmk,kvc)
    for i in range(len(M)):
        h=H[i]; k=f'T2_THD_Mechanisms|mech={M[i]}|amp={A2[i]:g}|fin={F2[i]:g}|'
        out[k+f'thd_db_{tp}']=db(np.sqrt((h[1:]**2).sum())/h[0]); out[k+f'h2_db_{tp}']=db(h[1]/h[0]); out[k+f'h3_db_{tp}']=db(h[2]/h[0])
    print('2b',tp,flush=True)
# 2c: IMD
A3=np.array([0.5,1,2]*2); F3=np.repeat([1e3,5e3],3)
for tp in ('sk','mfb','tt'):
    H,vm=run(tp,A3,F3,imd=True)
    for i in range(len(A3)):
        h=H[i]; k=f'T2_IMD|amp={A3[i]:g}|ft={F3[i]:g}|'
        out[k+f'imd3_low_dbc_{tp}']=db(h[2]/h[0]); out[k+f'imd3_high_dbc_{tp}']=db(h[3]/h[0])
    print('2c',tp,flush=True)
json.dump(out,open('expected_T2.json','w'),indent=0)
print('done',len(out))
