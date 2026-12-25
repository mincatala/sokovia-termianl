import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np
E=pd.read_parquet('/tmp/w/h45_E25rn.parquet'); E=E[E.rn.notna()].copy()
tr=pd.read_parquet('/tmp/w/h45_tr25.parquet')
mid=E.t.median(); iA=(E['T']<mid).values; iB=(E.t>mid).values
E['P']=E.rn
def st(F):
    if not len(F): return 'none'
    mk=F.groupby('id').net.sum(); return 'n %5d mk %4d net %+.2fc (se %.2f)'%(len(F),len(mk),100*F.net.mean(),100*mk.std()*np.sqrt(len(mk))/len(F))
for th in (0.03,0.05,0.08,0.12):
    for kw,lab in (({},'delay60 lim1c'),({'delay':300},'delay300'),({'limit':0.0},'lim0'),({'window':600},'win10m')):
        print('raw rn th %.2f %-14s A: %s  B: %s'%(th,lab,st(P.fills(E[iA],tr,th,every_s=3600,**kw)),st(P.fills(E[iB],tr,th,every_s=3600,**kw))))
F=P.fills(E,tr,0.05,every_s=3600); F['mo']=pd.to_datetime(F.t,unit='s').dt.strftime('%m')
print('th .05 by month', ' '.join(f'{k}:{100*g.net.mean():+.1f}({len(g)})' for k,g in F.groupby('mo')))
print('th .05 by asset', ' '.join(f'{k}:{100*g.net.mean():+.1f}({len(g)})' for k,g in F.groupby('asset')))
F['tb']=pd.cut(F.tau,[6,12,24,48,96,168]); print('by tau', {str(k):'%+.1f(%d)'%(100*g.net.mean(),len(g)) for k,g in F.groupby('tb')})
F['qb']=pd.cut(F.q,[0,.1,.3,.7,.9,1]); print('by price', {str(k):'%+.1f(%d)'%(100*g.net.mean(),len(g)) for k,g in F.groupby('qb')})
F['side']=np.where(F.P>F.q,'x','x'); 
m,_=P.tape('pm_crypto_markets','pm_crypto_trades'); F['kind']=np.where(np.isinf(m.hi.reindex(F.id).values),'above',np.where(m.lo.reindex(F.id).values<=0,'below','range'))
print('by kind', ' '.join(f'{k}:{100*g.net.mean():+.1f}({len(g)})' for k,g in F.groupby('kind')))
F.to_parquet('/tmp/w/rn_F05.parquet')
