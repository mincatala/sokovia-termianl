import numpy as np,pandas as pd
from math import erf,sqrt
d=pd.read_pickle('/tmp/vxs/m20.pkl'); X=d['X']; R=d['R']
src=open('/tmp/vxs/m20.py').read(); exec(src[src.index('def nw('):src.index('def pv(')])
Y=X.dropna(subset=['vix_exp']); Y=Y[Y.bd1>=5]
for a,b in (('2006','2011'),('2012','2026')):
    y=Y.loc[a:b]; bb,t=nw((y.vix_exp-y.f1).values,y[['prem']].values,22); print(a,b,'ΔF ~ prima estimada: β %.2f t %.2f; prima media %.2f pts'%(bb[1],t[1],y.prem.mean()))
a=R['Corto solo en contango (base>0)'].loc['2012':]; b=R['Corto VX siempre (VRP pura)'].loc['2012':]
rng=np.random.default_rng(3); n=len(a); blk=20; nb=n//blk+1; c=0
for _ in range(2000):
    ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; x,y=a.values[ix],b.values[ix]; c+=(x.mean()/x.std()-y.mean()/y.std())<=0
print('2012-2026 P(Sharpe contango ≤ siempre) %.3f'%(c/2000))
for k,r in R.items():
    r2=r*0.10; eq=(1+r2).cumprod(); print(k[:32].ljust(34),'al 10 %% del nocional: CAGR %.1f%% DD %.1f%%'%((eq.iloc[-1]**(252/len(r2))-1)*100,(eq/eq.cummax()-1).min()*100))
