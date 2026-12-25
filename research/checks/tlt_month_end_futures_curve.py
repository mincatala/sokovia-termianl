import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
    f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; return f[~f.index.duplicated(keep='last')]
fd=pd.read_parquet('/mnt/project-files/research-hist/fred_daily.parquet'); eu=fd[fd.sid=='DEXUSEU'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
START,END='2017-10-01','2025-12-23'; CAP=50000.0
# multiplier $ per point, half-spread $ (half a tick, 1-tick market), exchange fee (IBKR CBOT page), margin approx
SPEC={'ZT=F':('2 años (ZT)',2000,7.8125/2*2/2,0.80,1100),  # tick 1/8 of 1/32 = $7.8125; half spread = half tick
      'ZF=F':('5 años (ZF)',1000,7.8125/2,0.80,1700),
      'ZN=F':('10 años (ZN)',1000,15.625/2,0.80,2300),
      'TN=F':('Ultra 10 años (TN)',1000,15.625/2,0.80,3000),
      'ZB=F':('30 años (ZB)',1000,31.25/2,0.87,4300),
      'UB=F':('Ultra 30 años (UB)',1000,31.25/2,0.95,6400)}
COMM=0.85+0.02
def windows(f):
    idx=f.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
    fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
    return [(i,i+3) for i in np.where(fe==4)[0] if i+3<len(f) and fe[i+3]==1]
per={}
for s,(name,mult,half,fee,mrg) in SPEC.items():
    f=load(s)[START:END]; rows=[]
    for i,j in windows(f):
        g=(f.c.iloc[j]-f.c.iloc[i])*mult; cost=2*(half+fee+COMM)
        rows.append((f.index[j],g,cost,f.c.iloc[i]*mult))
    t=pd.DataFrame(rows,columns=['d','gross','cost','notional']).set_index('d'); per[s]=t
ref=(per['ZN=F'].gross-per['ZN=F'].cost).std()
out={}
for s,t in per.items():
    name,mult,half,fee,mrg=SPEC[s]; net=t.gross-t.cost
    k=ref/net.std()                       # contracts for ZN-equal risk (fractional)
    n=max(1,round(k))
    out[name]=dict(nominal_por_contrato=f"{t.notional.mean()/1000:.0f}k $",coste_ida_vuelta=f"{t.cost.mean():.1f} $",coste_pb=round(t.cost.mean()/t.notional.mean()*1e4,2),
       bruto_pb=round((t.gross/t.notional).mean()*1e4,1),neto_pb=round((net/t.notional).mean()*1e4,1),coste_pct_del_bruto=f"{t.cost.mean()/t.gross.mean():.0%}",
       sharpe=round(net.mean()/net.std()*np.sqrt(12),2),
       sharpe_2021_25=round(net['2021':].mean()/net['2021':].std()*np.sqrt(12),2),
       contratos_mismo_riesgo_ZN=round(k,2),eur_ano_mismo_riesgo=round(net.mean()*k*12/1.12),margen_aprox=mrg)
T=pd.DataFrame(out).T; print(T.to_string()); T.to_csv('/mnt/project-files/swing-backtest/productos_futuros.csv')
# micro: Micro Ultra 10 (MTN)=TN/10, Micro Ultra Bond (MWN)=UB/10, fee 0.30
for s,lab in (('TN=F','Micro Ultra 10 (MTN)'),('UB=F','Micro Ultra 30 (MWN)')):
    t=per[s]; name,mult,half,fee,mrg=SPEC[s]; cost=2*(half/10+0.30+COMM); net=t.gross/10-cost
    print(lab,'coste ida/vuelta',round(cost,2),'$ =',round(cost/(t.notional.mean()/10)*1e4,2),'pb; neto',round((net/(t.notional/10)).mean()*1e4,1),'pb; Sharpe',round(net.mean()/net.std()*np.sqrt(12),2))
fig,ax=plt.subplots(figsize=(11,6),dpi=110)
for (s,lab,n),c in zip([('ZF=F','2 futuros ZF (5 años)',2),('TN=F','1 futuro TN (ultra 10 años)',1),('ZN=F','1 futuro ZN (10 años)',1),('ZT=F','2 futuros ZT (2 años)',2)],['#257de0','#f47230','#00b894','#f2a600']):
    t=per[s]; net=(t.gross-t.cost)*n; fx=eu.reindex(net.index,method='ffill').fillna(1.12); e=CAP+(net/fx).cumsum()
    e=pd.concat([pd.Series([CAP],index=[pd.Timestamp(START)]),e]); ax.step(e.index,e.values,where='post',color=c,lw=2,label=lab)
    ax.annotate(f"{e.iloc[-1]-CAP:+,.0f} €".replace(',','.'),(e.index[-1],e.iloc[-1]),xytext=(6,{'ZF=F':-7,'TN=F':6}.get(s,0)),textcoords='offset points',fontsize=9,va='center')
ax.axhline(CAP,color='#bbb',lw=0.8); ax.grid(axis='y',color='#eee')
for sp in ('top','right'): ax.spines[sp].set_visible(False)
ax.set_ylabel('Capital (€), sin reinvertir'); ax.legend(frameon=False,fontsize=9,loc='upper left')
ax.set_title('Fin de mes en futuros del Tesoro con 50.000 € en IBKR: qué contrato rinde más\nContratos enteros, comisión IBKR + tasa CBOT + medio tick de spread por lado, P&L en euros',loc='left',fontsize=10.5)
fig.text(0.01,0.01,'Oct 2017 - 23 dic 2025; el último año queda reservado. Sin impuestos. Rechazado por el gate por poco (DSR 0,949). No es consejo de inversión.',fontsize=8,color='#666')
plt.tight_layout(rect=(0,0.03,0.93,1)); plt.savefig('/mnt/project-files/swing-backtest/productos_futuros_50k.png')
for s,n in (('ZF=F',2),('TN=F',1),('ZN=F',1),('ZT=F',2)):
    t=per[s]; net=(t.gross-t.cost)*n/1.12; e=net.cumsum(); print(s,n,'€/año',round(net.mean()*12),'peor op',round(net.min()),'maxdd',round((e-e.cummax()).min()),'nominal/capital',round(t.notional.mean()*n/1.12/CAP,1))
