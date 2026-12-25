import pandas as pd, numpy as np
Q=pd.read_parquet('/tmp/w/Q.parquet'); F=pd.read_parquet('/tmp/w/F.parquet')
G=Q[Q.wallet.isin(F[F.arch=='favourites grinder'].index)].copy()
G['pb']=pd.cut(G.avg_price,[-.01,.5,.8,.9,.95,.98,1.01])
G['ld']=pd.cut(G.lead_d,[-999,0,1,3,7,30,9999])
r=lambda g:pd.Series({'pos':len(g),'cost M$':g.cost.sum()/1e6,'roi %':100*g.total_pnl.sum()/g.cost.sum(),'win':(g.total_pnl>0).mean(),'loss<-50% share':(g.total_pnl<-0.5*g.cost).mean()})
pd.set_option('display.width',200)
print('grinders by entry price'); print(G.groupby('pb').apply(r).round(3).to_string())
print('\nby days from first entry to end date (price > 0.8 only)'); print(G[G.avg_price>0.8].groupby('ld').apply(r).round(3).to_string())
print('\nby category (price > 0.8)'); print(G[G.avg_price>0.8].groupby('cat').apply(r).round(3).sort_values('cost M$',ascending=False).to_string())
# per-wallet stability: ROI on >0.8 positions in first vs second half of each wallet's window
G8=G[G.avg_price>0.8].copy(); G8['half']=G8.groupby('wallet').last_event_at.transform(lambda x:np.where(x>x.median(),'H2','H1'))
h=G8.groupby(['wallet','half']).apply(lambda g:g.total_pnl.sum()/g.cost.sum()).unstack()
print('\nwallet ROI on >0.8 positions: positive in both halves %.2f of %d wallets; median H1 %.3f H2 %.3f'%(((h.H1>0)&(h.H2>0)).mean(),len(h),h.H1.median(),h.H2.median()))
