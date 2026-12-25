import pandas as pd, numpy as np
X=pd.read_parquet('/tmp/w/wx/X.parquet')
X['half']=np.where(X.dt<pd.Timestamp('2026-12-21',tz='UTC'),'A','B')
W=X.groupby('wallet').agg(n=('pnl','size'),usd=('usd','sum'),pnl=('pnl_usd','sum'),mk=('id','nunique'),cities=('city','nunique'),lh=('lh','median'),px=('price','median'))
W['roi']=W.pnl/W.usd
h=X.groupby(['wallet','half']).agg(p=('pnl_usd','sum'),u=('usd','sum')).unstack().fillna(0)
W['roiA']=h['p']['A']/h['u']['A']; W['roiB']=h['p']['B']/h['u']['B']; W['pA']=h['p']['A']; W['pB']=h['p']['B']
act=W[(h['u']['A']>500)&(h['u']['B']>500)]
print('wallets with >$500 taker volume in both halves:',len(act),' spearman ROI A-B: %.3f'%act.roiA.rank().corr(act.roiB.rank()))
print('share positive in B given positive in A: %.2f vs unconditional %.2f'%((act.roiB[act.roiA>0]>0).mean(),(act.roiB>0).mean()))
pd.set_option('display.width',220)
top=act[(act.pA>0)&(act.pB>0)].sort_values('pnl',ascending=False).head(15)
top=top.assign(w='W'+pd.Series(range(1,len(top)+1),index=top.index).astype(str))
print(top[['w','n','usd','pnl','roi','roiA','roiB','mk','cities','lh','px']].round(3).to_string(index=False))
print('\ntaker P&L concentration: top 20 wallets by pnl = $%.0f ; total taker pnl $%.0f ; total volume $%.0f'%(W.pnl.nlargest(20).sum(),W.pnl.sum(),W.usd.sum()))
# how winners trade: local hour & price for both-halves-positive wallets vs the rest
X['good']=X.wallet.isin(act[(act.pA>0)&(act.pB>0)].index)
for col,bins in [('lh',[-200,-24,0,6,12,15,18,24,48]),('price',[0,.05,.2,.5,.8,.95,1])]:
    t=X.groupby([pd.cut(X[col],bins),'good']).usd.sum().unstack(); print('\nvolume share by',col); print((t/t.sum()).round(3).to_string())
X.to_parquet('/tmp/w/wx/X.parquet')
