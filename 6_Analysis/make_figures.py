"""Makes the report figures from results_all.csv. Usage: python make_figures.py  (writes fig*.png)"""
import csv, os, numpy as np, matplotlib
HERE=os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(HERE,'figures'),exist_ok=True)
matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=list(csv.DictReader(open(os.path.join(HERE,'results_all.csv'))))
def q(**k): return [r for r in R if all(r[a]==str(b) for a,b in k.items())]
def v(**k): return np.array([float(r['value']) for r in q(**k)])
TOPOS=['Sallen-Key','MFB','Tow-Thomas']
COL={'Sallen-Key':'#257de0','MFB':'#f47230','Tow-Thomas':'#00b894'}   # fixed colour per topology in every figure
INK,INK2,GRID='#191919','#666666','#e6e6e6'
plt.rcParams.update({'font.size':8,'font.family':'DejaVu Sans','axes.edgecolor':INK2,'axes.labelcolor':INK,'xtick.color':INK2,
    'ytick.color':INK2,'axes.grid':True,'grid.color':GRID,'grid.linewidth':0.6,'axes.spines.top':False,'axes.spines.right':False,
    'legend.frameon':False,'lines.linewidth':1.6,'lines.markersize':5,'savefig.dpi':300,'savefig.bbox':'tight','axes.titlesize':9,
    'axes.titleweight':'bold','axes.titlelocation':'left'})
W=3.5  # IEEE single-column width (inches)
from matplotlib.ticker import FuncFormatter, NullFormatter, LogLocator
PLAIN=FuncFormatter(lambda x,_: f'{x:g}')
def plain_log_y(ax):
    ax.yaxis.set_major_locator(LogLocator(base=10,subs=(1,2,5)))
    ax.yaxis.set_major_formatter(PLAIN); ax.yaxis.set_minor_formatter(NullFormatter())
def save(fig,name): fig.savefig(os.path.join(HERE,'figures',name)); plt.close(fig); print('wrote',name)
def label_end(ax,x,y,t,dx=4,dy=0,ha='left'):
    ax.annotate(t,(x,y),xytext=(dx,dy),textcoords='offset points',va='center',ha=ha,color=INK,fontsize=7.5)

# Fig 1: cutoff error vs op-amp GBW
gbw=np.array([100e3,300e3,1e6,3e6,10e6,100e6])
fig,ax=plt.subplots(figsize=(W,2.4))
for t in TOPOS:
    fc=v(step=1,test='AC',topology=t,parameter='fc'); e=(fc/10e3-1)*100
    ax.plot(gbw/10e3,e,'-o',color=COL[t],label=t,markeredgecolor='white',markeredgewidth=0.8)
ax.axhline(0,color=INK2,lw=0.8); ax.set_xscale('log')
ax.set_xlabel('Op-amp GBW / filter cutoff (GBW / fc)'); ax.set_ylabel('Cutoff error (%)')
ax.set_title('Fig. 1  Cutoff shift vs. op-amp bandwidth'); ax.legend(loc='lower right')
save(fig,'fig1_fc_error_vs_gbw.png')

# Fig 2: passband peaking vs GBW
fig,ax=plt.subplots(figsize=(W,2.4))
for t in TOPOS:
    ax.plot(gbw/10e3,v(step=1,test='AC',topology=t,parameter='peak'),'-o',color=COL[t],label=t,markeredgecolor='white',markeredgewidth=0.8)
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlabel('Op-amp GBW / filter cutoff (GBW / fc)'); ax.set_ylabel('Passband peaking (dB)')
ax.set_title('Fig. 2  Passband peaking vs. op-amp bandwidth'); ax.legend(loc='lower left')
save(fig,'fig2_peaking_vs_gbw.png')

# Fig 3: THD vs amplitude at 5 kHz (Step 2 slew-limited op-amp)
A=[0.1,0.5,1,2]
fig,ax=plt.subplots(figsize=(W,2.4))
for t in TOPOS:
    y=[v(step=2,test='THD',topology=t,condition=f'F=5000 A={a}',parameter='THD_dB')[0] for a in A]
    ax.plot(A,y,'-o',color=COL[t],label=t,markeredgecolor='white',markeredgewidth=0.8)
ax.set_xscale('log'); ax.set_xticks(A); ax.set_xticklabels(['0.1','0.5','1','2']); ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel('Input amplitude (V peak)'); ax.set_ylabel('THD (dB)')
ax.set_title('Fig. 3  THD vs. amplitude at 5 kHz'); ax.legend(loc='upper left')
ax.text(0.98,0.04,'Slope: +12 dB per doubling (3rd order)\nOp-amp: GBW 1 MHz, slew rate 0.3 V/µs',transform=ax.transAxes,ha='right',va='bottom',color=INK2,fontsize=7)
save(fig,'fig3_thd_vs_amplitude.png')

# Fig 4: THD vs frequency at 2 V
F=[1000,2000,5000]
fig,ax=plt.subplots(figsize=(W,2.4))
for t in TOPOS:
    y=[v(step=2,test='THD',topology=t,condition=f'F={f} A=2',parameter='THD_dB')[0] for f in F]
    ax.plot(np.array(F)/1e3,y,'-o',color=COL[t],label=t,markeredgecolor='white',markeredgewidth=0.8)
ax.set_xscale('log'); ax.set_xticks([1,2,5]); ax.set_xticklabels(['1','2','5']); ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel('Signal frequency (kHz)'); ax.set_ylabel('THD (dB)'); ax.set_title('Fig. 4  THD vs. frequency at 2 V peak')
ax.legend(loc='upper left'); save(fig,'fig4_thd_vs_frequency.png')

# Fig 5: audio-band noise vs impedance level (Step 3)
Rv=[1e3,10e3,100e3]
fig,ax=plt.subplots(figsize=(W,2.6))
for t in TOPOS:
    for EN,ls,lab in (('10n','-','10 nV/√Hz op-amp'),('0','--','noiseless op-amp')):
        y=[v(step=3,test='Noise',topology=t,condition=f'R={r:g} EN={EN}',parameter='vn_audio')[0] for r in Rv]
        ax.plot(Rv,y,ls,marker='o',color=COL[t],markeredgecolor='white',markeredgewidth=0.8,label=f'{t}' if EN=='10n' else None)
ax.plot([],[],'-',color=INK2,label='10 nV/√Hz op-amp'); ax.plot([],[],'--',color=INK2,label='noiseless op-amp')
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xticks(Rv); ax.set_xticklabels(['1k','10k','100k'])
ax.set_xlabel('Resistor value R (Ω)'); ax.set_ylabel('Output noise, 20 Hz–20 kHz (µV rms)')
ax.set_title('Fig. 5  Noise vs. impedance level'); ax.legend(loc='lower right',fontsize=7); plain_log_y(ax); ax.xaxis.set_minor_formatter(NullFormatter())
save(fig,'fig5_noise_vs_impedance.png')

# Fig 6: Monte Carlo cutoff histograms (small multiples, shared x)
fig,axs=plt.subplots(3,1,figsize=(W,3.6),sharex=True)
bins=np.arange(9.2,10.85,0.05)
for ax,t in zip(axs,TOPOS):
    fc=v(step=4,test='MonteCarlo',topology=t,parameter='fc')/1e3
    ax.hist(fc,bins=bins,color=COL[t],edgecolor='white',linewidth=0.6)
    ax.axvline(10,color=INK2,lw=0.8)
    ax.set_ylim(0,ax.get_ylim()[1]*1.45)
    ax.text(0.99,0.95,f'{t}\nmean {fc.mean():.3f} kHz, σ {fc.std(ddof=1)/fc.mean()*100:.2f}%',transform=ax.transAxes,va='top',ha='right',color=INK,fontsize=7)
    ax.set_ylabel('Runs'); ax.grid(axis='x',visible=False)
axs[-1].set_xlabel('Cutoff frequency (kHz)')
axs[0].set_title('Fig. 6  Monte Carlo cutoff spread (200 runs; 1% R, 5% C)')
save(fig,'fig6_montecarlo_fc.png')

# Fig 7: real op-amp noise crossover (small multiples by topology)
fig,axs=plt.subplots(1,3,figsize=(7.16,2.3),sharey=True)
for ax,t in zip(axs,TOPOS):
    for oa,ls in (('LT1128','-'),('LT1792','--')):
        y=v(step=5,test='Noise',topology=t,opamp=oa,parameter='vn_audio')
        ax.plot(Rv,y,ls,marker='o',color=COL[t],markeredgecolor='white',markeredgewidth=0.8)
        label_end(ax,Rv[-1],y[-1],oa,dx=4)
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xticks(Rv); ax.set_xticklabels(['1k','10k','100k'])
    ax.set_xlim(700,4e5); ax.set_title(t,fontweight='bold'); ax.set_xlabel('Resistor value R (Ω)'); ax.xaxis.set_minor_formatter(NullFormatter())
axs[0].yaxis.set_major_locator(LogLocator(base=10,subs=(1,2,5))); axs[0].yaxis.set_major_formatter(PLAIN); axs[0].yaxis.set_minor_formatter(NullFormatter())
axs[0].set_ylabel('Output noise, 20 Hz–20 kHz (µV rms)')
fig.suptitle('Fig. 7  Bipolar (LT1128, solid) vs. JFET (LT1792, dashed) op-amp noise',x=0.01,ha='left',fontsize=9,fontweight='bold',y=1.04)
save(fig,'fig7_real_opamp_noise.png')

# Fig 8: THD at 5 kHz, 2 V for three op-amps (dot plot)
conds=[('Slew-limited model\n(1 MHz, 0.3 V/µs)',dict(step=2,test='THD',condition='F=5000 A=2',parameter='THD_dB')),
       ('LT1792 (JFET)',dict(step=5,test='THD',opamp='LT1792',condition='F=5000 A=2',parameter='THD_dB')),
       ('LT1128 (bipolar)',dict(step=5,test='THD',opamp='LT1128',condition='F=5000 A=2',parameter='THD_dB'))]
fig,ax=plt.subplots(figsize=(W,2.3))
for i,(lab,k) in enumerate(conds):
    for j,t in enumerate(TOPOS):
        ax.plot(v(topology=t,**k)[0],i+(j-1)*0.18,'o',color=COL[t],markersize=6,markeredgecolor='white',label=t if i==0 else None)
ax.set_yticks(range(3)); ax.set_yticklabels([c[0] for c in conds]); ax.invert_yaxis(); ax.grid(axis='y',visible=False)
ax.set_xlabel('THD at 5 kHz, 2 V peak (dB)'); ax.set_title('Fig. 8  Distortion with different op-amps')
ax.legend(loc='upper left',fontsize=7)
ax.text(0.99,0.02,'Tow-Thomas LT1128 point: with 10 pF\nstabilising capacitor',transform=ax.transAxes,ha='right',va='bottom',fontsize=6.5,color=INK2)
save(fig,'fig8_thd_opamps.png')
