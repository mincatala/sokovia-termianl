import pandas as pd, numpy as np
U=pd.read_parquet('/tmp/sokodb/hist/pm_updown5.parquet'); U=U[U.up.notna()].sort_values(['asset','start'])
U['prev']=U.groupby('asset').up.shift(1); U['gap']=U.groupby('asset').start.diff().dt.total_seconds()
U['prev2']=U.groupby('asset').up.shift(2)
V=U[(U.gap==300)&U.prev.notna()].copy()
V['era']=np.where(V.start<'2026-08-07','spot','twap')
V['mo']=V.start.dt.strftime('%y-%m')
t=V.groupby(['mo','asset']).apply(lambda g:g[g.prev==0].up.mean()-g[g.prev==1].up.mean()).unstack()
print('P(up|prev down) - P(up|prev up), by month (positive = reversal); se per cell ~0.009'); print((100*t).round(1).to_string())
# same direction as previous ptb change? use ptb/final: Chainlink return of previous window magnitude
V['r_prev']=np.log(U.final/U.ptb).groupby(U.asset).shift(1).reindex(V.index)
print(V.groupby('era').r_prev.apply(lambda x:x.notna().mean()))
