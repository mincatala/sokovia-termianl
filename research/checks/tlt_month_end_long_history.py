import numpy as np,pandas as pd,warnings,json;warnings.filterwarnings('ignore')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
M={'DGS3MO':0.25,'DGS6MO':0.5,'DGS1':1,'DGS2':2,'DGS3':3,'DGS5':5,'DGS7':7,'DGS10':10,'DGS20':20,'DGS30':30}
Y=pd.concat({s:pd.read_csv(f'/tmp/opt/fred/{s}.csv',index_col=0,parse_dates=True).iloc[:,0].apply(pd.to_numeric,errors='coerce') for s in M},axis=1).dropna(how='all')/100
Y=Y[:'2025-12-23']
idx=Y.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
fe=pd.Series(k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values,index=idx)
bill=Y['DGS3MO'].fillna(Y['DGS1'])
R={}
for s,m in M.items():
    y=Y[s]; y0=y.shift(1); dy=y.diff()
    D=(1-(1+y0/2)**(-2*m))/y0; C=D**2   # rough convexity
    R[s]=(y0/252 - D*dy + 0.5*C*dy**2) - bill.shift(1)/252
R=pd.DataFrame(R)
win=fe<=3
rows=[]
for a,b in (('1962','1979'),('1980','1989'),('1990','1999'),('2000','2009'),('2010','2017'),('2018','2025')):
    r=R[a:b]; w=win[a:b]; row={'periodo':f'{a}-{b}'}
    for s in M:
        x=r[s].dropna()
        if len(x)<500: row[s]='—'; continue
        i,o=x[w.reindex(x.index)],x[~w.reindex(x.index)]
        t=(i.mean()-o.mean())/np.sqrt(i.var()/len(i)+o.var()/len(o))
        row[s]=f"{(i.mean()-o.mean())*1e4:+.1f} (t {t:+.1f})"
    rows.append(row)
T=pd.DataFrame(rows).set_index('periodo'); T.columns=['3m','6m','1a','2a','3a','5a','7a','10a','20a','30a']
print('Exceso diario en los 3 últimos días vs resto (pb/día, t), bonos a la par a partir de tipos de la Fed'); print(T.to_string())
T.to_csv('/mnt/project-files/swing-backtest/fin_de_mes_por_plazo_1962_2025.csv')
# per-trade 3-day excess, risk-adjusted per maturity, 1990-2025 and 1962-1989
for a,b in (('1962','1989'),('1990','2025')):
    out={}
    for s in M:
        r=R[s][a:b].dropna(); w=win.reindex(r.index)
        tr=r[w].groupby(r[w].index.to_period('M')).sum()
        if len(tr)<60: continue
        out[s]=f"{tr.mean()*1e4:+.1f}pb Sharpe {tr.mean()/tr.std()*np.sqrt(12):+.2f}"
    print(a,b,out)
# yahoo futures 2000-2025 at 50k
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
    f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; return f[~f.index.duplicated(keep='last')]
fd=pd.read_parquet('/mnt/project-files/research-hist/fred_daily.parquet'); eu=fd[fd.sid=='DEXUSEU'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
SPEC={'ZF=F':('2 futuros ZF (5 años)',1000,3.906,0.80,2),'ZN=F':('1 futuro ZN (10 años)',1000,7.8125,0.80,1),'ZB=F':('1 futuro ZB (30 años)',1000,15.625,0.87,1)}
CAP=50000
fig,ax=plt.subplots(figsize=(11,6),dpi=110); cols=['#257de0','#00b894','#f47230']
print('\nFuturos 2000-09 a 2025-12-23, 50.000 €')
for (s,(lab,mult,half,fee,n)),c in zip(SPEC.items(),cols):
    f=load(s)[:'2025-12-23']; ii=f.index; kk=pd.Series(np.arange(len(ii)),index=ii); fe2=kk.groupby(ii.to_period('M')).transform('count').values-kk.groupby(ii.to_period('M')).cumcount().values
    rows=[]
    for i in np.where(fe2==4)[0]:
        j=i+3
        if j>=len(f) or fe2[j]!=1: continue
        usd=n*((f.c.iloc[j]-f.c.iloc[i])*mult-2*(half+fee+0.87)); fx=eu.asof(ii[i]); fx=fx if fx==fx else 1.0   # pre-1999 n/a
        rows.append((ii[j],usd/fx))
    p=pd.Series(dict(rows)); e=CAP+p.cumsum()
    by=p.groupby(p.index.year).sum()
    print(f"{lab}: {len(p)} ops, €/año {p.mean()*12:+.0f}, Sharpe {p.mean()/p.std()*np.sqrt(12):.2f}, años positivos {(by>0).sum()}/{len(by)}, peor año {by.min():+.0f} ({by.idxmin()}), max dd {(e-e.cummax()).min():+.0f}, por tramos "+
          ', '.join(f"{a[:4]}-{b[2:4]} {(lambda q:q.mean()/q.std()*np.sqrt(12))(p[a:b]):.2f}" for a,b in (('2000','2008'),('2009','2016'),('2017','2025'))))
    e=pd.concat([pd.Series([CAP],index=[p.index[0]-pd.Timedelta(days=30)]),e])
    ax.step(e.index,e.values,where='post',color=c,lw=2,label=lab)
    ax.annotate(f"{e.iloc[-1]-CAP:+,.0f} €".replace(',','.'),(e.index[-1],e.iloc[-1]),xytext=(6,0),textcoords='offset points',fontsize=9,va='center')
ax.axhline(CAP,color='#bbb',lw=0.8); ax.grid(axis='y',color='#eee')
for sp in ('top','right'): ax.spines[sp].set_visible(False)
ax.set_ylabel('Capital (€), sin reinvertir'); ax.legend(frameon=False,fontsize=9,loc='upper left')
ax.set_title('Fin de mes en futuros del Tesoro, 2000-2025, 50.000 € en IBKR\nComprar al cierre 4 días hábiles antes de fin de mes, vender al cierre del último día · costes IBKR + CBOT + medio tick',loc='left',fontsize=10.5)
fig.text(0.01,0.01,'Sep 2000 - 23 dic 2025 (antes de 1999 el cambio EUR/USD no existe: P&L en $ hasta ene 1999). Sin impuestos. Último año reservado. No es consejo de inversión.',fontsize=7.5,color='#666')
plt.tight_layout(rect=(0,0.03,0.93,1)); plt.savefig('/mnt/project-files/swing-backtest/futuros_2000_2025.png')

# long yield-based chart, equal risk (scaled to 10y vol), 1977-2025
fig,ax=plt.subplots(figsize=(11,6),dpi=110)
ref=None
for (s_,lab),c in zip([('DGS2','2 años'),('DGS5','5 años'),('DGS10','10 años'),('DGS30','30 años')],['#257de0','#f47230','#00b894','#6a4ce2']):
    r=R[s_]['1977-03':].dropna(); w=win.reindex(r.index); tr=r[w].groupby(r[w].index.to_period('M')).sum()
    tr=tr-0.0   # costs ignored here (yield model)
    if ref is None: ref=R['DGS10']['1977-03':].dropna(); w10=win.reindex(ref.index); ref=ref[w10].groupby(ref[w10].index.to_period('M')).sum().std()
    tr=tr*(ref/tr.std()); e=(1+tr).cumprod(); e.index=e.index.to_timestamp()
    ax.plot(e.index,e.values,color=c,lw=2,label=f'{lab} (Sharpe 1990-2025 {(lambda q:q.mean()/q.std()*np.sqrt(12))(tr["1990":]):.2f})')
ax.set_yscale('log'); ax.grid(axis='y',color='#eee')
for sp_ in ('top','right'): ax.spines[sp_].set_visible(False)
ax.axvspan(pd.Timestamp('1977-03-01'),pd.Timestamp('1990-01-01'),color='#000',alpha=0.04,lw=0)
ax.text(pd.Timestamp('1978-01-01'),ax.get_ylim()[1]*0.85,'Antes de 1990: sin efecto claro',fontsize=9,color='#666')
ax.set_ylabel('Capital (1 = 1977, escala log)'); ax.legend(frameon=False,fontsize=9,loc='upper left',bbox_to_anchor=(0,0.93))
ax.set_title('Fin de mes por plazo, 1977-2025: rendimiento en exceso de las letras, mismo riesgo para todos los plazos\nBonos a la par reconstruidos con los tipos diarios de la Fed; sin costes de ejecución',loc='left',fontsize=10.5)
fig.text(0.01,0.01,'Hasta 23 dic 2025; el último año queda reservado. Modelo de tipos, no precios negociados. No es consejo de inversión.',fontsize=8,color='#666')
plt.tight_layout(rect=(0,0.03,1,1)); plt.savefig('/mnt/project-files/swing-backtest/fin_de_mes_por_plazo_1977_2025.png')
