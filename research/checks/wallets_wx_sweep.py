import pandas as pd, numpy as np
X=pd.read_parquet('/tmp/w/wx/X.parquet'); D=pd.read_parquet('/tmp/w/wx/D.parquet')
X=X.merge(D,on='id')
X['lat']=(X.ts-X.tdet).dt.total_seconds(); X['lat_obs']=(X.ts-X.tobs_det).dt.total_seconds()
X['state']=np.where(X.lat>=0,'determined','open')
# winning side taken by taker? taker buys winner or sells loser
X['right']=X.pnl>0
def s(g): return pd.Series({'trades':len(g),'vol $k':g.usd.sum()/1e3,'pnl $k':g.pnl_usd.sum()/1e3,'ROI %':100*g.pnl_usd.sum()/max(g.usd.sum(),1),'right side %':100*g.right.mean(),'wallets':g.wallet.nunique()})
pd.set_option('display.width',220)
print(X.groupby('state').apply(s).round(2).to_string())
E=X[X.early]
print('\nmarkets decided before day end, by time since the deciding METAR reached aviationweather (receipt):')
b=[-1e9,-3600,-600,-120,-30,0,10,30,60,120,300,900,3600,1e9]
print(E.groupby(pd.cut(E.lat,b)).apply(s).round(2).to_string())
print('\nsame, time since the observation time of the deciding METAR:')
b2=[-1e9,-600,0,60,120,180,240,300,360,420,600,900,1800,3600,1e9]
print(E.groupby(pd.cut(E.lat_obs,b2)).apply(s).round(2).to_string())
S=E[(E.lat_obs>0)&(E.pnl>0)]
w=S.groupby('wallet').pnl_usd.sum().sort_values(ascending=False)
print('\nsweep profit after decision (right side): $%.0f, wallets %d, top1 %.2f top5 %.2f top10 %.2f'%(w.sum(),len(w),w.iloc[0]/w.sum(),w.head(5).sum()/w.sum(),w.head(10).sum()/w.sum()))
L=E[(E.lat>0)&(E.pnl<0)]; print('wrong side after decision: trades %d, loss $%.0f'%(len(L),-L.pnl_usd.sum()))
X.to_parquet('/tmp/w/wx/X2.parquet')
