import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
prevs=pd.read_pickle('/tmp/ps2/prevs.pkl');prev=prevs['MNQ']
T='MNQ';CHs=[m for m in CHK]
cT=np.stack([P[T]['Close'][m-1].values for m in CHs],1);oT=P[T]['Open'][570].values
ret=np.log(cT/oT[:,None]);band=pd.DataFrame(np.abs(ret)).rolling(20,min_periods=15).mean().shift().values
BAND=pd.DataFrame(band,index=cal,columns=CHs)
o=pd.read_csv('/tmp/ctl/operaciones_stop.csv',index_col=0,parse_dates=True)
MES=['gen.','febr.','març','abr.','maig','juny','jul.','ag.','set.','oct.','nov.','des.']
def hm(m):return f'{m//60}:{m%60:02d}'
def panel(ax,d,title):
  d=pd.Timestamp(d);row=o.loc[d];side=row.lado
  Op=P[T]['Open'].loc[d];Hi=P[T]['High'].loc[d];Lo=P[T]['Low'].loc[d];Cl=P[T]['Close'].loc[d]
  b5=pd.DataFrame({'o':Op,'h':Hi,'l':Lo,'c':Cl});b5['g']=(b5.index-570)//5
  B=b5.groupby('g').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'))
  for g,r in B.iterrows():
    x=570+5*g;col='#16a34a' if r.c>=r.o else '#dc2626'
    ax.plot([x+2.5,x+2.5],[r.l,r.h],color=col,lw=.6)
    ax.add_patch(Rectangle((x+.6,min(r.o,r.c)),3.8,max(abs(r.c-r.o),0.25),color=col,lw=0))
  O0=Op[570];pc=prev.loc[d]
  ax.axhline(O0,color='#555',lw=.8,ls='-');ax.text(962,O0,' apertura',va=('bottom' if pc<O0 else 'top') if abs(prev.loc[d]-O0)<0.002*O0 else 'center',fontsize=6.5,color='#555')
  ax.axhline(pc,color='#999',lw=.8,ls=':');ax.text(962,pc,' tanc. previ',va=('top' if pc<O0 else 'bottom') if abs(pc-O0)<0.002*O0 else 'center',fontsize=6.5,color='#777')
  em=int(row.hora[:2])*60+int(row.hora[3:]);fm=int(row.fin[:2])*60+int(row.fin[3:])
  if side==1:
    bp=O0*np.exp(BAND.loc[d].values);ax.step(CHs,bp,where='post',color='#1f6feb',lw=1.1,label='llindar de soroll (20 sessions)')
    ax.plot(em,row.entrada,'^',color='#1f6feb',ms=7,mec='k',mew=.5);ax.annotate(f'compra {hm(em)}',(em,row.entrada),xytext=(6,-12),textcoords='offset points',fontsize=6.5)
    st=row.entrada-row.riesgo_USD/2;ax.hlines(st,em,fm,color='#dc2626',lw=.8,ls='--');ax.text(em+3,st,'stop 1 %',fontsize=6,color='#dc2626',va='bottom')
    if isinstance(row.hora_stop,str):
      sm=int(row.hora_stop[:2])*60+int(row.hora_stop[3:]);ax.plot(sm,st,'x',color='#dc2626',ms=8,mew=1.6)
      ax.annotate(f'stop {row.hora_stop}',(sm,st),xytext=(4,-11),textcoords='offset points',fontsize=6.5,color='#dc2626')
    ax.plot(fm,row.salida,'v',color='#111',ms=6);ax.annotate(f'tanca {hm(fm)}',(fm,row.salida),xytext=(-36,8),textcoords='offset points',fontsize=6.5)
  else:
    H1=Hi.loc[570:629].max();L1=Lo.loc[570:629].min();C1=Cl[629]
    ax.add_patch(Rectangle((570,L1),60,H1-L1,fill=False,ec='#7c3aed',lw=.9,ls='--'));ax.text(572,H1,'1a hora',fontsize=6.5,color='#7c3aed',va='bottom')
    ax.annotate('',xy=(625,H1),xytext=(625,max(O0,C1)),arrowprops=dict(arrowstyle='<->',color='#7c3aed',lw=.8));ax.text(633,H1+0.0006*H1,'metxa > 40 % del rang',fontsize=6,color='#7c3aed',ha='left',va='bottom')
    ax.plot(em,row.entrada,'v',color='#dc2626',ms=7,mec='k',mew=.5);ax.annotate(f'ven {hm(em)}',(em,row.entrada),xytext=(5,6),textcoords='offset points',fontsize=6.5)
    ax.plot(fm,row.salida,'^',color='#111',ms=6);ax.annotate(f'recompra {hm(fm)}',(fm,row.salida),xytext=(5,-10),textcoords='offset points',fontsize=6.5)
  res=row.resultado;ax.set_title(f'{title} · {f'{d.day} {MES[d.month-1]} {d.year}'} · {"+" if res>0 else ""}{res:.0f} $ per MNQ',fontsize=8.5,loc='left')
  ax.set_xlim(565,990);xt=[570,600,660,720,780,840,900,960];ax.set_xticks(xt,[hm(x) for x in xt],fontsize=6.5);ax.tick_params(axis='y',labelsize=6.5);ax.grid(alpha=.18)
fig,axs=plt.subplots(2,2,figsize=(11,7.2),dpi=170)
panel(axs[0,0],'2022-11-30','A · Llarg guanyador (senyal tardà)')
panel(axs[0,1],'2026-02-06','B · Llarg guanyador recent')
panel(axs[1,0],'2026-03-23','C · Llarg perdedor: salta l\'stop')
panel(axs[1,1],'2021-01-25','D · Curt: gap alcista amb metxa')
axs[0,0].legend(fontsize=6.5,frameon=False,loc='lower right')
plt.tight_layout();plt.savefig('/tmp/pp/f_ex.png')
