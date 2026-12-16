import numpy as np
from mna import opamp
R=10e3
# Sallen-Key unity gain, equal R: stage values (C_feedback, C_ground)
SK=[(1.723e-9,1.470e-9),(4.159e-9,0.609e-9)]
# MFB all R equal: (C_ground, C_feedback)
MFB=[(2.584e-9,0.980e-9),(6.238e-9,0.406e-9)]
# Tow-Thomas: C, RQ per stage
TT_C=1.592e-9; TT_RQ=[5.41e3,13.07e3]

def sallen_key(GBW):
    e=[('V','in','0',1.0)]; src='in'
    for i,(cf,cg) in enumerate(SK,1):
        a,b,o=f'a{i}',f'b{i}',('out' if i==2 else f'o{i}')
        e+=[('R',src,a,R),('R',a,b,R),('C',a,o,cf),('C',b,'0',cg)]+opamp(f'U{i}',b,o,o,GBW)
        src=o
    return e
def mfb(GBW):
    e=[('V','in','0',1.0)]; src='in'
    for i,(cg,cf) in enumerate(MFB,1):
        a,n,o=f'a{i}',f'n{i}',('out' if i==2 else f'o{i}')
        e+=[('R',src,a,R),('R',a,n,R),('R',a,o,R),('C',a,'0',cg),('C',n,o,cf)]+opamp(f'U{i}','0',n,o,GBW)
        src=o
    return e
def tow_thomas(GBW):
    e=[('V','in','0',1.0)]; src='in'
    for i,RQ in enumerate(TT_RQ,1):
        n1,v1,n2,v2,n3,v3=[f'{x}{i}' for x in ('n1','v1','n2','v2','n3','v3')]
        if i==2: v2='out'
        e+=[('R',src,n1,R),('C',n1,v1,TT_C),('R',n1,v1,RQ),('R',v3,n1,R),
            ('R',v1,n2,R),('C',n2,v2,TT_C),('R',v2,n3,R),('R',n3,v3,R)]
        e+=opamp(f'A{i}','0',n1,v1,GBW)+opamp(f'B{i}','0',n2,v2,GBW)+opamp(f'C{i}','0',n3,v3,GBW)
        src=v2
    return e
