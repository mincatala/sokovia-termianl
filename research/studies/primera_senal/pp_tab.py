import sys;sys.path.insert(0,'/tmp/res')
from pp_pre import stats
import pandas as pd,numpy as np
T=pd.read_pickle('/tmp/ps2/trades.pkl');R=pd.read_pickle('/tmp/ps2/stops.pkl')
r,s=T['MNQ'];rn=r-1.8e-4*(s!=0)
r2,s2=T['MES'];rm=r2-1.8e-4*(s2!=0)
rows={'Original':(rn,s),'Stop 1 %':(R['stop 1%'],s),'Només llargs':(rn.where(s==1,0),s.where(s==1,0)),'Només curts (dies de curt)':(rn.where(s==-1,0),s.where(s==-1,0)),'MES (S&P 500)':(rm,s2)}
for k,(x,y) in rows.items():
  st=stats(x,y);st2=stats(x['2025':],y['2025':]);print(k,st,'| 2025-26 SR',st2.get('sr'))
# MC A and C, 1x 3x 5x
C=pd.read_pickle('/tmp/ps2/preC.pkl')['r'].values
rng=np.random.default_rng(7);n=252;Pn=10000
for nm,x in [('A 2019-26',R['stop 1%'].values),('C 2006-26',C),('D 2006-19',pd.read_pickle('/tmp/ps2/preC.pkl')['r'][:'2019-05-03'].values)]:
  st=rng.integers(len(x),size=(Pn,(n+4)//5));B=x[((st[:,:,None]+np.arange(5)).reshape(Pn,-1)[:,:n])%len(x)]
  for L in [1,3,5,8]:
    E=np.cumprod(1+L*B,axis=1);dd=(E/np.maximum.accumulate(E,axis=1)-1).min(1)
    print(nm,L,'x med',round((np.median(E[:,-1])-1)*100,1),'p5',round((np.quantile(E[:,-1],.05)-1)*100,1),'P(loss)',round((E[:,-1]<1).mean()*100,1),'P(DD>25)',round((dd<-.25).mean()*100,1),'P(DD>50)',round((dd<-.5).mean()*100,1))
