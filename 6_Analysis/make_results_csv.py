"""Writes one <schematic>_results.csv next to every schematic.
Steps 2, 4, 5: read from the LTspice .log files in each folder's logs/ subfolder.
Steps 1 and 3: transcribed from the LTspice simulation output (their .log files were not archived)."""
import re, csv, glob, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def parse_log(fn):
    txt=open(fn,encoding='utf-8',errors='replace').read()
    steps=[dict(kv.split('=') for kv in l[6:].split()) for l in txt.splitlines() if l.startswith('.step ')]
    meas={}
    for blk in re.split(r'\nMeasurement: ',txt)[1:]:
        name=blk.split('\n',1)[0].strip(); vals=[]
        for line in blk.split('\n')[2:]:
            p=line.split('\t')
            if len(p)<2 or not p[0].strip().isdigit(): break
            v=p[1].strip(); m=re.match(r'\(([-\d.e+]+)dB,([-\d.e+]+)',v)
            vals.append((float(m.group(1)),float(m.group(2))) if m else float(v))
        if vals and isinstance(vals[0],tuple):
            meas[name+'_dB']=[a for a,b in vals]
            if any(abs(b)>1e-9 for a,b in vals): meas[name+'_deg']=[b for a,b in vals]
        else: meas[name]=vals
    if not meas:   # single-run log: "name: expr=value FROM .."
        for m in re.finditer(r'^(\w+): .*?=([-\d.e+]+)',txt,re.M): meas[m.group(1)]=[float(m.group(2))]
        steps=[{}]
    if 'pm_deg_deg' in meas:   # loop-gain files: clearer column names
        meas['loop_gain_at_cross_dB']=meas.pop('pm_deg_dB'); meas['phase_margin_deg']=meas.pop('pm_deg_deg'); meas['f_cross_Hz']=meas.pop('f_cross')
    rows=[]
    for i in range(len(next(iter(meas.values())))):
        r={'step':i+1}; r.update(steps[i] if i<len(steps) else {})
        for k,v in meas.items(): r[k]=v[i]
        rows.append(r)
    return rows
def write(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(os.path.relpath(path,ROOT),len(rows),'rows')
# ---- logged steps
for logs in glob.glob(ROOT+'/**/logs',recursive=True):
    for lg in sorted(glob.glob(logs+'/*.log')):
        name=os.path.basename(lg)[:-4]
        asc=os.path.join(os.path.dirname(logs),name+'.asc')
        if os.path.exists(asc): write(asc[:-4]+'_results.csv',parse_log(lg))
# ---- Step 1 (transcribed), all six measurements, mag() version of the files
GBW=[100e3,300e3,1e6,3e6,10e6,100e6]
S1={'SallenKey':dict(fc_Hz=[9653.77312889,9949.42428023,9996.80671185,10001.2842118,10001.7130571,10001.7264289],
      peak_dB=[0.842211684397,0.250133035793,0.056754073389,0.0144182100193,0.00350636046564,0.000566377640559],
      g100k_dB=[-87.2311345849,-82.1883652931,-80.5426102163,-80.1659211288,-80.0471880907,-80.0033286534],
      g1M_dB=[-92.3759202436,-93.0780002562,-98.330070996,-112.143642838,-131.879493632,-158.194297571],
      g10M_dB=[-92.2579308305,-92.2653325232,-92.3441983969,-92.9963801775,-98.1862176827,-132.132979827],
      sbmin_dB=[-94.9590714696,-100.152157534,-110.736988557,-122.522977672,-136.131816309,-162.61085652]),
    'MFB':dict(fc_Hz=[8908.8913861,9660.02732989,9905.34635014,9969.74172533,9992.24225819,10000.8336079],
      peak_dB=[0.431339602465,0.1663289996,0.0413815763642,0.0106782089484,0.00253202221718,0.000342502567942],
      g100k_dB=[-87.8790054238,-82.1005460774,-80.4835929768,-80.1413137469,-80.0377866482,-80.0002604655],
      g1M_dB=[-172.250566546,-166.958573092,-160.224682037,-158.747066415,-159.394758457,-159.926477683],
      g10M_dB=[-216.243034711,-216.155062722,-215.904868829,-215.654778657,-218.047051049,-233.948534862],
      sbmin_dB=[-216.243034711,-216.155062722,-215.904868829,-215.654778657,-218.047051049,-233.948534862]),
    'TowThomas':dict(fc_Hz=[10430.5825888,10584.4804519,10240.2629515,10083.987325,10023.2883124,9999.68651525],
      peak_dB=[5.71279417185,1.3447063551,0.271441672856,0.0633484032318,0.0123429981585,0.000102929716404],
      g100k_dB=[-93.4972182535,-82.9871182439,-80.5403077856,-80.1445245921,-80.0457235522,-80.0133566191],
      g1M_dB=[-178.374983496,-169.778140874,-158.444297964,-156.692428328,-158.544539916,-159.843554322],
      g10M_dB=[-184.402639921,-184.279111189,-183.957239391,-183.92887977,-190.020078799,-226.102531053],
      sbmin_dB=[-184.402639921,-184.279111189,-183.957239391,-183.92887977,-191.98869797,-226.102531053])}
for t,d in S1.items():
    write(f'{ROOT}/1_AC_Response/Step1_{t}_AC_results.csv',[dict(step=i+1,gbw=g,**{k:v[i] for k,v in d.items()}) for i,g in enumerate(GBW)])
# ---- Step 3 (transcribed); steps: ENOISE=0 then 1e-08, R = 1k, 10k, 100k
S3={'SallenKey':([8.25593637899e-09,2.61074788455e-08,8.25590689146e-08,1.6907710787e-08,2.99884810318e-08,8.38672065129e-08],
      [1.65808515948e-06,5.23833822834e-06,1.65635025212e-05,4.97735028564e-06,7.03032039871e-06,1.72142645795e-05],
      [3.14920751616e-06,6.36942194996e-06,1.85022563238e-05,1.29149887235e-05,1.44269691691e-05,2.2607326904e-05],
      [120.089924733,113.971949915,104.709456454,107.832069693,106.870448245,102.968966033]),
    'MFB':([1.42641249923e-08,4.5106631319e-08,1.42639535738e-07,3.21855146979e-08,5.35446851302e-08,1.45528218809e-07],
      [2.60659546826e-06,8.24184915623e-06,2.6062718754e-05,7.07228532207e-06,1.05427215247e-05,2.68791000517e-05],
      [3.83403081816e-06,9.40415756583e-06,2.86524631568e-05,1.39651041891e-05,1.67240413747e-05,3.18341472682e-05],
      [118.38083833,110.587552377,100.910711064,107.153066715,105.587125653,99.9960858981]),
    'TowThomas':([1.5634077144e-08,4.94344476465e-08,1.56323920919e-07,6.10211117191e-08,7.69561836478e-08,1.67079591051e-07],
      [1.9728222566e-06,6.21606446649e-06,1.96498247643e-05,7.94555268721e-06,9.87269774026e-06,2.10927883821e-05],
      [3.270173439e-06,6.86088018174e-06,2.01780536066e-05,1.4351283799e-05,1.58466547487e-05,2.47422183276e-05],
      [119.762534583,113.326353621,103.956364889,106.916135263,106.055198398,102.185177622])}
for t,(en,au,tot,dr) in S3.items():
    rows=[]; k=0
    for E in (0,1e-8):
        for R in (1e3,1e4,1e5):
            rows.append(dict(step=k+1,r=R,enoise=E,en_1k_V_per_rtHz=en[k],vn_audio_Vrms=au[k],vn_total_Vrms=tot[k],dr_db=dr[k])); k+=1
    write(f'{ROOT}/3_Noise/Step3_{t}_Noise_results.csv',rows)
