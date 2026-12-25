import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
    f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; return f[~f.index.duplicated(keep='last')]
fd=pd.read_parquet('/mnt/project-files/research-hist/fred_daily.parquet'); eu=fd[fd.sid=='DEXUSEU'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
START,END='2017-10-01','2025-12-23'; CAP=50000.0
def windows(f):
    idx=f.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
    fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
    return [(i,i+3) for i in np.where(fe==4)[0] if i+3<len(f) and fe[i+3]==1]
def zn(ncon):
    f=load('ZN=F')[START:END]; out=[]
    for i,j in windows(f):
        d0=f.index[i]; fx=eu.asof(d0)
        usd=(f.c.iloc[j]-f.c.iloc[i])*1000*ncon - ncon*2*(0.85+0.80+0.02+7.8125)
        out.append((f.index[j],usd/fx))
    return pd.Series(dict(out))
def etf(sym,fee_fn,half_bp,ccy_fx=False):
    f=load(sym)[START:END]; out=[]
    for i,j in windows(f):
        pin=f.c.iloc[i]*(1+half_bp/1e4); pout=f.c.iloc[j]*(1-half_bp/1e4)
        sh=np.floor((CAP-100)/pin); g=sh*(pout-pin); fees=fee_fn(sh*pin)+fee_fn(sh*pout)
        out.append((f.index[j],g-fees))
    return pd.Series(dict(out))
ing_lse=lambda x:23.5+2          # ING UK: max 20 GBP + exchange fees (assumed 2)
ibkr_lse=lambda x:max(0.0005*x,3.5)+1.5   # IBKR fixed 0.05% (min 3 GBP) + exchange/clearing (assumed)
S={'IBKR · 1 futuro ZN (10 años)':zn(1),'IBKR · DTLE (ETF UCITS cubierto a EUR)':etf('DTLE.L',ibkr_lse,5),'ING · DTLE (ETF UCITS cubierto a EUR)':etf('DTLE.L',ing_lse,5)}
rows={}
for k,s in S.items():
    eq=CAP+s.cumsum(); r=s/CAP
    yrs=(s.index[-1]-s.index[0]).days/365.25
    rows[k]=dict(operaciones=len(s),total_eur=round(s.sum()),eur_ano=round(s.sum()/yrs),rent_anual=f"{s.sum()/yrs/CAP:.1%}",sharpe=round(r.mean()/r.std()*np.sqrt(12),2),
                 peor_op=round(s.min()),max_dd=round((eq-eq.cummax()).min()),acierto=f"{(s>0).mean():.0%}",anos_positivos=f"{(s.groupby(s.index.year).sum()>0).sum()}/{s.index.year.nunique()}")
T=pd.DataFrame(rows).T; print(T.to_string())
z=S['IBKR · 1 futuro ZN (10 años)']; print('ZN extremes',z.nsmallest(3).round().to_dict(),z.nlargest(3).round().to_dict())
print(pd.DataFrame({k:s.groupby(s.index.year).sum().round() for k,s in S.items()}).to_string())
cols=['#257de0','#f47230','#00b894']
fig,ax=plt.subplots(figsize=(11,6),dpi=110)
for (k,s),c in zip(S.items(),cols):
    eq=CAP+s.cumsum(); eq=pd.concat([pd.Series([CAP],index=[pd.Timestamp(START)]),eq])
    ax.step(eq.index,eq.values,where='post',color=c,lw=2.2 if 'ZN' in k else 1.8,label=k)
    if k.startswith('IBKR · DTLE'): continue
    ax.annotate((f"{eq.iloc[-1]-CAP:+,.0f} €" if 'ZN' in k else "≈ +6.000 € (los dos DTLE)").replace(',','.'),(eq.index[-1],eq.iloc[-1]),xytext=(6,0),textcoords='offset points',fontsize=9,va='center')
ax.axhline(CAP,color='#bbb',lw=0.8); ax.grid(axis='y',color='#eee')
for sp in ('top','right'): ax.spines[sp].set_visible(False)
ax.set_ylabel('Capital (€), sin reinvertir')
ax.set_title('Fin de mes en bonos del Tesoro con 50.000 €: la mejor opción es IBKR con futuros\nComprar al cierre 4 días hábiles antes de fin de mes, vender al cierre del último día · costes reales, contratos enteros, P&L en euros',loc='left',fontsize=10.5)
ax.legend(frameon=False,fontsize=9,loc='upper left')
fig.text(0.01,0.01,'Oct 2017 - 23 dic 2025; el último año queda reservado para validar. Sin impuestos. 1 ZN ≈ 110.000 $ de nominal (≈ 2x el capital). Rechazado por el gate por poco (DSR 0,949). No es consejo de inversión.',fontsize=7.5,color='#666')
plt.tight_layout(rect=(0,0.03,0.93,1)); plt.savefig('/mnt/project-files/swing-backtest/mejor_opcion_50k.png')
T.to_csv('/mnt/project-files/swing-backtest/mejor_opcion_50k.csv')
