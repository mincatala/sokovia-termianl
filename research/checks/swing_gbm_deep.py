import sys,numpy as np,pandas as pd
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import btcintra as B, bt
pd.set_option('display.width',200)
P=B.daily_perps(); idx=pd.DatetimeIndex(sorted(set().union(*[c.index for c,_ in P.values()])))
END=pd.Timestamp('2025-12-23',tz='UTC'); S0=B.GBM_SPLIT
X,m=B.gbm_forecasts(P)
def run(cost_mult=1.0, legs='both'):
    out={}
    for s,(c,fr) in P.items():
        c=c.reindex(idx); pr=X[X.coin==s]['pred'].reindex(idx); cb=(7 if s=='BTCUSDT' else 8)
        sig=np.sign(pr)*(pr.abs()>cb*2/1e4)
        if legs=='long': sig=sig.clip(lower=0)
        if legs=='short': sig=sig.clip(upper=0)
        vol=np.log(c).diff().rolling(60,min_periods=40).std()*np.sqrt(365)
        p=(sig*(0.4/vol).clip(upper=2.0)).iloc[::5].reindex(idx).ffill().fillna(0.0)
        r=bt.backtest(p,c.ffill(),cost_bps=cb*cost_mult,carry=fr.reindex(idx).fillna(0.0),delay=1,ppy=365)
        out[s]=r
    return out
def st(x):
    x=x[S0:END]; eq=(1+x).cumprod(); return pd.Series(dict(ret=x.mean()*365,vol=x.std()*np.sqrt(365),sharpe=x.mean()/x.std()*np.sqrt(365),maxdd=(eq/eq.cummax()-1).min()))
base=run()
port=sum(r.pnl.reindex(idx).fillna(0) for r in base.values())/6
print('== OOS 2024-01-01 a 2025-12-23, cartera 1/6 cada moneda ==')
print(st(port).round(3))
print('\n== por moneda (cada una sola) ==')
rows={}
for s,r in base.items():
    pn=r.pnl.reindex(idx).fillna(0); h=r.held.reindex(idx)[S0:END]
    rows[s]=pd.concat([st(pn),pd.Series(dict(largo_pct=(h>0).mean(),corto_pct=(h<0).mean(),coste_anual=r.cost.reindex(idx)[S0:END].sum()/2,funding_anual=r.carry.reindex(idx)[S0:END].sum()/2))])
print(pd.DataFrame(rows).T.round(3))
print('\n== patas ==')
for lg in ('long','short'):
    o=run(legs=lg); print(lg, st(sum(r.pnl.reindex(idx).fillna(0) for r in o.values())/6).round(3).to_dict())
print('\n== costes x0, x1, x2, x3 ==')
for k in (0,1,2,3):
    o=run(cost_mult=k); print(k, st(sum(r.pnl.reindex(idx).fillna(0) for r in o.values())/6).round(3).to_dict())
print('\n== por semestre ==')
p=port[S0:END]; print(p.groupby([p.index.year,(p.index.month-1)//6]).apply(lambda r:pd.Series(dict(ret=(1+r).prod()-1,sharpe=r.mean()/r.std()*np.sqrt(365)))).unstack().round(3))
print('\n== decisiones cada 5 dias: acierto de signo ==')
H=X[(X.index>=S0)&(X.index<=END)].dropna(subset=['pred','y'])
H=H[H.index.isin(idx[::5])]; act=H[H.pred.abs()>16/1e4]
print('n',len(act),'acierto',round((np.sign(act.pred)==np.sign(act.y)).mean(),3),'largos',(act.pred>0).mean().round(3))
print('acierto largos',round((act[act.pred>0].y>0).mean(),3),'acierto cortos',round((act[act.pred<0].y<0).mean(),3))
print('\n== rotacion: cambios de signo por moneda y año (OOS) ==')
print(np.mean([ (np.sign(r.held.reindex(idx)[S0:END]).diff().abs()>0).sum()/2 for r in base.values()]))
