import ascgen
from ascgen import CFG
from ascgen5 import wrapper
for oa,cfs in (('LT1128','1f 2p 5p 10p 22p'),('LT1792','1f 2p 5p 10p 22p')):
    CFG.clear(); CFG.update(src='AC',sub=wrapper(oa),opval='OA_'+oa,opattr=(),tt_cf='{CF}',inj=True,
        suffix=f'  |  {oa}  |  loop gain of the stage-1 inverter (U3), Middlebrook voltage injection')
    CFG['dir']=['!.param R=10k CF=1f',f'!.step param CF list {cfs}','!.ac dec 400 1k 200Meg',
      '!.meas AC f_cross WHEN mag(V(a_inj)/V(v3_1))=1 FALL=1',
      '!.meas AC PM_deg FIND V(a_inj)/V(v3_1) AT f_cross']
    CFG['extra']='!* Injection source between U3 output (a_inj) and the rest of the loop (v3_1).\\n* Loop gain T = -V(a_inj)/V(v3_1).  The phase printed for PM_deg IS the phase margin.\\nVinj v3_1 a_inj 0 AC 1'
    p=f'asc/Step5_TowThomas_{oa}_LoopGain.asc'; ascgen.tow_thomas().write(p)
    s=open(p,newline='').read().replace('SYMATTR Value2 AC 1 0\r\n',''); open(p,'w',newline='').write(s)
print('ok7')
