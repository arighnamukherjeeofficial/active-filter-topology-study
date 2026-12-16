"""Collects every validated LTspice result of the filter study into results_all.csv (long format)."""
import re, csv, glob, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS={os.path.basename(f)[:-4]:f for f in glob.glob(ROOT+'/**/*.log',recursive=True)}
def parse(fn):
    txt=open(fn,encoding='utf-8',errors='replace').read(); out={}
    for blk in re.split(r'\nMeasurement: ',txt)[1:]:
        name=blk.split('\n',1)[0].strip(); vals=[]
        for line in blk.split('\n')[2:]:
            p=line.split('\t')
            if len(p)<2 or not p[0].strip().isdigit(): break
            v=p[1].strip(); m=re.match(r'\(([-\d.e+]+)dB',v)
            vals.append(float(m.group(1)) if m else float(v))
        out[name]=vals
    return out
def find(pat): return LOGS[pat.replace('.net','')]
rows=[]
def add(step,test,topo,opamp,cond,param,value,unit): rows.append(dict(step=step,test=test,topology=topo,opamp=opamp,condition=cond,parameter=param,value=value,unit=unit))
TOP={'SallenKey':'Sallen-Key','MFB':'MFB','TowThomas':'Tow-Thomas'}
# ---- Step 1: AC, GBW sweep (values transcribed from the LTspice simulation output) ----
gbw=[100e3,300e3,1e6,3e6,10e6,100e6]
S1={'Sallen-Key':dict(fc=[9653.77,9949.42,9996.81,10001.28,10001.71,10001.73],peak=[0.8422,0.2501,0.05675,0.01442,0.003506,0.000566],
        g100k=[-87.231,-82.188,-80.543,-80.166,-80.047,-80.003],g10M=[-92.258,-92.265,-92.344,-92.996,-98.186,-132.133]),
    'MFB':dict(fc=[8908.89,9660.03,9905.35,9969.74,9992.24,10000.83],peak=[0.4313,0.1663,0.04138,0.01068,0.002532,0.000343],
        g100k=[-87.879,-82.101,-80.484,-80.141,-80.038,-80.000],g10M=[-216.243,-216.155,-215.905,-215.655,-218.047,-233.949]),
    'Tow-Thomas':dict(fc=[10430.58,10584.48,10240.26,10083.99,10023.29,9999.69],peak=[5.7128,1.3447,0.27144,0.06335,0.01234,0.000103],
        g100k=[-93.497,-82.987,-80.540,-80.145,-80.046,-80.013],g10M=[-184.403,-184.279,-183.957,-183.929,-190.020,-226.103])}
for t,d in S1.items():
    for i,g in enumerate(gbw):
        c=f'GBW={g:g}'
        add(1,'AC',t,'ideal single-pole',c,'fc',d['fc'][i],'Hz'); add(1,'AC',t,'ideal single-pole',c,'peak',d['peak'][i],'dB')
        add(1,'AC',t,'ideal single-pole',c,'gain_100k',d['g100k'][i],'dB'); add(1,'AC',t,'ideal single-pole',c,'gain_10M',d['g10M'][i],'dB')
# ---- Step 2: THD and IMD (slew-limited model, GBW 1 MHz, SR 0.3 V/us) ----
for key,t in TOP.items():
    d=parse(find(f'Step2_{key}_THD.net'))
    k=0
    for F in (1000,2000,5000):
        for A in (0.1,0.5,1,2):
            c=f'F={F} A={A}'
            for p in ('thd_db','h2_db','h3_db'): add(2,'THD',t,'FOPAMP_NL',c,p.upper().replace('_DB','_dB'),d[p][k],'dB')
            add(2,'THD',t,'FOPAMP_NL',c,'H1',d['h1'][k],'V'); k+=1
    d=parse(find(f'Step2_{key}_IMD.net')); k=0
    for F in (1000,5000):
        for A in (0.5,1,2):
            c=f'FT={F} A={A}'
            add(2,'IMD',t,'FOPAMP_NL',c,'IMD3_low_dBc',d['imd3_low_dbc'][k],'dBc'); add(2,'IMD',t,'FOPAMP_NL',c,'IMD3_high_dBc',d['imd3_high_dbc'][k],'dBc'); k+=1
# ---- Step 3: noise (transcribed from the LTspice simulation output), steps: EN=0 R=1k,10k,100k then EN=10n ----
S3={'Sallen-Key':([8.25594,26.1075,82.5591,16.9077,29.9885,83.8672],[1.65809,5.23834,16.5635,4.97735,7.03032,17.2143],[3.14921,6.36942,18.5023,12.9150,14.4270,22.6073]),
    'MFB':([14.2641,45.1066,142.640,32.1855,53.5447,145.528],[2.60660,8.24185,26.0627,7.07229,10.5427,26.8791],[3.83403,9.40416,28.6525,13.9651,16.7240,31.8341]),
    'Tow-Thomas':([15.6341,49.4345,156.324,61.0211,76.9562,167.080],[1.97282,6.21606,19.6498,7.94555,9.87270,21.0928],[3.27017,6.86088,20.1781,14.3513,15.8467,24.7422])}
for t,(en,au,tot) in S3.items():
    k=0
    for EN in ('0','10n'):
        for R in (1e3,10e3,100e3):
            c=f'R={R:g} EN={EN}'
            add(3,'Noise',t,f'FOPAMP_N en={EN}',c,'en_1k',en[k],'nV/rtHz'); add(3,'Noise',t,f'FOPAMP_N en={EN}',c,'vn_audio',au[k],'uV')
            add(3,'Noise',t,f'FOPAMP_N en={EN}',c,'vn_total',tot[k],'uV'); k+=1
# ---- Step 4: Monte Carlo (every run) ----
for key,t in TOP.items():
    d=parse(LOGS[f'Step4_{key}_MonteCarlo'])
    for i in range(len(d['fc'])):
        c=f'run={i+1}'
        for p,u in (('fc','Hz'),('gdc','dB'),('peak','dB'),('g20k','dB')): add(4,'MonteCarlo',t,'ideal single-pole',c,p,d[p][i],u)
# ---- Step 5: real op-amps (Tow-Thomas LT1128 uses the 10 pF fixed version) ----
for key,t in TOP.items():
    for oa in ('LT1128','LT1792'):
        tag=f'{key}_{oa}fix' if (key=='TowThomas' and oa=='LT1128') else f'{key}_{oa}'
        d=parse(LOGS[f'Step5_{tag}_THD']); k=0
        for F in (1000,5000):
            for A in (0.5,1,2):
                c=f'F={F} A={A}'
                add(5,'THD',t,oa,c,'THD_dB',d['thd_db'][k],'dB'); add(5,'THD',t,oa,c,'H1',d['h1'][k],'V'); k+=1
        d=parse(LOGS[f'Step5_{tag}_Noise'])
        for k,R in enumerate((1e3,10e3,100e3)):
            c=f'R={R:g}'
            add(5,'Noise',t,oa,c,'en_1k',d['en_1k'][k]*1e9,'nV/rtHz'); add(5,'Noise',t,oa,c,'vn_audio',d['vn_audio'][k]*1e6,'uV')
            add(5,'Noise',t,oa,c,'vn_total',d['vn_total'][k]*1e6,'uV'); add(5,'Noise',t,oa,c,'DR',d['dr_db'][k],'dB')
# stability check results (LT1128 in Tow-Thomas)
for tag,lab in (('Step5_TowThomas_LT1128_StepCheck','LT1128 (no fix)'),('Step5_TowThomas_LT1128fix_StepCheck','LT1128 + 10 pF'),('Step5_TowThomas_LT1792_StepCheck','LT1792')):
    txt=open(LOGS[tag],encoding='utf-8',errors='replace').read()
    for p in ('pp_v3_1','pp_out','dc_out','peak_out'):
        m=re.search(p+r':.*?=([-\d.e+]+)',txt); add(5,'StepCheck','Tow-Thomas',lab,'1 V step',p,float(m.group(1)),'V')
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'results_all.csv'),'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows),'rows'); 
import collections; print(collections.Counter((r['step'],r['test']) for r in rows))
