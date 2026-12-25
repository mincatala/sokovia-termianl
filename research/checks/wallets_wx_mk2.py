import pandas as pd, numpy as np
Q=pd.read_parquet('/tmp/w/Q.parquet'); F=pd.read_parquet('/tmp/w/F.parquet'); T=pd.read_parquet('/tmp/sokodb/hist/pm_wallet_trades7d.parquet')
wx=Q[Q.cat=='weather']
W=wx.groupby('wallet').agg(n=('cost','size'),cost=('cost','sum'),pnl=('total_pnl','sum')); W['roi']=W.pnl/W.cost
top=W[(W.n>=300)].sort_values('roi',ascending=False).head(6); print(top.round(3).assign(maker=F.maker.reindex(top.index).round(2).values).reset_index(drop=True).to_string())
g=wx[wx.wallet.isin(top.index[:3])]
print('\npositions of the 3 best weather wallets by entry price:')
print(g.groupby(pd.cut(g.avg_price,[0,.05,.2,.5,.8,.95,1])).apply(lambda x:pd.Series({'pos':len(x),'cost $k':x.cost.sum()/1e3,'roi %':100*x.total_pnl.sum()/x.cost.sum(),'win':(x.total_pnl>0).mean()})).round(2).to_string())
print('\nby hours from first entry to end date:'); print(g.groupby(pd.cut(g.lead_d*24,[-999,-12,0,6,12,24,48,999])).apply(lambda x:pd.Series({'pos':len(x),'cost $k':x.cost.sum()/1e3,'roi %':100*x.total_pnl.sum()/x.cost.sum()})).round(2).to_string())
t=T[T.wallet.isin(top.index[:3])&T.slug.fillna('').str.contains('temperature')]
print('\n7d fills of these 3: %d, maker share %.2f, buy share %.2f, median size %.1f'%(len(t),1-t.taker.mean(),(t.side=='BUY').mean(),t['size'].median()))
X=pd.read_parquet('/tmp/w/wx/X2.parquet')
X['h_to_done']=(X.tdone-X.ts).dt.total_seconds()/3600
print('\nall takers by hours before the day is complete:'); print(X.groupby(pd.cut(X.h_to_done,[-99,0,1,3,6,12,24,48,999])).apply(lambda g:pd.Series({'vol $k':g.usd.sum()/1e3,'taker ROI %':100*g.pnl_usd.sum()/g.usd.sum()})).round(2).to_string())
