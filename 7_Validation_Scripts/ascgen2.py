import ascgen
from ascgen import CFG
SUBNL=('!.subckt FOPAMP_NL inn inp out GB=1Meg AV=100k RO=50 SR=0.3Meg VS=4.5\\n'
 '* Input stage: transconductance 1 A/V, saturating so the output slews at SR (V/s)\\n'
 'B1 0 n1 I={SR/(2*pi*GB)}*tanh((V(inp)-V(inn))*{2*pi*GB/SR})\\n'
 'R1 n1 0 {AV}\\nC1 n1 0 {1/(2*pi*GB)}\\n'
 '* Output limited to +/-VS, then output resistance RO\\n'
 'B2 n2 0 V=limit(V(n1),{-VS},{VS})\\nRo n2 out {RO}\\n.ends FOPAMP_NL')
COMMON=['!.param R=10k GBW=1Meg SRATE=0.3Meg AOL=100k ROUT=50 VSAT=4.5',
        '!.tran 0 12m 0 0.1u','!.options plotwinsize=0 numdgt=15 reltol=1e-5']
def fourier_block(freqs,names):
    L=['* Fourier analysis of V(out) over 2 ms to 12 ms (a whole number of periods)']
    for k,(fr,nm) in enumerate(zip(freqs,names),1):
        L+=[f'Bc{k} c{k} 0 V=V(out)*cos(2*pi*{{{fr}}}*time)',f'Bs{k} s{k} 0 V=V(out)*sin(2*pi*{{{fr}}}*time)']
    for k in range(1,len(freqs)+1):
        L+=[f'.meas TRAN ic{k} INTEG V(c{k}) FROM 2m TO 12m',f'.meas TRAN is{k} INTEG V(s{k}) FROM 2m TO 12m',
            f'.meas TRAN h{k} PARAM 200*sqrt(ic{k}*ic{k}+is{k}*is{k})']
    return L
def thd():
    CFG.update(src='THD',sub=SUBNL,opval='FOPAMP_NL',suffix='  |  THD test',
      opattr=('SYMATTR SpiceLine GB={GBW} SR={SRATE}','SYMATTR SpiceLine2 AV={AOL} RO={ROUT} VS={VSAT}'))
    CFG['dir']=COMMON+['!.param AMP=1 FIN=1k','!.step param AMP list 0.1 0.5 1 2','!.step param FIN list 1k 2k 5k',
        '!.save V(in) V(out) '+' '.join(f'V(c{k}) V(s{k})' for k in range(1,6))]
    L=fourier_block([f'{k}*FIN' if k>1 else 'FIN' for k in range(1,6)],None or ['']*5)
    L+=['.meas TRAN THD_dB PARAM 20*log10(sqrt(h2*h2+h3*h3+h4*h4+h5*h5)/h1)',
        '.meas TRAN H2_dB PARAM 20*log10(h2/h1)','.meas TRAN H3_dB PARAM 20*log10(h3/h1)']
    CFG['extra']='!'+'\\n'.join(L)
def imd():
    CFG.update(src='IMD',sub=SUBNL,opval='FOPAMP_NL',suffix='  |  two-tone IMD test',
      opattr=('SYMATTR SpiceLine GB={GBW} SR={SRATE}','SYMATTR SpiceLine2 AV={AOL} RO={ROUT} VS={VSAT}'))
    CFG['dir']=COMMON+['!.param AMP=1 FT=1k','!.step param AMP list 0.5 1 2','!.step param FT list 1k 5k',
        '!.save V(in) V(out) '+' '.join(f'V(c{k}) V(s{k})' for k in range(1,5))]
    L=fourier_block(['FT','FT+200','FT-200','FT+400'],['']*4)
    L+=['.meas TRAN IMD3_low_dBc PARAM 20*log10(h3/h1)','.meas TRAN IMD3_high_dBc PARAM 20*log10(h4/h1)']
    CFG['extra']='!'+'\\n'.join(L)
for mode,setup in (('THD',thd),('IMD',imd)):
    setup()
    for fn,f in (('SallenKey',ascgen.sallen_key),('MFB',ascgen.mfb),('TowThomas',ascgen.tow_thomas)):
        f().write(f'asc/Step2_{fn}_{mode}.asc')
print('ok')
