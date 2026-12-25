"""Broad daily swing scan for BTC and ETH (25 Dec 2026). Every feature is lagged so that it is known at the close of
day D+1 (macro/FRED and Coin Metrics publish the next day); target = log return from close D+1 to close D+1+H."""
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
H='/mnt/project-files/research-hist/'
cm=pd.read_parquet(H+'cm_onchain.parquet')
days=pd.date_range('2014-01-01','2026-12-24',freq='D',tz='UTC')
def ser(df,col): return df.set_index('ts')[col].sort_index().reindex(days).ffill()
fd=pd.read_parquet(H+'fred_daily.parquet'); fr=lambda s: fd[fd.sid==s].assign(ts=lambda x:x.ts).set_index('ts').v.sort_index().reindex(days).ffill()
csv=lambda f,c: pd.read_csv(f,parse_dates=['observation_date']).assign(ts=lambda x: pd.to_datetime(x.observation_date,utc=True)).set_index('ts')[c].apply(pd.to_numeric,errors='coerce').reindex(days).ffill()
walcl,rrp,tga=csv('/tmp/sw/WALCL.csv','WALCL'),csv('/tmp/sw/RRPONTSYD.csv','RRPONTSYD'),csv('/tmp/sw/WTREGEN.csv','WTREGEN')
netliq=walcl/1e3-rrp.fillna(0)-tga/1e3
vix=csv(H+'vixcls.csv','VIXCLS')
y=pd.read_parquet(H+'yahoo_daily.parquet'); ya=lambda s: y[y.sym==s].assign(ts=lambda x: pd.to_datetime(x.ts,utc=True)).set_index('ts').ac.sort_index().reindex(days).ffill()
qqq,spy,hyg,ief,gld,uup=ya('QQQ'),ya('SPY'),ya('HYG'),ya('IEF'),ya('GLD'),ya('UUP')
st=pd.read_parquet(H+'stablecoins.parquet').set_index('ts').supply.sort_index().reindex(days).ffill()
b1=pd.read_parquet(H+'binance_btc_1h.parquet').set_index('ts').sort_index()
fund_btc=b1.funding.fillna(0).groupby(b1.index.floor('D')).sum().reindex(days)
oi=pd.read_parquet(H+'binance_btc_oi.parquet').set_index('ts').oi_btc.sort_index(); oi=oi[~oi.index.duplicated()]; oi=oi.groupby(oi.index.floor('D')).last().reindex(days).ffill()
common={
 'netliq_chg28':np.log(netliq/netliq.shift(28)),'netliq_chg7':np.log(netliq/netliq.shift(7)),
 'vix':vix,'vix_chg5':np.log(vix/vix.shift(5)),'dxy_chg20':np.log(fr('DTWEXBGS')/fr('DTWEXBGS').shift(20)),
 'real10_chg20':fr('DFII10').diff(20),'us2y_chg20':fr('DGS2').diff(20),'curve_2s10s':fr('DGS10')-fr('DGS2'),
 'credit_20':np.log((hyg/ief)/(hyg/ief).shift(20)),'qqq_1d':np.log(qqq/qqq.shift(1)),'qqq_5d':np.log(qqq/qqq.shift(5)),'qqq_20d':np.log(qqq/qqq.shift(20)),
 'spy_dd':np.log(spy/spy.rolling(250).max()),'gold_20d':np.log(gld/gld.shift(20)),
 'stable_g7':np.log(st/st.shift(7)),'stable_g30':np.log(st/st.shift(30)),
 'dom':pd.Series(days.day,index=days),'turn_of_month':pd.Series(((days.day>=28)|(days.day<=3)).astype(float),index=days),'weekday':pd.Series(days.dayofweek,index=days)}
rows=[]
for a,g in cm.groupby('asset'):
    g=g.set_index('ts').sort_index().reindex(days)
    p=g.PriceUSD.ffill(); lr=np.log(p).diff()
    f=dict(common)
    f['mom30']=np.log(p/p.shift(30)); f['mom90']=np.log(p/p.shift(90)); f['mom7']=np.log(p/p.shift(7))
    f['dd_ath']=np.log(p/p.cummax()); f['rv30']=lr.rolling(30).std(); f['rv_ratio']=lr.rolling(7).std()/lr.rolling(90).std()
    f['ex7']=np.log(g.SplyExNtv/g.SplyExNtv.shift(7)); f['ex30']=np.log(g.SplyExNtv/g.SplyExNtv.shift(30))
    f['aa_g']=np.log(g.AdrActCnt.rolling(7).mean()/g.AdrActCnt.rolling(90).mean()); f['fee_g']=np.log(g.FeeTotNtv.rolling(7).mean()/g.FeeTotNtv.rolling(90).mean())
    f['mvrv_z']=(np.log(g.CapMVRVCur)-np.log(g.CapMVRVCur).rolling(365).mean())/np.log(g.CapMVRVCur).rolling(365).std()
    if a=='btc':
        f['hash_ribbon']=np.log(g.HashRate.rolling(30).mean()/g.HashRate.rolling(60).mean())
        f['fund7']=fund_btc.rolling(7).sum(); f['oi_chg7']=np.log(oi/oi.shift(7)); f['oi_x_px']=np.sign(np.log(oi/oi.shift(7)))*np.sign(f['mom7'])
        f['oi_mcap']=np.log(oi*p/(g.SplyCur*p)); f['oi_mcap_z']=(f['oi_mcap']-f['oi_mcap'].rolling(180).mean())/f['oi_mcap'].rolling(180).std()
    F=pd.DataFrame(f).replace([np.inf,-np.inf],np.nan).shift(1)   # known at close D+1
    for Hh in (5,20):
        tgt=np.log(p.shift(-Hh)/p)    # from close D+1 (index now D+1) to D+1+H
        for c in F.columns:
            z=pd.concat([F[c],tgt,F['mom30']],axis=1).dropna(); z.columns=['x','y','m']
            if len(z)<500 or z.x.nunique()<3: continue
            def ic(q):
                if len(q)<150: return np.nan
                xr,yr,mr=q.x.rank(),q.y.rank(),q.m.rank()
                return xr.corr(yr), np.corrcoef(xr-np.polyval(np.polyfit(mr,xr,1),mr), yr-np.polyval(np.polyfit(mr,yr,1),mr))[0,1]
            parts={'A':z[z.index<'2021'],'B':z[(z.index>='2021')&(z.index<'2024')],'C':z[z.index>='2024']}
            if z.index[0]>pd.Timestamp('2019-06-01',tz='UTC'): parts={'A':z[z.index<'2023'],'B':z[(z.index>='2023')&(z.index<'2025')],'C':z[z.index>='2025']}
            v={k:ic(q) for k,q in parts.items()}
            if any(x is np.nan or x is None or (isinstance(x,float) and np.isnan(x)) for x in v.values()): continue
            rows.append(dict(asset=a,f=c,H=Hh,start=str(z.index[0].date()),**{f'ic_{k}':v[k][0] for k in v},**{f'pic_{k}':v[k][1] for k in v}))
R=pd.DataFrame(rows)
R['stable']=(np.sign(R.ic_A)==np.sign(R.ic_B))&(np.sign(R.ic_B)==np.sign(R.ic_C))
R['pstable']=(np.sign(R.pic_A)==np.sign(R.pic_B))&(np.sign(R.pic_B)==np.sign(R.pic_C))
R['score']=R[['pic_A','pic_B','pic_C']].abs().min(axis=1)*R.pstable
pd.set_option('display.width',220)
print(R.sort_values('score',ascending=False).round(3).head(35).to_string(index=False))
R.to_csv('/tmp/sw/scan_results.csv',index=False)
