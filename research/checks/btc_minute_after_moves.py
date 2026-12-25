import numpy as np,pandas as pd
d=pd.read_parquet('/mnt/project-files/research-hist/binance_spot_1m.parquet'); d=d[d.sym=='BTC'].set_index('ts').c.sort_index()
d=d[~d.index.duplicated()]
lr=np.log(d).diff(); sig=lr.rolling(1440,min_periods=500).std().shift(1)
for L in [1,5,15]:
  past=np.log(d/d.shift(L)); z=past/(sig*np.sqrt(L))
  for H in [5,15,60]:
    fwd=np.log(d.shift(-H-1)/d.shift(-1))*1e4   # enter one minute later
    X=pd.DataFrame({'z':z,'f':fwd,'P':np.where(d.index<'2025-12-01','A','B')}).dropna()
    X['b']=pd.cut(X.z,[-99,-4,-3,-2,2,3,4,99])
    t=X.groupby(['b','P']).f.agg(['mean','count']).unstack()
    print(f'L={L}m H={H}m'); print(t.round(1).to_string())
