import ascgen, ascgen2
from ascgen import CFG
def wrapper(oa): 
    return ('!.lib LTC.lib\\n'
     f'* {oa} from the LTspice library, powered from +/-15 V, wrapped to the 3-pin symbol (inn inp out)\\n'
     f'.subckt OA_{oa} inn inp out\\nXU inp inn vp vn out {oa}\\nVp vp 0 15\\nVn vn 0 -15\\n.ends OA_{oa}')
TOPOS=(('SallenKey',ascgen.sallen_key),('MFB',ascgen.mfb),('TowThomas',ascgen.tow_thomas))
files=[]
for oa in ('LT1128','LT1792'):
    # THD / harmonic test
    CFG.clear(); CFG.update(src='THD',sub=wrapper(oa),opval='OA_'+oa,opattr=(),suffix=f'  |  {oa}  |  THD test')
    CFG['dir']=['!.param R=10k','!.tran 0 12m 0 0.1u','!.options plotwinsize=0 numdgt=15 reltol=1e-5',
        '!.param AMP=1 FIN=1k','!.step param AMP list 0.5 1 2','!.step param FIN list 1k 5k',
        '!.save V(in) V(out) '+' '.join(f'V(c{k}) V(s{k})' for k in range(1,6))]
    L=ascgen2.fourier_block([f'{k}*FIN' if k>1 else 'FIN' for k in range(1,6)],['']*5)
    L+=['.meas TRAN THD_dB PARAM 20*log10(sqrt(h2*h2+h3*h3+h4*h4+h5*h5)/h1)',
        '.meas TRAN H2_dB PARAM 20*log10(h2/h1)','.meas TRAN H3_dB PARAM 20*log10(h3/h1)']
    CFG['extra']='!'+'\\n'.join(L)
    for nm,f in TOPOS:
        p=f'asc/Step5_{nm}_{oa}_THD.asc'; f().write(p); files.append(p)
    # Noise test
    CFG.clear(); CFG.update(src='AC',sub=wrapper(oa),opval='OA_'+oa,opattr=(),suffix=f'  |  {oa}  |  noise test',extra=None,
        cap=lambda v: '{'+v+'*10k/R}', rq=lambda v: '{'+v+'*R/10k}', tt_c='!.param C={1.592n*10k/R}')
    CFG['dir']=['!.param R=10k','!.step param R list 1k 10k 100k','!.noise V(out) V1 dec 100 1 10Meg',
        '!.meas NOISE en_1k FIND V(onoise) AT 1k','!.meas NOISE vn_audio INTEG V(onoise) FROM 20 TO 20k',
        '!.meas NOISE vn_total INTEG V(onoise) FROM 1 TO 10Meg','!.meas NOISE DR_dB PARAM 20*log10(10/sqrt(2)/vn_total)']
    for nm,f in TOPOS:
        p=f'asc/Step5_{nm}_{oa}_Noise.asc'; f().write(p); files.append(p)
print('\n'.join(files))
