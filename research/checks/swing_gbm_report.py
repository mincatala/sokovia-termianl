import sys,numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import btcintra as B, bt
from sklearn.inspection import permutation_importance
P=B.daily_perps(); idx=pd.DatetimeIndex(sorted(set().union(*[c.index for c,_ in P.values()])))
END=pd.Timestamp('2025-12-23',tz='UTC')   # holdout after this date is not looked at
def book(sigfn):
    raw,ex=[],[]
    for s,(c,fr) in P.items():
        c=c.reindex(idx); lr=np.log(c).diff(); vol=lr.rolling(60,min_periods=40).std()*np.sqrt(365)
        sig=sigfn(s,c)
        p=(sig*(0.4/vol).clip(upper=2.0)).where(c.notna().rolling(90).sum()>=90).iloc[::5].reindex(idx).ffill().fillna(0.0)
        cb=7.0 if s=='BTCUSDT' else 8.0
        r=bt.backtest(p,c.ffill(),cost_bps=cb,carry=fr.reindex(idx).fillna(0.0),delay=1,ppy=365)
        ret=c.ffill().pct_change().fillna(0.0)
        raw.append(r.pnl.reindex(idx).fillna(0)/6); ex.append((r.pnl-r.held.expanding().mean().shift(1).fillna(0)*ret).reindex(idx).fillna(0)/6)
    return sum(raw)[:END], sum(ex)[:END]
X,m=B.gbm_forecasts(P)
gb=lambda ls: (lambda s,c: (lambda pr: (np.sign(pr)*(pr.abs()>(7 if s=='BTCUSDT' else 8)*2/1e4)).clip(lower=None if ls else 0))(X[X.coin==s]['pred'].reindex(idx)))
S={'Tendencia 30 d (HB8)':book(lambda s,c: np.sign(np.log(c/c.shift(30))).clip(lower=0)),
   'Gradient boosting largo/fuera (HB10)':book(gb(False)),
   'Gradient boosting largo/corto (HB10)':book(gb(True)),
   'Siempre largo, mismo riesgo':book(lambda s,c: pd.Series(1.0,index=c.index))}
start=pd.Timestamp('2020-12-01',tz='UTC')
def stats(r):
    r=r[r.ne(0).idxmax():]; eq=(1+r).cumprod()
    return dict(ret=r.mean()*365, vol=r.std()*np.sqrt(365), sh=r.mean()/r.std()*np.sqrt(365), mdd=(eq/eq.cummax()-1).min())
rows=[]
for k,(raw,ex) in S.items():
    for lab,a,b in (('2020-23 (dentro de muestra GBM)','2020-01-01','2023-12-31'),('2024-25 (fuera de muestra GBM)','2024-01-01','2025-12-23')):
        s1=stats(raw[a:b]); s2=stats(ex[a:b]); rows.append(dict(estrategia=k,periodo=lab,**{f'{x}':s1[x] for x in s1},sh_exceso=s2['sh']))
T=pd.DataFrame(rows); print(T.round(2).to_string(index=False)); T.round(3).to_csv('/mnt/project-files/swing-backtest/resumen.csv',index=False)
yr=pd.DataFrame({k:raw.groupby(raw.index.year).apply(lambda r:(1+r).prod()-1) for k,(raw,ex) in S.items()}); print(yr.round(3))
# charts (light, static PNG; validated default slots 1-4)
C=['#257de0','#f47230','#00b894','#666666']; plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#999','axes.labelcolor':'#191919','xtick.color':'#666','ytick.color':'#666'})
fig,ax=plt.subplots(2,1,figsize=(11,8),dpi=110,gridspec_kw={'height_ratios':[3,1.3]},sharex=True)
for (k,(raw,ex)),col in zip(S.items(),C):
    r=raw[start:]; eq=(1+r).cumprod(); ax[0].plot(eq.index,eq.values,color=col,lw=2 if col!='#666666' else 1.5,ls='-' if col!='#666666' else '--',label=k)
    ax[1].plot(eq.index,(eq/eq.cummax()-1).values*100,color=col,lw=1.5,ls='-' if col!='#666666' else '--')
    short={'Tendencia 30 d (HB8)':('Tendencia 30 d',6),'Gradient boosting largo/fuera (HB10)':('GBM largo/fuera',0),'Gradient boosting largo/corto (HB10)':('GBM largo/corto',0),'Siempre largo, mismo riesgo':('Siempre largo',-8)}[k]
    ax[0].annotate(short[0],(eq.index[-1],eq.values[-1]),xytext=(6,short[1]),textcoords='offset points',color='#191919',fontsize=9,va='center')
for a in ax: a.axvspan(start,B.GBM_SPLIT,color='#000',alpha=0.04,lw=0); a.axvline(B.GBM_SPLIT,color='#999',lw=1); a.grid(axis='y',color='#eee')
ax[0].set_yscale('log'); ax[0].set_ylabel('Capital (1 = inicio, escala log)'); ax[1].set_ylabel('Caída desde máximo, %')
ax[0].text(start+pd.Timedelta(days=20),ax[0].get_ylim()[1]*0.8,'Entrenamiento del GBM (dentro de muestra)',color='#666',fontsize=9)
ax[0].text(B.GBM_SPLIT+pd.Timedelta(days=20),ax[0].get_ylim()[1]*0.8,'Fuera de muestra',color='#666',fontsize=9)
ax[0].legend(loc='upper left',bbox_to_anchor=(0,-1.55),ncol=2,frameon=False,fontsize=9)
ax[0].set_title('Backtest swing en 6 perps (BTC, ETH, SOL, XRP, BNB, DOGE), neto de costes y funding, hasta 23 dic 2025',loc='left',fontsize=12,color='#191919')
fig.text(0.01,0.005,'El último año (dic 2025 - nov 2026) queda reservado para el gate y no se muestra. No es consejo de inversión.',fontsize=8,color='#666')
plt.tight_layout(rect=(0,0.06,0.88,1)); plt.savefig('/mnt/project-files/swing-backtest/curvas.png'); plt.close()
# permutation importance on OOS 2024-2025
te=(X.index>=B.GBM_SPLIT)&(X.index<=END)&X[B.GBM_FEATS+['y']].notna().all(axis=1)
pi=permutation_importance(m,X.loc[te,B.GBM_FEATS].to_numpy(),X.loc[te,'y'].to_numpy(),n_repeats=10,random_state=0,scoring='r2')
imp=pd.Series(pi.importances_mean,index=B.GBM_FEATS).sort_values()
names={'r1':'Retorno 1 d','r7':'Retorno 7 d','r30':'Retorno 30 d','r90':'Retorno 90 d','vol30':'Volatilidad 30 d','vratio':'Vol 7 d / 90 d','d50':'Distancia a media 50','d200':'Distancia a media 200','rsi':'RSI 14','dd90':'Caída desde máximo 90 d','fund7':'Funding 7 d','btc30':'BTC 30 d','rank30':'Ranking 30 d entre monedas'}
fig,ax=plt.subplots(figsize=(8,5),dpi=110)
ax.barh([names[i] for i in imp.index],imp.values*100,color=['#257de0' if v>0 else '#bbbbbb' for v in imp.values],height=0.6)
ax.axvline(0,color='#999',lw=1); ax.set_xlabel('Pérdida de R² fuera de muestra al barajar la variable (×100)'); ax.grid(axis='x',color='#eee')
ax.set_title('Qué usa el gradient boosting (2024-25, fuera de muestra)',loc='left',fontsize=12)
plt.tight_layout(); plt.savefig('/mnt/project-files/swing-backtest/importancia.png'); plt.close()
ic=X.loc[te].pred.rank().corr(X.loc[te].y.rank()); print('OOS IC',round(ic,3)); print(imp.round(5))
