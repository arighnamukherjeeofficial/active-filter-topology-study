"""Statistics of Monte Carlo LTspice logs.
Usage: python mcstats.py ../4_MonteCarlo/logs/*.log
Prints mean / standard deviation of fc (with 95 % confidence interval), DC-gain, peaking and 20 kHz gain spread."""
import re, sys, os, numpy as np
from scipy.stats import chi2
def parse(fn):
    txt=open(fn,encoding='utf-8',errors='replace').read(); out={}
    for blk in re.split(r'\nMeasurement: ',txt)[1:]:
        name=blk.split('\n',1)[0].strip(); vals=[]
        for line in blk.split('\n')[2:]:
            p=line.split('\t')
            if len(p)<2 or not p[0].strip().isdigit(): break
            v=p[1].strip(); m=re.match(r'\(([-\d.e+]+)dB',v)
            vals.append(float(m.group(1)) if m else float(v))
        out[name]=np.array(vals)
    return out
if len(sys.argv)<2: sys.exit(__doc__)
for fn in sys.argv[1:]:
    d=parse(fn); fc=d['fc']; n=len(fc); sd=fc.std(ddof=1)
    lo,hi=sd*np.sqrt((n-1)/chi2.ppf(0.975,n-1)),sd*np.sqrt((n-1)/chi2.ppf(0.025,n-1))
    print(f"{os.path.basename(fn)}  (n={n})")
    print(f"  fc mean {fc.mean():.1f} Hz (95% CI +/-{1.96*sd/np.sqrt(n):.0f} Hz)   sd {sd:.1f} Hz = {sd/fc.mean()*100:.2f}%  [95% CI {lo:.0f}-{hi:.0f} Hz]")
    print(f"  fc min/max {fc.min():.0f} / {fc.max():.0f} Hz   DC-gain sd {d['gdc'].std(ddof=1):.3f} dB   peak sd {d['peak'].std(ddof=1):.3f} dB   g20k {d['g20k'].mean():.2f} +/- {d['g20k'].std(ddof=1):.2f} dB")
