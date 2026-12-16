import sys,time,numpy as np, circuits, tran
circuits.opamp=lambda p,i,n,o,G: tran.opamp_nl(p,i,n,o)
topo={'SK':circuits.sallen_key,'MFB':circuits.mfb,'TT':circuits.tow_thomas}[sys.argv[1]]
mode=sys.argv[2]; tend=float(sys.argv[3]) if len(sys.argv)>3 else 12e-3
e=topo(None)
if mode=='THD':
    A=np.array([0.1,0.5,1,2]*3); F=np.repeat([1e3,2e3,5e3],4)
    src=lambda t: A*np.sin(2*np.pi*F*t)
    freqs=[[k*f for k in range(1,6)] for f in F]
else:
    A=np.array([0.5,1,2]*2); FA=np.repeat([1e3,5e3],3)
    src=lambda t: A/2*(np.sin(2*np.pi*FA*t)+np.sin(2*np.pi*(FA+200)*t))
    freqs=[[f,f+200,f-200,f+400] for f in FA]
t0=time.time(); H,vmax=tran.simulate(e,src,t_end=tend,freqs=freqs,win=(2e-3,tend))
H=H[0]
print(sys.argv[1],mode,'time %.0fs'%(time.time()-t0),'max opamp out %.2f V'%vmax)
for i in range(len(A)):
    if mode=='THD':
        h=H[i]; thd=20*np.log10(np.sqrt((h[1:]**2).sum())/h[0])
        print(f'F={F[i]/1e3:.0f}k A={A[i]:4} h1={h[0]:.5f} THD={thd:7.1f} dB  H2={20*np.log10(h[1]/h[0]):7.1f} H3={20*np.log10(h[2]/h[0]):7.1f}')
    else:
        h=H[i]; print(f'FA={FA[i]/1e3:.0f}k A={A[i]:4} f1={h[0]:.5f} IMD3_lo={20*np.log10(h[2]/h[0]):7.1f} IMD3_hi={20*np.log10(h[3]/h[0]):7.1f} dBc')
