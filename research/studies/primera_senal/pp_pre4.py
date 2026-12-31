# Placebo: same trades with the mean removed (zero edge) -> what the prop structure alone gives
import pandas as pd,numpy as np
C=pd.read_pickle('/tmp/ps2/preC.pkl')
src=open('/tmp/res/ps_prop2.py').read().split('FIRMS=')[0];exec(src)
r=C['r'];s=C['s'];on=(s!=0).values;CB=1.8e-4;NOT=54200;COST=3.72
pnl=((r.values+CB*on)*NOT-COST*on);m=pnl[on].mean();pnl=np.where(on,pnl-m,0);mae=np.minimum(C['mae'].values*NOT-COST*on-np.where(on,m,0),pnl)
exec('FIRMS='+open('/tmp/res/ps_prop2.py').read().split('FIRMS=')[1].split('H=252')[0])
H=252;NP=2000;pool=np.arange(len(pnl));out=[]
for nc in [3,4,8]:
  I=paths(pool,H*3,P=NP)
  for firm,(fe,ff,fee,act) in FIRMS.items():
    yr=[]
    for p in range(NP):
      seq=I[p];d=0;cost=0;cash=0
      while d<H:
        ok,dd=fe(nc,seq[d:H]);cost+=fee(dd);d+=dd
        if ok and d<H:
          cost+=act;pd_,npy,dl,sv=ff(nc,seq[d:H]);cash+=pd_;d+=dl
          if sv:break
      yr.append(cash-cost)
    yr=np.array(yr);out.append(dict(firm=firm,nc=nc,net=round(yr.mean()),med=round(np.median(yr)),ppos=round(100*(yr>0).mean(),1)));print(out[-1])
pd.to_pickle(pd.DataFrame(out),'/tmp/ps2/prop_placebo.pkl')
