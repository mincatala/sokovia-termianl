import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]; q=d['indicators']
    c=q['adjclose'][0]['adjclose'] if 'adjclose' in q else q['quote'][0]['close']
    x=pd.Series(c,index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna(); x=x[x.index.dayofweek<5]; return x[~x.index.duplicated(keep='last')]
END='2025-12-23'
COST={'TLT':2,'ZN=F':0.5,'ZB=F':0.7,'IDTL.L':5,'DTLE.L':6,'IS04.DE':6,'IDTM.L':5,'CBU0.L':5,'SXRQ.DE':4}
def trades(s,n=3):
    p=load(s)[:END]; r=p.pct_change(); idx=p.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
    fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
    pos=pd.Series((fe<=n).astype(float),index=idx)
    pnl=pos*r-pos.diff().abs().fillna(0)*COST[s]/1e4
    return pnl.fillna(0),r.fillna(0),pos
rows={}
for s in COST:
    pnl,r,pos=trades(s); t=pnl[pos>0].groupby(pnl[pos>0].index.to_period('M')).sum()
    for a in ('2015','2018'):
        tt=t[a:]; rows[(s,a)]=dict(desde=str(t.index[0]),n=len(tt),media_bp=tt.mean()*1e4,acierto=(tt>0).mean(),sharpe=tt.mean()/tt.std()*np.sqrt(12),ret_anual=tt.mean()*12)
print(pd.DataFrame(rows).T.round(3).to_string())
# equity curves since 2015-02 (UCITS start), vol-matched to TLT's window vol
start='2015-02-01'
C={}
base=trades('TLT')[0][start:]
for s,lab in [('TLT','TLT (EE. UU., no accesible a minorista UE)'),('ZN=F','Futuro ZN 10 años (CME)'),('DTLE.L','DTLE · UCITS 20+ años cubierto a EUR (desde sep 2017)'),('IDTL.L','IDTL · UCITS 20+ años en USD')]:
    pnl=trades(s)[0][start:]
    if s=='ZN=F': pnl=pnl*(base.std()/pnl.std())
    C[lab]=pnl
bh=load('TLT')[start:END].pct_change().fillna(0)
cols=['#257de0','#f47230','#00b894','#f2a600']
fig,ax=plt.subplots(figsize=(11,6.2),dpi=110)
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False})
for (lab,p),col in zip(C.items(),cols):
    eq=(1+p).cumprod(); ax.plot(eq.index,eq.values,color=col,lw=2,label=lab)
    ax.annotate(f'{(eq.iloc[-1]-1)*100:+.0f} %',(eq.index[-1],eq.iloc[-1]),xytext=(6,{'DTLE':-8,'IDTL':6}.get(lab[:4],0)),textcoords='offset points',fontsize=9,va='center',color='#191919')
eqb=(1+bh).cumprod(); ax.plot(eqb.index,eqb.values,color='#666',lw=1.5,ls='--',label='Comprar y mantener TLT (referencia)')
ax.annotate(f'{(eqb.iloc[-1]-1)*100:+.0f} %',(eqb.index[-1],eqb.iloc[-1]),xytext=(6,0),textcoords='offset points',fontsize=9,va='center',color='#191919')
ax.axhline(1,color='#bbb',lw=0.8); ax.grid(axis='y',color='#eee'); ax.set_ylabel('Capital (1 = feb 2015)')
for sp in ('top','right'): ax.spines[sp].set_visible(False)
ax.set_title('Efecto fin de mes en bonos del Tesoro: comprar 4 días antes del cierre de mes, vender el último día\nNeto de costes, feb 2015 - 23 dic 2025. ZN escalado al mismo riesgo que TLT.',loc='left',fontsize=11)
ax.legend(frameon=False,fontsize=9,loc='upper left')
fig.text(0.01,0.01,'El último año queda reservado para validar y no se muestra. Rechazado por el gate (DSR 0,949, PBO 0,47). No es consejo de inversión.',fontsize=8,color='#666')
plt.tight_layout(rect=(0,0.03,0.95,1)); plt.savefig('/mnt/project-files/swing-backtest/fin_de_mes_curvas.png')
for lab,p in C.items():
    eq=(1+p).cumprod(); print(lab,'total',round(eq.iloc[-1]-1,3),'maxdd',round((eq/eq.cummax()-1).min(),3))
