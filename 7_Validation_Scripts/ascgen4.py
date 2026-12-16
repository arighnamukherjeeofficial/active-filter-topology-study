import ascgen
from ascgen import CFG
CFG.update(suffix='  |  Monte Carlo: 1% resistors, 5% capacitors (uniform)')
CFG['dir']=['!.param R=10k AOL=1Meg ROUT=50 GBW=100Meg TR=0.01 TC=0.05',
 '!.step param run 1 200 1','!.ac dec 100 10 1Meg',
 '!.meas AC gdc FIND mag(V(out)) AT 10',
 '!.meas AC fc WHEN mag(V(out))=gdc*0.70711 FALL=1',
 '!.meas AC peak MAX mag(V(out))',
 '!.meas AC g20k FIND mag(V(out)) AT 20k']
def tolerize(fn):
    L=open(fn,newline='').read().split('\r\n'); kind=None
    for i,l in enumerate(L):
        if l.startswith('SYMBOL '): kind=l.split()[1]
        if l.startswith('SYMATTR Value ') and kind in ('res','cap'):
            v=l[len('SYMATTR Value '):].strip('{}')
            L[i]='SYMATTR Value {mc('+v+','+('TR' if kind=='res' else 'TC')+')}'
    open(fn,'w',newline='').write('\r\n'.join(L))
for fn,f in (('SallenKey',ascgen.sallen_key),('MFB',ascgen.mfb),('TowThomas',ascgen.tow_thomas)):
    p=f'asc/Step4_{fn}_MonteCarlo.asc'; f().write(p); tolerize(p)
print('ok')
