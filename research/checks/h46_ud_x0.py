import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np
from scipy.stats import norm
U=pd.read_parquet('/tmp/sokodb/hist/pm_updown5.parquet'); U=U[U.up.notna()].sort_values(['asset','start']).reset_index(drop=True)
U['t0']=P.secs(U.start)
out=[]
for a in ('BTC','ETH','SOL','XRP'):
    t,c,v,tb=P.spot1s(a); g=U[U.asset==a].copy()
    def at(ts):
        i=np.searchsorted(t,ts,'right')-1; return np.where((i>=0)&(t[np.maximum(i,0)]>=ts-2),c[np.maximum(i,0)],np.nan)
    def twap(ts):  # mean of 1s closes over (ts-60, ts]
        cs=np.r_[0,np.cumsum(c)]; i=np.searchsorted(t,ts,'right'); j=np.searchsorted(t,ts-60,'right'); return np.where(i-j>=50,(cs[i]-cs[j])/np.maximum(i-j,1),np.nan)
    tw=g.start>='2026-08-07'
    g['b0']=np.where(tw,twap(g.t0.values),at(g.t0.values)); g['b1']=np.where(tw,twap(g.t0.values+300),at(g.t0.values+300))
    g['bn']=at(g.t0.values)    # spot at t0 (what a trader sees)
    lc=np.log(c); cum=np.r_[0,np.cumsum(np.diff(lc)**2)]; i0=np.searchsorted(t,g.t0.values,'right')-1; j=np.maximum(i0-1800,0)
    g['s1']=np.sqrt((cum[i0]-cum[j])/np.maximum(i0-j,1))
    g['basis']=np.log(g.final/g.b1)          # chainlink/binance at window end (known at end)
    g['basis_est']=g.basis.shift(1).rolling(12,min_periods=6).median()
    g['x0']=np.log(g.bn/g.ptb)+g.basis_est   # where spot stands vs price to beat at t0, in chainlink units
    out.append(g)
G=pd.concat(out); G=G[G.ptb.notna()&G.x0.notna()&G.s1.notna()]
G['era']=np.where(G.start<'2026-08-07','spot','twap')
# fair at t0: spot era: Phi(x0/(s*sqrt(300))); twap era: end TWAP variance ~ s^2*(300-40) , start already fixed
G['f0']=np.where(G.era=='spot',norm.cdf(G.x0/(G.s1*np.sqrt(300))),norm.cdf(G.x0/(G.s1*np.sqrt(260))))
G['mo']=G.start.dt.strftime('%y-%m')
print('basis noise: sd of (ln final/binance_end - est) by era/asset'); print(G.assign(e=G.basis-G.basis_est).groupby(['era','asset']).e.std().unstack().mul(1e4).round(2))
print('\nBrier vs 0.5 (0.25) and accuracy of fair-at-open, by month')
for (mo),g in G.groupby('mo'):
    print(mo, ' '.join(f"{a}: B {((x.f0-x.up)**2).mean():.4f} |f0-.5| {np.abs(x.f0-.5).mean():.3f}" for a,x in g.groupby('asset')))
G.to_parquet('/tmp/w/ud_x0.parquet')
