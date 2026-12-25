import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np
W=pd.read_parquet('/tmp/sokodb/hist/pm_ud_s2w_trades.parquet')
U=pd.read_parquet('/tmp/sokodb/hist/pm_updown5.parquet').set_index('id')
W=W.join(U[['asset','start','up','fee_rate','fee_exp']],on='id')
W['t']=P.secs(W.ts); W['t0']=P.secs(W.start); W['el']=W.t-W.t0
pay=np.where(W['first'],W.up,1-W.up)                    # payoff of the token traded
W['usd']=W.price*W['size']
fee=W.fee_rate.fillna(0)*(W.price*(1-W.price))**W.fee_exp.fillna(1)*W['size']
W['pnl']=np.where(W.buy,(pay-W.price)*W['size'],(W.price-pay)*W['size'])-fee
W['per']=np.where(W.t0<pd.Timestamp('2026-10-16',tz='UTC').timestamp(),'A','B')
W.to_parquet('/tmp/w/W.parquet')
print('all takers: trades %d, $%.1fM, PnL $%+.0f (%.2f%% of $)'%(len(W),W.usd.sum()/1e6,W.pnl.sum(),100*W.pnl.sum()/W.usd.sum()))
g=W.groupby('wallet').agg(n=('pnl','size'),mk=('id','nunique'),usd=('usd','sum'),pnl=('pnl','sum'),
   pA=('pnl',lambda x:x[W.loc[x.index,'per']=='A'].sum()),pB=('pnl',lambda x:x[W.loc[x.index,'per']=='B'].sum()))
g['roi']=g.pnl/g.usd
print('wallets',len(g),' with >=200 markets',(g.mk>=200).sum())
act=g[g.mk>=100].sort_values('pnl',ascending=False)
print('\nTop 15 wallets by taker PnL (>=100 markets in sample):'); print(act.head(15).round(3).to_string())
print('\nBottom 5:'); print(act.tail(5).round(3).to_string())
print('\nPersistence: wallets with >=50 markets in both periods: corr of ROI A vs B')
both=W.groupby(['wallet','per']).agg(usd=('usd','sum'),pnl=('pnl','sum'),mk=('id','nunique')).unstack()
both=both[(both['mk']['A']>=50)&(both['mk']['B']>=50)]
ra=both['pnl']['A']/both['usd']['A']; rb=both['pnl']['B']/both['usd']['B']
print(len(both),'wallets; spearman %.3f'%ra.rank().corr(rb.rank()), '; top-decile-in-A ROI in B: %.3f%% vs rest %.3f%%'%(100*rb[ra>=ra.quantile(.9)].mean(),100*rb[ra<ra.quantile(.9)].mean()))
# concentration
s=act.pnl.sort_values(ascending=False); print('\nPnL of top 10 / top 50 wallets: $%.0f / $%.0f of total winners $%.0f'%(s.head(10).sum(),s.head(50).sum(),g.pnl[g.pnl>0].sum()))
