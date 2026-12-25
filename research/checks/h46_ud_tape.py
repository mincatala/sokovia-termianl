import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np
m,tr=P.tape('pm_ud_s2','pm_ud_s2_trades')
U=pd.read_parquet('/tmp/sokodb/hist/pm_updown5.parquet').set_index('id')
tr['fee_rate']=U.fee_rate.reindex(tr.id).fillna(0).values; tr['fee_exp']=U.fee_exp.reindex(tr.id).fillna(1).values
out=[]
for a,g in tr.groupby('asset'):
    S=P.spot1s(a,[f'2026-{k:02d}' for k in range(7,13)])
    W=P.window_frame(a,S)
    p,tau=P.fair_twap(g,W,S)
    g=g.copy(); g['fair']=p; g['tau']=tau; g['ptb']=W.ptb.reindex(g.id).values
    out.append(g)
T=pd.concat(out).sort_values(['id','t','n'],ascending=[True,True,False]).reset_index(drop=True)
T['pu_prev']=T.groupby('id').pu.shift(1)
T.to_parquet('/tmp/w/ud_T2.parquet')
print(len(T), T.id.nunique(), 'in-window with fair', T.fair.notna().sum())
print(T.groupby('asset').agg(trades=('t','size'),mk=('id','nunique'),usd=('usd','sum')))
print('trades by seconds since open:', T.el.describe(percentiles=[.05,.25,.5,.75,.95]).round(0).to_dict())
