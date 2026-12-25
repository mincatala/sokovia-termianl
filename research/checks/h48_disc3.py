import pandas as pd, numpy as np, sys
from scipy.stats import norm
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polywxmaker as P
M0,T=P.panel('pm_wx_test_markets','pm_wx_test_trades')
M=pd.read_parquet('/tmp/w/wx/M48.parquet').set_index('id'); ev=pd.read_parquet('/tmp/w/wx/ev48c.parquet')
EVg={k:g.sort_values('known') for k,g in ev.groupby('event')}
lg=lambda x:np.log(np.clip(x,1e-3,1-1e-3)/(1-np.clip(x,1e-3,1-1e-3)))
def pm_at(i,t):
    m=M.loc[i]; f=EVg.get(m.event)
    if f is None: return np.nan
    ff=f[f.known<=t]
    if not len(ff): return np.nan
    r=ff.iloc[-1]; lo=m.lo-0.5 if np.isfinite(m.lo) else -np.inf; hi=m.hi+0.5 if np.isfinite(m.hi) else np.inf
    return norm.cdf((hi-r.mu)/r.sig)-norm.cdf((lo-r.mu)/r.sig)
res=[]
for bk,band in {'all_03_60':(0.03,0.60)}.items():
    for dl in (0.01,0.03):
        F=P.fills(M0,T,band,dl); F=F[F.id.isin(M.index)]
        F['pm']=[pm_at(i,t) for i,t in zip(F.id,F.ts)]; F=F.dropna(subset=['pm'])
        F['half']=np.where(F.day<pd.Timestamp('2026-08-01'),'A','B')
        F['edge']=F.pm-F.q
        for m in (-9,0,0.03,0.05,0.10,0.15):
            g=F[F.edge>=m]
            res.append((dl,m,len(g),100*g.net.mean(),100*g[g.half=='A'].net.mean(),100*g[g.half=='B'].net.mean(),g.q.mean(),g.won.mean(),g.pm.mean()))
R=pd.DataFrame(res,columns=['delta','min model edge','fills','net c','Feb-Jul c','Aug-Dec c','mean bid','won','mean model p'])
print(R.round(3).to_string(index=False))
