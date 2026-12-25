import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np
E=pd.read_parquet('/tmp/w/h45_E25.parquet'); tr=pd.read_parquet('/tmp/w/h45_tr25.parquet')
mid=E.t.median(); A,B=E[E['T']<mid].copy(),E[E.t>mid].copy()
beta=P.blend_fit(A); A['P']=P.blend(A,beta); B['P']=P.blend(B,beta)
def stats(F):
    mk=F.groupby('id').net.sum()
    day=F.assign(d=F.t//86400).groupby('d').net.sum()*10   # $ per day at $10 per fill
    se=mk.std()*np.sqrt(len(mk))/len(F)
    return 'fills %5d mkts %4d net %+.2fc (se %.2f) $/day %+.1f daySR %.2f'%(len(F),len(mk),100*F.net.mean(),100*se,day.mean(),day.mean()/day.std()*np.sqrt(365))
for every in (3600,):
  for th in (0.03,0.04,0.06,0.08):
    for nm,D in (('A',A),('B',B)):
        F=P.fills(D,tr,th,every_s=every)
        print('every %ds th %.2f %s signals %5d %s | %s'%(every,th,nm,F.attrs['signals'],stats(F),' '.join(f'{k}:{100*g.net.mean():+.1f}({len(g)})' for k,g in F.groupby('asset'))))
