# Generates LTspice .asc schematics. Pin geometry taken from LTspice's own res.asy, cap.asy, voltage.asy, OpAmps/opamp.asy
class Sch:
    def __init__(s): s.wires=[]; s.flags=[]; s.syms=[]; s.texts=[]; s.n={'R':0,'C':0,'U':0,'V':0}
    def W(s,*pts):
        for a,b in zip(pts,pts[1:]):
            if a!=b: s.wires.append((a,b))
    def F(s,p,name): s.flags.append((p,name))
    def sym(s,kind,x,y,rot,pref,val,extra=()):
        s.n[pref]+=1; name=f'{pref}{s.n[pref]}'; s.syms.append((kind,x,y,rot,name,val,extra)); return name
    # horizontal resistor/cap between left point L and right point (L.x+80 / +64)
    def Rh(s,L,val):  # res R90 pins (X-96,Y+16),(X-16,Y+16)
        x,y=L; s.sym('res',x+96,y-16,'R90','R',val); return (x+80,y)
    def Rv(s,B,val):  # res R0 bottom pin (X+16,Y+96) at B; returns top
        x,y=B; s.sym('res',x-16,y-96,'R0','R',val); return (x,y-80)
    def Ch(s,L,val):  # cap R90 pins (X-64,Y+16),(X,Y+16)
        x,y=L; s.sym('cap',x+64,y-16,'R90','C',val); return (x+64,y)
    def Cv(s,T,val):  # cap R0 top pin (X+16,Y) at T; returns bottom
        x,y=T; s.sym('cap',x-16,y,'R0','C',val); return (x,y+64)
    def opamp(s,ox,oy):  # returns (inv, noninv, out) pin coords
        s.sym('OpAmps\\\\opamp',ox,oy,'R0','U',CFG['opval'],CFG['opattr'])
        return (ox-32,oy+48),(ox-32,oy+80),(ox+32,oy+64)
    def gnd_ninv(s,ox,oy):
        s.W((ox-32,oy+80),(ox-48,oy+80),(ox-48,oy+112)); s.F((ox-48,oy+112),'0')
    def source(s,x,y):  # voltage R0 at (x,y): + (x,y+16) - (x,y+96)
        if CFG['src']=='AC':
            s.sym('voltage',x,y,'R0','V','0',('SYMATTR Value2 AC 1 0',)); s.F((x,y+96),'0')
        elif CFG['src']=='THD':
            s.sym('voltage',x,y,'R0','V','SINE(0 {AMP} {FIN})'); s.F((x,y+96),'0')
        else:  # two tones in series
            s.sym('voltage',x,y,'R0','V','SINE(0 {AMP/2} {FT})')
            s.sym('voltage',x,y+80,'R0','V','SINE(0 {AMP/2} {FT+200})'); s.F((x,y+176),'0')
        s.F((x,y+16),'in')
    def T(s,x,y,text): s.texts.append((x,y,text))
    def write(s,fn):
        L=['Version 4','SHEET 1 2400 1000']
        L+=[f'WIRE {a[0]} {a[1]} {b[0]} {b[1]}' for a,b in s.wires]
        L+=[f'FLAG {p[0]} {p[1]} {n}' for p,n in s.flags]
        for kind,x,y,rot,name,val,extra in s.syms:
            L.append(f'SYMBOL {kind} {x} {y} {rot}')
            if kind in('res','cap') and rot=='R90': L+=['WINDOW 0 0 56 VBottom 2','WINDOW 3 32 56 VTop 2'] if kind=='res' else ['WINDOW 0 0 32 VBottom 2','WINDOW 3 32 32 VTop 2']
            L.append(f'SYMATTR InstName {name}')
            if val: L.append(f'SYMATTR Value {val}')
            L+=list(extra)
        L+=[f'TEXT {x} {y} Left 2 {t}' for x,y,t in s.texts]
        open(fn,'w',newline='').write('\r\n'.join(L)+'\r\n')

SUB=('!.subckt FOPAMP inn inp out GB=10Meg AV=1Meg RO=50\\n'
     '* single-pole op-amp: DC gain AV, unity-gain frequency GB, output resistance RO\\n'
     'G1 0 n1 inp inn 1\\nR1 n1 0 {AV}\\nC1 n1 0 {1/(2*pi*GB)}\\nE1 n2 0 n1 0 1\\nRo n2 out {RO}\\n.ends FOPAMP')
DIR=['!.param R=10k AOL=1Meg ROUT=50 GBW=100Meg','!.ac dec 200 10 10Meg',
     '!.step param GBW list 100k 300k 1Meg 3Meg 10Meg 100Meg',
     '!.meas AC fc WHEN mag(V(out))=0.70711 FALL=1','!.meas AC peak MAX mag(V(out))',
     '!.meas AC g100k FIND mag(V(out)) AT 100k','!.meas AC g1M FIND mag(V(out)) AT 1Meg',
     '!.meas AC g10M FIND mag(V(out)) AT 10Meg','!.meas AC sbmin MIN mag(V(out)) FROM 20k TO 10Meg']
CAP=lambda v: CFG['cap'](v) if CFG.get('cap') else v
RQV=lambda v: CFG['rq'](v) if CFG.get('rq') else v
CFG={'opval':'FOPAMP','opattr':('SYMATTR SpiceLine GB={GBW}','SYMATTR SpiceLine2 AV={AOL} RO={ROUT}'),'src':'AC','dir':None,'sub':None,'extra':None}
def directives(s,x,y,title):
    s.T(x,y-48,';'+title+CFG.get('suffix',''))
    D=CFG['dir'] or DIR
    for i,d in enumerate(D): s.T(x,y+i*32,d)
    s.T(x+760,y,CFG['sub'] or SUB)
    if CFG['extra']: s.T(x+760,y+300,CFG['extra'])

def sallen_key():
    s=Sch(); s.source(0,96)
    vals=[('1.723n','1.470n'),('4.159n','0.609n')]; ox,oy=400,0
    s.F((ox-208,oy+80),'in')
    for i,(cf,cg) in enumerate(vals):
        inv,ninv,out=s.opamp(ox,oy)
        Pin=(ox-208,oy+80); Pa=s.Rh(Pin,'{R}'); Pb=s.Rh(Pa,'{R}')   # Pa=(ox-128), Pb=(ox-48)
        s.W(Pb,ninv)                                     # node b -> in+
        s.F(s.Cv(Pb,CAP(cg)),'0')                       # C_ground
        top=(Pa[0],Pa[1]-64); s.Cv(top,CAP(cf))               # C_feedback from node a up to out
        Pout=(ox+64,oy+64)
        s.W(top,(ox-48,oy+16)); s.W((ox-48,oy+16),(ox+64,oy+16),Pout); s.W(out,Pout)
        s.W(inv,(ox-48,oy+48),(ox-48,oy+16))             # unity-gain follower feedback
        if i==0: s.W(Pout,(ox+96,oy+64),(ox+96,oy+80))   # to next stage input
        ox+=304
    s.F(Pout,'out'); directives(s,0,300,'Sallen-Key 4th-order Butterworth LPF, fc = 10 kHz, unity gain'); return s

def mfb():
    s=Sch(); s.source(0,96)
    vals=[('2.584n','0.980n'),('6.238n','0.406n')]; ox,oy=400,0
    s.F((ox-208,oy+48),'in')
    for i,(cg,cf) in enumerate(vals):
        inv,ninv,out=s.opamp(ox,oy); s.gnd_ninv(ox,oy)
        Pin=(ox-208,oy+48); Pa=s.Rh(Pin,'{R}'); Pn=s.Rh(Pa,'{R}')   # Pa=(ox-128), Pn=(ox-48)
        s.W(Pn,inv)
        s.F(s.Cv(Pa,CAP(cg)),'0')                       # C_ground at node a
        Cb=(Pn[0],Pn[1]-64); s.Cv(Cb,CAP(cf))                 # C_feedback n -> out
        Pout=(ox+64,oy+64)
        s.W(Cb,(ox+64,oy-16)); s.W((ox+64,oy-16),Pout); s.W(out,Pout)
        Rt=s.Rv(Pa,'{R}')                                # R2 from node a to out
        s.W(Rt,(Pa[0],oy-64),(ox+64,oy-64),(ox+64,oy-16))
        if i==0: s.W(Pout,(ox+96,oy+64),(ox+96,oy+48))   # to next stage input
        ox+=304
    s.F(Pout,'out'); directives(s,0,300,'MFB 4th-order Butterworth LPF, fc = 10 kHz, gain +1 (two inverting stages)'); return s

def inverting_block(s,ox,oy,feedback):
    """Inverting op-amp. Input resistor from (ox-128,oy+48). feedback: list of ('R'|'C',value), one per row above."""
    inv,ninv,out=s.opamp(ox,oy); s.gnd_ninv(ox,oy)
    Pn=(ox-64,oy+48); Pout=(ox+64,oy+64)
    s.W(Pn,(ox-48,oy+48),inv); s.W(out,Pout)
    prevn,prevo=Pn,Pout
    for k,(typ,val) in enumerate(feedback):
        y=oy-16-64*k; J=(ox-64,y); K=(ox+64,y)
        s.W(prevn,J); s.W(prevo,K)
        if typ=='C': e=s.Ch(J,val); s.W(e,K)
        else: e=s.Rh(J,val); s.W(e,K)
        prevn,prevo=J,K
    return Pn,Pout,prevn

def tow_thomas():
    s=Sch(); s.source(0,96)
    RQs=['5.41k','13.07k']; ox,oy=400,160; src='in'
    for st,RQ in enumerate(RQs,1):
        # A: lossy integrator (Cq || RQ), inputs from src and v3
        Pn,PoA,Jtop=inverting_block(s,ox,oy,[('C','{C}'),('R',RQV(RQ))])
        Rin_end=s.Rh((ox-144,oy+48),'{R}'); s.W(Rin_end,Pn) if Rin_end!=Pn else None
        s.F((ox-144,oy+48),src)
        J3=(ox-64,oy-208); s.W(Jtop,J3); e=s.Rh((J3[0]-80,J3[1]),'{R}'); s.F((J3[0]-80,J3[1]),f'v3_{st}')
        # B: integrator
        oxB=ox+256; PnB,PoB,_=inverting_block(s,oxB,oy,[('C','{C}')])
        s.W(PoA,(ox+96,oy+64),(ox+96,oy+48),(oxB-144,oy+48)); e=s.Rh((oxB-144,oy+48),'{R}'); s.W(e,PnB)
        # C: inverter
        oxC=oxB+256; PnC,PoC,_=inverting_block(s,oxC,oy,[('R','{R}')]+([('C',CFG['tt_cf'])] if CFG.get('tt_cf') else []))
        s.W(PoB,(oxB+96,oy+64),(oxB+96,oy+48),(oxC-144,oy+48)); e=s.Rh((oxC-144,oy+48),'{R}'); s.W(e,PnC)
        s.F(PoC,f'v3_{st}')
        src='out' if st==2 else f'v2_{st}'; s.F(PoB,src)
        ox=oxC+400
    directives(s,0,420,'Tow-Thomas 4th-order Butterworth LPF, fc = 10 kHz, unity gain (6 op-amps)')
    s.T(0,420+len(CFG['dir'] or DIR)*32,CFG.get('tt_c','!.param C=1.592n')); return s

if __name__=='__main__':
  for fn,f in (('Step1_SallenKey_AC.asc',sallen_key),('Step1_MFB_AC.asc',mfb),('Step1_TowThomas_AC.asc',tow_thomas)):
    f().write('asc/'+fn)
  print('written')
