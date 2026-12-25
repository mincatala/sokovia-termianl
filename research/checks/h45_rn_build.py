import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np, time, pickle
O=pd.read_parquet('/tmp/sokodb/hist/deribit_opt.parquet')
t0=time.time(); G=P.smile_grid(O); print('grid',len(G),'%.0fs'%(time.time()-t0),flush=True)
pickle.dump(G,open('/tmp/w/smile25.pkl','wb'))
E=pd.read_parquet('/tmp/w/h45_E25.parquet'); m,_=P.tape('pm_crypto_markets','pm_crypto_trades')
t0=time.time(); E=P.add_rn(E,m,G); print('rn %.0fs'%(time.time()-t0), E[E.asset.isin(['BTC','ETH'])].rn.notna().mean())
# DVOL-based vol: annualised 30d IV as hourly variance, known at hour close
D=pd.read_parquet('/tmp/sokodb/hist/deribit_dvol.parquet')
E['dvol']=np.nan
for a in ('BTC','ETH'):
    d=D[D.sym==a].sort_values('ts'); ts=P._secs(d.ts); k=(E.asset==a).values
    i=np.searchsorted(ts,E.t.values[k],side='right')-1
    E.loc[k,'dvol']=np.where(i>=0,d.dvol.values[np.maximum(i,0)],np.nan)
E.to_parquet('/tmp/w/h45_E25rn.parquet')
