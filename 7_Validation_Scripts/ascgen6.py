import ascgen, ascgen2
from ascgen import CFG
from ascgen5 import wrapper
oa='LT1128'; CF='10p'
base=dict(sub=wrapper(oa),opval='OA_'+oa,opattr=(),tt_cf=CF)
# THD
CFG.clear(); CFG.update(base,src='THD',suffix=f'  |  {oa} + 10 pF across inverter feedback  |  THD test')
CFG['dir']=['!.param R=10k','!.tran 0 12m 0 0.1u','!.options plotwinsize=0 numdgt=15 reltol=1e-5',
    '!.param AMP=1 FIN=1k','!.step param AMP list 0.5 1 2','!.step param FIN list 1k 5k',
    '!.save V(in) V(out) '+' '.join(f'V(c{k}) V(s{k})' for k in range(1,6))]
L=ascgen2.fourier_block([f'{k}*FIN' if k>1 else 'FIN' for k in range(1,6)],['']*5)
L+=['.meas TRAN THD_dB PARAM 20*log10(sqrt(h2*h2+h3*h3+h4*h4+h5*h5)/h1)','.meas TRAN H2_dB PARAM 20*log10(h2/h1)','.meas TRAN H3_dB PARAM 20*log10(h3/h1)']
CFG['extra']='!'+'\\n'.join(L)
ascgen.tow_thomas().write('asc/Step5_TowThomas_LT1128fix_THD.asc')
# Noise (cap scales with R like the others)
CFG.clear(); CFG.update(base,src='AC',suffix=f'  |  {oa} + 10 pF across inverter feedback  |  noise test',extra=None,
    cap=lambda v: '{'+v+'*10k/R}', rq=lambda v: '{'+v+'*R/10k}', tt_c='!.param C={1.592n*10k/R}')
CFG['tt_cf']='{10p*10k/R}'
CFG['dir']=['!.param R=10k','!.step param R list 1k 10k 100k','!.noise V(out) V1 dec 100 1 10Meg',
    '!.meas NOISE en_1k FIND V(onoise) AT 1k','!.meas NOISE vn_audio INTEG V(onoise) FROM 20 TO 20k',
    '!.meas NOISE vn_total INTEG V(onoise) FROM 1 TO 10Meg','!.meas NOISE DR_dB PARAM 20*log10(10/sqrt(2)/vn_total)']
ascgen.tow_thomas().write('asc/Step5_TowThomas_LT1128fix_Noise.asc')
# Step check
CFG.clear(); CFG.update(base,src='THD',suffix=f'  |  {oa} + 10 pF across inverter feedback  |  step check',extra=None)
CFG['dir']=['!.param R=10k AMP=0 FIN=1k','!.tran 0 3m 0 10n','!.options plotwinsize=0',
 '!.meas TRAN pp_out PP V(out) FROM 2m TO 3m','!.meas TRAN pp_v2_1 PP V(v2_1) FROM 2m TO 3m',
 '!.meas TRAN pp_v3_1 PP V(v3_1) FROM 2m TO 3m','!.meas TRAN pp_v3_2 PP V(v3_2) FROM 2m TO 3m',
 '!.meas TRAN dc_out AVG V(out) FROM 2m TO 3m','!.meas TRAN peak_out MAX V(out) FROM 0.1m TO 2m']
p='asc/Step5_TowThomas_LT1128fix_StepCheck.asc'; ascgen.tow_thomas().write(p)
s=open(p,newline='').read().replace('SYMATTR Value SINE(0 {AMP} {FIN})','SYMATTR Value PULSE(0 1 0.1m 1u 1u 10)').replace('INPUT (sine)','INPUT (1 V step)'); open(p,'w',newline='').write(s)
print('ok')
