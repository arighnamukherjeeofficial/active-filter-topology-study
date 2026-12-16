import numpy as np
from mna import solve
from circuits import sallen_key,mfb,tow_thomas
f=np.logspace(1,7,6001)
rows=[]
for name,fn in (('Sallen-Key',sallen_key),('MFB',mfb),('Tow-Thomas',tow_thomas)):
    for GBW in (1e5,3e5,1e6,3e6,10e6,100e6):
        H=solve(fn(GBW),f,'out'); db=20*np.log10(abs(H))
        i=np.where(db<=-3.0103)[0][0]
        fc=np.interp(-3.0103,[db[i],db[i-1]],[f[i],f[i-1]])
        g=lambda x: np.interp(np.log10(x),np.log10(f),db)
        sb=(f>20e3)
        rows.append((name,GBW/1e6,fc/1e3,db.max(),g(100e3),g(1e6),g(10e6),db[sb].min()))
print(f"{'Topology':11}{'GBW MHz':>8}{'fc kHz':>8}{'peak dB':>8}{'@100k':>8}{'@1M':>8}{'@10M':>8}{'min SB':>8}")
for r in rows: print(f"{r[0]:11}{r[1]:8.0f}{r[2]:8.3f}{r[3]:8.3f}{r[4]:8.1f}{r[5]:8.1f}{r[6]:8.1f}{r[7]:8.1f}")
