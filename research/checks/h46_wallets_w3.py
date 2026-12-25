import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np
W=pd.read_parquet('/tmp/w/W.parquet')
g=W.groupby(['wallet','per']).agg(pnl=('pnl','sum'),mk=('id','nunique'),usd=('usd','sum')).unstack().fillna(0)
tot=W.groupby('wallet').agg(pnl=('pnl','sum'),mk=('id','nunique'),usd=('usd','sum'))
smart=tot[(tot.mk>=300)&(g['pnl']['A']>0)&(g['pnl']['B']>0)].sort_values('pnl',ascending=False)
print('smart wallets (>=300 markets, + in both periods):',len(smart), ' their PnL $%.0f on $%.0f'%(smart.pnl.sum(),smart.usd.sum()))
SM=set(smart.index[:15])
W['grp']=np.where(W.wallet.isin(SM),'top15',np.where(W.wallet.isin(tot[tot.mk>=100].index),'active','retail'))
# direction: +1 if position gains when price goes up
W['dirn']=np.where(W['first']==W.buy,1,-1)
for a in ('BTC','ETH'):
    t,c,v,tb=P.spot1s(a,[f'2026-{k:02d}' for k in range(8,13)]); lc=np.log(c)
    k=(W.asset==a).values; tt=W.t.values[k]
    def lr(d0,d1):
        i0=np.searchsorted(t,tt+d0,'right')-1; i1=np.searchsorted(t,tt+d1,'right')-1; return lc[i1]-lc[i0]
    cum=np.r_[0,np.cumsum(np.diff(lc)**2)]; i=np.searchsorted(t,tt,'right')-1; j=np.maximum(i-1800,0); s=np.sqrt((cum[i]-cum[j])/np.maximum(i-j,1))
    for nm,(d0,d1) in {'r_m10_m3':(-10,-3),'r_m3_0':(-3,0),'r_0_3':(0,3),'r_3_10':(3,10),'r_10_60':(10,60)}.items():
        W.loc[k,nm]=lr(d0,d1)/s*W.dirn.values[k]     # signed by trade direction, in 1-second sigma units
W.to_parquet('/tmp/w/W3.parquet')
pd.set_option('display.width',220)
def prof(x):
    return pd.Series({'trades':len(x),'$/trade':x.usd.mean(),'ROI %':100*x.pnl.sum()/x.usd.sum(),'buy %':100*x.buy.mean(),
      'el<0 %':100*(x.el<0).mean(),'el 0-60':100*((x.el>=0)&(x.el<60)).mean(),'el 60-240':100*((x.el>=60)&(x.el<240)).mean(),'el 240-300':100*((x.el>=240)&(x.el<300)).mean(),
      'px<.1|>.9 %':100*((x.price<.1)|(x.price>.9)).mean(),'px .4-.6 %':100*((x.price>=.4)&(x.price<=.6)).mean(),
      'spot -10..-3s':x.r_m10_m3.mean(),'spot -3..0s':x.r_m3_0.mean(),'spot 0..3s':x.r_0_3.mean(),'spot 3..10s':x.r_3_10.mean(),'spot 10..60s':x.r_10_60.mean()})
print(W.groupby('grp').apply(prof).round(2).T.to_string())
print('\nper top wallet:'); print(W[W.grp=='top15'].groupby('wallet').apply(prof).round(2).to_string())
