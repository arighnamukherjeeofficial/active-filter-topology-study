import re,sys,numpy as np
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
print(f"{'':11}{'n':>4}{'fc mean':>9}{'fc sd':>8}{'sd %':>6}{'fc min':>8}{'fc max':>8}{'gdc sd':>8}{'pk sd':>7}{'pk max':>7}{'g20k mean':>10}{'g20k sd':>8}")
for nm,fn in sys.argv[1:]:
    d=parse(fn); fc=d['fc']
    print(f"{nm:11}{len(fc):4d}{fc.mean()/1e3:9.3f}{fc.std(ddof=1)/1e3:8.3f}{fc.std(ddof=1)/fc.mean()*100:6.2f}{fc.min()/1e3:8.2f}{fc.max()/1e3:8.2f}"
          f"{d['gdc'].std(ddof=1):8.3f}{d['peak'].std(ddof=1):7.3f}{d['peak'].max():7.2f}{d['g20k'].mean():10.2f}{d['g20k'].std(ddof=1):8.2f}")
