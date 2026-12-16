import ascgen
from ascgen import CFG
SUBN=('!.subckt FOPAMP_N inn inp out GB=1Meg AV=100k RO=50 EN=10n\\n'
 '* Input voltage noise: thermal noise of RN (10 nV/rtHz at 27 C), scaled by EN/10n\\n'
 'En ip inp x 0 {EN/10n}\\nRN x 0 6032.79\\n'
 'G1 0 n1 ip inn 1\\nR1 n1 0 {AV}\\nC1 n1 0 {1/(2*pi*GB)}\\nE1 n2 0 n1 0 1\\nRo n2 out {RO}\\n.ends FOPAMP_N')
CFG.update(src='AC',sub=SUBN,opval='FOPAMP_N',suffix='  |  noise test',extra=None,
  opattr=('SYMATTR SpiceLine GB={GBW} EN={ENOISE}','SYMATTR SpiceLine2 AV={AOL} RO={ROUT}'),
  cap=lambda v: '{'+v+'*10k/R}', rq=lambda v: '{'+v+'*R/10k}', tt_c='!.param C={1.592n*10k/R}')
CFG['dir']=['!.param R=10k GBW=1Meg AOL=100k ROUT=50 ENOISE=10n',
 '!.step param R list 1k 10k 100k','!.step param ENOISE list 0 10n',
 '!.noise V(out) V1 dec 100 1 10Meg',
 '!.meas NOISE en_1k FIND V(onoise) AT 1k',
 '!.meas NOISE vn_audio INTEG V(onoise) FROM 20 TO 20k',
 '!.meas NOISE vn_total INTEG V(onoise) FROM 1 TO 10Meg',
 '!.meas NOISE DR_dB PARAM 20*log10(4.5/sqrt(2)/vn_total)']
for fn,f in (('SallenKey',ascgen.sallen_key),('MFB',ascgen.mfb),('TowThomas',ascgen.tow_thomas)):
    f().write(f'asc/Step3_{fn}_Noise.asc')
print('ok')
