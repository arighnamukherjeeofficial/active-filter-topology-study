# Generates LTspice .asc schematics (layout v2: spacious, boxed, labelled).
# Pin geometry taken from LTspice's own res.asy, cap.asy, voltage.asy, OpAmps/opamp.asy.
# Circuits, values, instance names and net labels are identical to layout v1; only placement changes.
CH=11      # approx. width of one character of size-2 text, in schematic units
LH=29      # approx. line height of multi-line size-2 text
class Sch:
    def __init__(s): s.wires=[]; s.flags=[]; s.syms=[]; s.texts=[]; s.rects=[]; s.n={'R':0,'C':0,'U':0,'V':0}
    def W(s,*pts):
        for a,b in zip(pts,pts[1:]):
            if a!=b: s.wires.append((a,b))
    def F(s,p,name): s.flags.append((p,name))
    def sym(s,kind,x,y,rot,pref,val,extra=(),win=()):
        s.n[pref]+=1; name=f'{pref}{s.n[pref]}'; s.syms.append((kind,x,y,rot,name,val,extra,win)); return name
    # horizontal R / C from left point L (length 80 / 64); labels: name above, value below
    def Rh(s,L,val):
        x,y=L; s.sym('res',x+96,y-16,'R90','R',val,win=('WINDOW 0 0 56 VBottom 2','WINDOW 3 32 56 VTop 2')); return (x+80,y)
    def Ch(s,L,val):
        x,y=L; s.sym('cap',x+64,y-16,'R90','C',val,win=('WINDOW 0 0 32 VBottom 2','WINDOW 3 32 32 VTop 2')); return (x+64,y)
    # vertical R (bottom pin at B) / C (top pin at T); side='R' or 'L' for labels
    def Rv(s,B,val,side='R'):
        x,y=B; w=() if side=='R' else ('WINDOW 0 -4 40 Right 2','WINDOW 3 -4 76 Right 2')
        s.sym('res',x-16,y-96,'R0','R',val,win=w); return (x,y-80)
    def Cv(s,T,val,side='R'):
        x,y=T; w=() if side=='R' else ('WINDOW 0 -8 8 Right 2','WINDOW 3 -8 56 Right 2')
        s.sym('cap',x-16,y,'R0','C',val,win=w); return (x,y+64)
    def opamp(s,ox,oy):  # returns (inv, noninv, out) pin coords
        s.sym('OpAmps\\\\opamp',ox,oy,'R0','U',CFG['opval'],CFG['opattr'])
        return (ox-32,oy+48),(ox-32,oy+80),(ox+32,oy+64)
    def gnd_ninv(s,ox,oy):
        s.W((ox-32,oy+80),(ox-48,oy+80),(ox-48,oy+112)); s.F((ox-48,oy+112),'0')
    def source(s,x,y):  # voltage R0 at (x,y): + (x,y+16) - (x,y+96); returns bottom y of the source block
        if CFG['src']=='AC':
            s.sym('voltage',x,y,'R0','V','0',('SYMATTR Value2 AC 1 0',)); s.F((x,y+96),'0'); bot=y+96; desc='AC 1 V'
        elif CFG['src']=='THD':
            s.sym('voltage',x,y,'R0','V','SINE(0 {AMP} {FIN})'); s.F((x,y+96),'0'); bot=y+96; desc='sine'
        else:  # two tones in series
            s.sym('voltage',x,y,'R0','V','SINE(0 {AMP/2} {FT})')
            s.sym('voltage',x,y+80,'R0','V','SINE(0 {AMP/2} {FT+200})'); s.F((x,y+176),'0'); bot=y+176; desc='two tones'
        s.F((x,y+16),'in')
        s.box(x-80,y-96,x+256,bot+64,f'INPUT ({desc})')
    def T(s,x,y,text,size=2): s.texts.append((x,y,text,size))
    def box(s,x1,y1,x2,y2,title=None):
        s.rects.append((x1,y1,x2,y2))
        if title: s.T(x1+16,y1+24,';'+title)
    def text_box(s,x,y,text,title):
        """Directive/comment text inside a titled box; returns (right, bottom)."""
        lines=text[1:].split('\\n') if text else []
        w=max(len(l) for l in lines)*CH+48; h=len(lines)*LH+88
        s.box(x,y,x+w,y+h,title); s.T(x+16,y+64,text)
        return x+w,y+h
    def lines_box(s,x,y,lines,title):
        w=max(len(l) for l in lines)*CH+48; h=len(lines)*32+72
        s.box(x,y,x+w,y+h,title)
        for i,l in enumerate(lines): s.T(x+16,y+64+32*i,l)
        return x+w,y+h
    def write(s,fn):
        L=['Version 4','SHEET 1 3200 1800']
        L+=[f'WIRE {a[0]} {a[1]} {b[0]} {b[1]}' for a,b in s.wires]
        L+=[f'FLAG {p[0]} {p[1]} {n}' for p,n in s.flags]
        for kind,x,y,rot,name,val,extra,win in s.syms:
            L.append(f'SYMBOL {kind} {x} {y} {rot}'); L+=list(win)
            L.append(f'SYMATTR InstName {name}')
            if val: L.append(f'SYMATTR Value {val}')
            L+=list(extra)
        L+=[f'RECTANGLE Normal {x1} {y1} {x2} {y2}' for x1,y1,x2,y2 in s.rects]
        L+=[f'TEXT {x} {y} Left {sz} {t}' for x,y,t,sz in s.texts]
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

def directives(s,y,title,extra_lines=()):
    """Title on top of the sheet; simulation commands, op-amp model and extra blocks in boxes below the circuit."""
    s.T(16,-400 if s.top is None else s.top-96,';'+title+CFG.get('suffix',''),3)
    D=list(CFG['dir'] or DIR)+list(extra_lines)
    r,b1=s.lines_box(16,y,D,'SIMULATION COMMANDS')
    sub=CFG['sub'] or SUB
    r2,b2=s.text_box(r+64,y,sub,'OP-AMP MODEL')
    if CFG['extra']: s.text_box(r2+64,y,CFG['extra'],'MEASUREMENT BLOCK')

# ---------------------------------------------------------------- Sallen-Key
def sallen_key():
    s=Sch(); s.top=-288; s.source(96,64)
    vals=[('1.723n','1.470n'),('4.159n','0.609n')]; Qs=['0.541','1.307']; ox,oy=800,0
    s.F((ox-384,oy+80),'in')
    for i,(cf,cg) in enumerate(vals):
        inv,ninv,out=s.opamp(ox,oy)
        Pin=(ox-384,oy+80)
        s.W(Pin,(ox-320,oy+80)); e=s.Rh((ox-320,oy+80),'{R}'); A=(ox-208,oy+80); s.W(e,A)                 # R(in-a)
        s.W(A,(ox-176,oy+80)); e=s.Rh((ox-176,oy+80),'{R}'); B=(ox-64,oy+80); s.W(e,B); s.W(B,ninv)        # R(a-b)
        s.W(B,(ox-64,oy+112)); bot=s.Cv((ox-64,oy+112),CAP(cg)); s.W(bot,(ox-64,oy+208)); s.F((ox-64,oy+208),'0')   # C_ground
        s.W(A,(ox-208,oy-32)); s.Cv((ox-208,oy-96),CAP(cf),side='L')                                         # C_feedback a->out
        Pout=(ox+96,oy+64); J=(ox+64,oy+64)
        s.W((ox-208,oy-96),(ox-208,oy-128),(ox+96,oy-128),Pout)
        s.W(out,J,Pout); s.W(inv,(ox-48,oy+48),(ox-48,oy+0),(ox+64,oy+0),J)                                # follower
        s.box(ox-416,oy-224,ox+144,oy+272,f'STAGE {i+1}  (Q = {Qs[i]}, unity-gain Sallen-Key)')
        if i==0: s.W(Pout,(ox+176,oy+64),(ox+176,oy+80),(ox+192,oy+80))
        ox+=576
    s.F(Pout,'out')
    directives(s,416,'Sallen-Key 4th-order Butterworth LPF, fc = 10 kHz, unity gain'); return s

# ---------------------------------------------------------------- MFB
def mfb():
    s=Sch(); s.top=-320; s.source(96,32)
    vals=[('2.584n','0.980n'),('6.238n','0.406n')]; Qs=['0.541','1.307']; ox,oy=800,0
    s.F((ox-384,oy+48),'in')
    for i,(cg,cf) in enumerate(vals):
        inv,ninv,out=s.opamp(ox,oy); s.gnd_ninv(ox,oy)
        Pin=(ox-384,oy+48)
        s.W(Pin,(ox-320,oy+48)); e=s.Rh((ox-320,oy+48),'{R}'); A=(ox-208,oy+48); s.W(e,A)                  # R(in-a)
        s.W(A,(ox-176,oy+48)); e=s.Rh((ox-176,oy+48),'{R}'); N=(ox-64,oy+48); s.W(e,N); s.W(N,inv)         # R(a-n)
        s.W(A,(ox-208,oy+112)); bot=s.Cv((ox-208,oy+112),CAP(cg),side='L'); s.W(bot,(ox-208,oy+208)); s.F((ox-208,oy+208),'0')  # C_ground
        s.W(N,(ox-64,oy-16)); s.Cv((ox-64,oy-80),CAP(cf))                                                  # C_feedback n->out
        Xo=ox+160; Pout=(Xo,oy+64)
        s.W((ox-64,oy-80),(ox-64,oy-112),(Xo,oy-112))
        s.W(A,(ox-208,oy-16)); s.Rv((ox-208,oy-16),'{R}',side='L')                                         # R(a-out)
        s.W((ox-208,oy-96),(ox-208,oy-176),(Xo,oy-176),(Xo,oy-112),Pout); s.W(out,Pout)
        s.box(ox-416,oy-256,ox+208,oy+256,f'STAGE {i+1}  (Q = {Qs[i]}, inverting MFB)')
        if i==0: s.W(Pout,(ox+224,oy+64),(ox+224,oy+48),(ox+256,oy+48))
        ox+=640
    s.F(Pout,'out')
    directives(s,416,'MFB 4th-order Butterworth LPF, fc = 10 kHz, gain +1 (two inverting stages)'); return s

# ---------------------------------------------------------------- Tow-Thomas
def inverting_block(s,ox,oy,feedback,inj=False):
    """Inverting op-amp; input point Pi=(ox-256,oy+48) (resistor added by caller); feedback rows above, 96 apart."""
    inv,ninv,out=s.opamp(ox,oy); s.gnd_ninv(ox,oy)
    Pn=(ox-64,oy+48); Pout=(ox+160,oy+64)
    s.W(Pn,inv)
    if inj: s.F(out,'a_inj')            # loop broken here for the Middlebrook injection source
    else: s.W(out,Pout)
    prevn,prevo=Pn,Pout
    for k,(typ,val) in enumerate(feedback):
        y=oy-32-96*k; J=(ox-64,y); K=(ox+160,y)
        s.W(prevn,J); s.W(prevo,K)
        if typ=='C': s.W(J,(ox+16,y)); e=s.Ch((ox+16,y),val); s.W(e,K)
        else: s.W(J,(ox+8,y)); e=s.Rh((ox+8,y),val); s.W(e,K)
        prevn,prevo=J,K
    return Pn,Pout,prevn
def input_r(s,ox,oy,Pn):
    Pi=(ox-320,oy+48); s.W(Pi,(ox-224,oy+48)); e=s.Rh((ox-224,oy+48),'{R}'); s.W(e,Pn); return Pi

def tow_thomas():
    s=Sch(); s.top=-80; s.source(96,384)
    RQs=['5.41k','13.07k']; Qs=['0.541','1.307']; ox,oy=800,320; src='in'
    for st,RQ in enumerate(RQs,1):
        Pn,PoA,Jtop=inverting_block(s,ox,oy,[('C','{C}'),('R',RQV(RQ))])            # A: lossy integrator
        Pi=input_r(s,ox,oy,Pn); s.F(Pi,src)
        J3=(ox-64,oy-224); s.W(Jtop,J3); s.W((ox-320,oy-224),(ox-224,oy-224))
        e=s.Rh((ox-224,oy-224),'{R}'); s.W(e,J3); s.F((ox-320,oy-224),f'v3_{st}')    # feedback from inverter
        oxB=ox+512; PnB,PoB,_=inverting_block(s,oxB,oy,[('C','{C}')])               # B: integrator
        s.W(PoA,(ox+176,oy+64),(ox+176,oy+48),(oxB-320,oy+48)); input_r(s,oxB,oy,PnB)
        oxC=oxB+512
        PnC,PoC,_=inverting_block(s,oxC,oy,[('R','{R}')]+([('C',CFG['tt_cf'])] if CFG.get('tt_cf') else []),
                                  inj=(st==1 and CFG.get('inj',False)))              # C: inverter
        s.W(PoB,(oxB+176,oy+64),(oxB+176,oy+48),(oxC-320,oy+48)); input_r(s,oxC,oy,PnC)
        s.F(PoC,f'v3_{st}')
        src='out' if st==2 else f'v2_{st}'; s.F(PoB,src)
        s.box(ox-368,oy-336,oxC+240,oy+192,f'STAGE {st}  (Q = {Qs[st-1]}):  lossy integrator  ->  integrator  ->  inverter')
        ox=oxC+640
    directives(s,624,'Tow-Thomas 4th-order Butterworth LPF, fc = 10 kHz, unity gain (6 op-amps)',
               extra_lines=[CFG.get('tt_c','!.param C=1.592n')]); return s

if __name__=='__main__':
  for fn,f in (('Step1_SallenKey_AC.asc',sallen_key),('Step1_MFB_AC.asc',mfb),('Step1_TowThomas_AC.asc',tow_thomas)):
    f().write('asc/'+fn)
  print('written')
