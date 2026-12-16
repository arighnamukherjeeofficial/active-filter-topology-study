# Step-check files (1 V input step) for Tow-Thomas with LT1128 (no fix) and LT1792
import ascgen
from ascgen import CFG
from ascgen5 import wrapper
for oa in ('LT1128','LT1792'):
    CFG.clear(); CFG.update(src='THD',sub=wrapper(oa),opval='OA_'+oa,opattr=(),extra=None,
        suffix=f'  |  {oa}  |  oscillation check: 1 V input step at 0.1 ms, then it must settle')
    CFG['dir']=['!.param R=10k','!.tran 0 3m 0 10n','!.options plotwinsize=0',
     '!.meas TRAN pp_out PP V(out) FROM 2m TO 3m','!.meas TRAN pp_v2_1 PP V(v2_1) FROM 2m TO 3m',
     '!.meas TRAN pp_v3_1 PP V(v3_1) FROM 2m TO 3m','!.meas TRAN pp_v3_2 PP V(v3_2) FROM 2m TO 3m',
     '!.meas TRAN dc_out AVG V(out) FROM 2m TO 3m','!.meas TRAN peak_out MAX V(out) FROM 0.1m TO 2m']
    p=f'asc/Step5_TowThomas_{oa}_StepCheck.asc'; ascgen.tow_thomas().write(p)
    s=open(p,newline='').read().replace('SYMATTR Value SINE(0 {AMP} {FIN})','SYMATTR Value PULSE(0 1 0.1m 1u 1u 10)').replace('INPUT (sine)','INPUT (1 V step)')
    open(p,'w',newline='').write(s)
print('ok8')
