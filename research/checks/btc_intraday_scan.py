# Relationship scan for BTC intraday (25 Dec 2026): 20 features vs next 1/4/8/24 h on Binance 1 h, discovery 2020-22, confirmation 2023-26.
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
d=pd.read_parquet('/mnt/project-files/research-hist/binance_btc_1h.parquet').set_index('ts').sort_index()
oi=pd.read_parquet('/mnt/project-files/research-hist/binance_btc_oi.parquet').set_index('ts').oi_btc
d=d.join(oi)
# return measured open->open of next bars: signal at end of bar t (close), trade at open t+1
o=d.o; r1=np.log(d.c/d.o)
f=pd.DataFrame(index=d.index)
lr=np.log(d.c).diff()
for L in [1,2,4,8,24,72,168]: f[f'ret_{L}h']=np.log(d.c/d.c.shift(L))
f['imb_1h']=d.tbqv/d.qv-0.5
f['imb_4h']=d.tbqv.rolling(4).sum()/d.qv.rolling(4).sum()-0.5
f['imb_24h']=d.tbqv.rolling(24).sum()/d.qv.rolling(24).sum()-0.5
f['vol_shock']=np.log(d.qv/d.qv.rolling(168).median())
f['rv_24h']=lr.rolling(24).std(); f['rv_ratio']=lr.rolling(24).std()/lr.rolling(168).std()
f=f.replace([np.inf,-np.inf],np.nan)
fund=d.funding.replace(0,np.nan).ffill()
f['funding']=fund
f['oi_chg_4h']=np.log(d.oi_btc/d.oi_btc.shift(4)); f['oi_chg_24h']=np.log(d.oi_btc/d.oi_btc.shift(24))
f['range_pos_24h']=(d.c-d.l.rolling(24).min())/(d.h.rolling(24).max()-d.l.rolling(24).min())
day=d.index.floor('D'); f['ret_today']=np.log(d.c/d.o.groupby(day).transform('first'))
f['dist_ma24']=np.log(d.c/d.c.rolling(24).mean())
# forward returns from open t+1 to open t+1+H
f=f.replace([np.inf,-np.inf],np.nan)
fwd={H:np.log(o.shift(-1-H)/o.shift(-1)) for H in [1,4,8,24]}
rows=[]
for c in f.columns:
  for H,y in fwd.items():
    z=pd.concat([f[c],y],axis=1).dropna(); z.columns=['x','y']
    a=z[z.index<'2023-01-01']; b=z[z.index>='2023-01-01']; c3=z[z.index>='2024-01-01']
    ic=lambda q: q.x.rank().corr(q.y.rank())
    # OOS R2: fit beta on discovery, predict confirmation
    bb=np.polyfit(a.x,a.y,1); pred=np.polyval(bb,b.x); r2=1-((b.y-pred)**2).sum()/((b.y-a.y.mean())**2).sum()
    # simple sign strategy gross bp/trade-hour in confirmation (non-overlapping)
    bs=b.iloc[::H]; gross=(np.sign(bs.x-a.x.median())*bs.y).mean()*1e4
    rows.append(dict(feat=c,H=H,ic_disc=ic(a),ic_conf=ic(b),ic_last3y=ic(c3),oos_r2=r2*100,gross_bp=gross,ok=np.sign(ic(a))==np.sign(ic(b))==np.sign(ic(c3))))
R=pd.DataFrame(rows); pd.set_option('display.width',200)
print(R.round(4).sort_values('ic_conf',key=abs,ascending=False).to_string(index=False))
# hour of day
y=fwd[1]; hr=pd.DataFrame({'y':y,'h':d.index.hour,'p':np.where(d.index<'2023-01-01','disc','conf')}).dropna()
print((hr.groupby(['h','p']).y.mean().unstack()*1e4).round(2).T.to_string())
dw=pd.DataFrame({'y':fwd[24],'d':(d.index+pd.Timedelta(hours=1)).dayofweek,'h':d.index.hour,'p':np.where(d.index<'2023-01-01','disc','conf')}).dropna()
dw=dw[dw.h==23]; print((dw.groupby(['d','p']).y.mean().unstack()*1e4).round(1).T.to_string())
