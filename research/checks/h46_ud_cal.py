import pandas as pd, numpy as np, statsmodels.api as sm
from scipy.stats import norm
G=pd.read_parquet('/tmp/w/ud_x0.parquet'); G=G[G.era=='twap'].copy()
G['per']=np.where(G.start<'2026-10-16','disc',np.where(G.start<'2026-12-01','conf','test'))
for per,g in G.groupby('per'):
    if per=='test': continue
    L=np.log(g.f0/(1-g.f0)).clip(-6,6); r=sm.Logit(g.up.values,sm.add_constant(L.values)).fit(disp=0)
    print(per,len(g),'logit(up) = %.3f + %.3f*logit(f0)  (slope 1 = calibrated)'%tuple(r.params),'Brier f0 %.4f'%((g.f0-g.up)**2).mean())
    g['b']=pd.cut(g.f0,[0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]); print('   ',{str(k):'%.3f/%.3f n%d'%(x.f0.mean(),x.up.mean(),len(x)) for k,x in g.groupby('b')})
