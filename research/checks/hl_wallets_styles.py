# Hyperliquid wallets study (25 Dec 2026), step 'styles'. Paths point at the scratch download folder /tmp/hlw (see hl_wallets_download.py).
import numpy as np,pandas as pd
F=pd.read_parquet('/tmp/hlw/work/fills.parquet')
lb=pd.read_parquet('/tmp/hlw/raw/lb.parquet').set_index('a')
P=F[~F.spot]
g=P.groupby('a')
S=pd.DataFrame({
 'n':g.size(),'span_d':(g.t.max()-g.t.min())/864e5,
 'ntl':g.ntl.sum(),'maker':1-(P.ntl*P.crossed).groupby(P.a).sum()/g.ntl.sum(),
 'cpnl':g.cpnl.sum(),'fee':g.fee.sum(),'twap':(P.ntl*P.twap).groupby(P.a).sum()/g.ntl.sum(),
 'hip3':(P.ntl*P.hip3).groupby(P.a).sum()/g.ntl.sum(),
 'majors':(P.ntl*P.coin.isin(['BTC','ETH'])).groupby(P.a).sum()/g.ntl.sum(),
 'ncoins':g.coin.nunique(),
 'short_share':(P.ntl*P.dir.str.contains('Short')).groupby(P.a).sum()/g.ntl.sum(),
 'n_orders':g.oid.nunique(),
})
S['fills_day']=S.n/S.span_d.clip(lower=0.04)
S['ntl_day']=S.ntl/S.span_d.clip(lower=0.04)
cn=P.groupby(['a','coin']).ntl.sum(); S['top_coin']=(cn/cn.groupby('a').transform('sum')).groupby('a').max()
cl=P[P.dir.str.startswith('Close')|P.dir.str.contains('>')]
S['win']=(cl.cpnl>0).groupby(cl.a).mean()
S['edge_bp']=(S.cpnl-S.fee)/S.ntl*1e4
S['gross_bp']=S.cpnl/S.ntl*1e4
# hour concentration (UTC)
hr=pd.to_datetime(P.t,unit='ms').dt.hour
hh=P.groupby([P.a,hr]).ntl.sum(); hh=hh/hh.groupby('a').transform('sum'); S['hour_hhi']=(hh**2).groupby('a').sum()*24
# holding: per coin, time from position leaving 0 to returning to 0
P2=P.sort_values('t').copy()
P2['end']=P2.start+np.where(P2.side=='B',P2.sz,-P2.sz)
op=P2[(P2.start.abs()<1e-12)]; clo=P2[(P2.end.abs()<1e-9*np.maximum(1,P2.sz))]
hold=[]
for (a,c),x in P2.groupby(['a','coin']):
    t_open=None
    for s,e,t in zip(x.start.values,x.end.values,x.t.values):
        if abs(s)<1e-12 and abs(e)>0: t_open=t
        elif t_open is not None and abs(e)<1e-9*max(1,abs(s)): hold.append((a,(t-t_open)/36e5)); t_open=None
H=pd.DataFrame(hold,columns=['a','h']); S['hold_h']=H.groupby('a').h.median(); S['n_trips']=H.groupby('a').size()
S=S.join(lb[['av','allTime_pnl','month_pnl','allTime_vlm']])
S.to_parquet('/tmp/hlw/work/wallet_stats.parquet')
print(S.describe(percentiles=[.1,.5,.9]).T.round(2).to_string())
