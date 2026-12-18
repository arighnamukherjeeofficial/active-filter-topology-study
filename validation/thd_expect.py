"""Expected THD / IMD for tests 2a, 2b, 2c from the independent transient solver (tran3.py)."""
import sys, time, json, numpy as np, ref, tran3
Q=[0.5411961,1.3065630]; R=10e3; F0=10e3
def opnl(p,inp,inn,out):
    n1,n2=p+'n1',p+'n2'
    return [('GT','0',n1,inp,inn),('R',n1,'0',tran3.AV),('C',n1,'0',1/(2*np.pi*tran3.GB)),('E',n2,'0',n1,'0',1.0),('R',n2,out,tran3.RO)]
def circuit(topo,tag):
    e={'sk':ref.sk,'mfb':ref.mfb,'tt':ref.tt}[topo](Q,R,F0,opnl,tag)
    # filter capacitors get a 5th field (voltage coefficient applies); op-amp internal caps do not
    return [x+(1,) if x[0]=='C' and not x[1].endswith('n1') else x for x in e]+[('V','in','0',0)]
def run(topo,A,F,cmk=0.0,kvc=0.0,imd=False):
    tran3.CMK=np.asarray(cmk,float); tran3.KVC=np.asarray(kvc,float)
    e=circuit(topo,topo)
    if imd:
        src=lambda t: A/2*(np.sin(2*np.pi*F*t)+np.sin(2*np.pi*(F+200)*t)); fr=[[f,f+200,f-200,f+400] for f in F]
    else:
        src=lambda t: A*np.sin(2*np.pi*F*t); fr=[[k*f for k in range(1,6)] for f in F]
    H,vmax=tran3.simulate(e,src,freqs=fr,outs=('out_'+topo,))
    return H[0],vmax
if __name__=='__main__':
    t0=time.time()
    A=np.array([0.1,0.5,1,2]*3); F=np.repeat([1e3,2e3,5e3],4)
    H,vm=run('sk',A,F)
    for i in range(len(A)):
        h=H[i]; print(F[i],A[i],'THD %.2f'%(20*np.log10(np.sqrt((h[1:]**2).sum())/h[0])))
    print('time %.0f s'%(time.time()-t0), 'vmax',vm)
