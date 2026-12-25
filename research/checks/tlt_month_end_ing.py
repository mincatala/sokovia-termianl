import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize())
    f=f[f.index.dayofweek<5].dropna(); f=f[(f.v>0)|(f.o!=f.c)]; return f[~f.index.duplicated(keep='last')]
END='2025-12-23'; CAP=49900.0
def ing_fee(amount): return min(3+0.001*amount,20.0) if amount<50000 else 3+0.001*amount
EXCH=2.0       # € per order, Xetra fees passed through (assumed)
def run(sym,half_spread_bp,exit_rule,fee=None):
    feef=fee or ing_fee
    f=load(sym)[:END]; idx=f.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
    fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
    print(sym,'open==prevclose share',round((f.o==f.c.shift(1)).mean(),2), 'days',len(f))
    out=[]
    for i in np.where(fe==4)[0]:
        if exit_rule=='close_last': j=i+3
        else: j=i+4                     # next month's first day, at the open
        if j>=len(f): break
        px_in=f.c.iloc[i]*(1+half_spread_bp/1e4)
        px_out=(f.c.iloc[j] if exit_rule=='close_last' else f.o.iloc[j])*(1-half_spread_bp/1e4)
        if exit_rule!='close_last' and fe[j-1]!=1: continue
        sh=np.floor(CAP/px_in); gross=sh*(px_out-px_in); fees=feef(sh*px_in)+feef(sh*px_out)+2*EXCH
        out.append(dict(d=idx[i],pnl=gross-fees,fees=fees,ret=(gross-fees)/CAP))
    return pd.DataFrame(out).set_index('d')
res={}
res[('DTLE.L','close_last')]=run('DTLE.L',5,'close_last',fee=lambda x:23.5)
res[('IS04.DE','close_last')]=run('IS04.DE',5,'close_last')
res[('IS04.DE','open_next')]=run('IS04.DE',5,'open_next')
# equity curve in € for best
fig,ax=plt.subplots(figsize=(11,6),dpi=110)
cols={('DTLE.L','close_last'):'#00b894',('IS04.DE','open_next'):'#257de0',('IS04.DE','close_last'):'#f47230',('IUSM.DE','open_next'):'#00b894',('IUSM.DE','close_last'):'#f2a600'}
names={'DTLE.L':'DTLE (Tesoro EE. UU. 20+ años cubierto a EUR, Londres)','IS04.DE':'IS04 (Tesoro EE. UU. 20+ años, Xetra, en EUR)','IUSM.DE':'IUSM (Tesoro EE. UU. 7-10 años, Xetra, en EUR)'}
exn={'open_next':'salida a la apertura del día 1','close_last':'salida al cierre del último día'}
for k,t in res.items():
    t=t['2016':]; eq=CAP+t.pnl.cumsum()
    ax.step(eq.index,eq.values,where='post',color=cols[k],lw=2,label=f"{names[k[0]]}, {exn[k[1]]}")
    ax.annotate(f'{eq.iloc[-1]-CAP:+,.0f} €'.replace(',','.'),(eq.index[-1],eq.iloc[-1]),xytext=(6,{}.get(k,0)),textcoords='offset points',fontsize=9,va='center')
ax.axhline(CAP,color='#bbb',lw=0.8); ax.grid(axis='y',color='#eee')
for sp in ('top','right'): ax.spines[sp].set_visible(False)
ax.set_ylabel('Capital (€), sin reinvertir')
ax.set_title('Fin de mes en bonos del Tesoro con ING Broker Naranja y 50.000 €\nEntrada al cierre europeo (17:30 Madrid) 4 días hábiles antes de fin de mes · tarifa base ING (máx. 20 € por orden), spread y cánones incluidos',loc='left',fontsize=10.5)
ax.legend(frameon=False,fontsize=9,loc='upper left')
fig.text(0.01,0.01,'Desde ene 2016 (DTLE desde sep 2017) hasta 23 dic 2025 - 23 dic 2025; el último año queda reservado. Sin impuestos. Rechazado por el gate (DSR 0,949). No es consejo de inversión.',fontsize=8,color='#666')
plt.tight_layout(rect=(0,0.03,0.93,1)); plt.savefig('/mnt/project-files/swing-backtest/ing_50k_curvas.png')
