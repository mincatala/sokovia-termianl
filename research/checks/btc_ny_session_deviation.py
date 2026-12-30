"""NY-session deviation study, BTC Binance 1 h, 2020-2026. Times in America/New_York (DST handled).
Anchor = open of the 09:00 ET bar (crypto trades through; 09:30 cash open falls inside it).
At checkpoint ET hour k (11, 12, 13, 14 = close of bars 10..13 ET), D = log(close_k / open_9) / sigma, sigma = 168 h hourly vol x sqrt(hours since 9).
Outcome: log(close 15:00 ET bar ... i.e. open 16:00 ET / open of next bar) = from next open to NY close (16:00 ET)."""
import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
d=pd.read_parquet('/mnt/project-files/research-hist/binance_btc_1h.parquet').set_index('ts').sort_index(); d=d[~d.index.duplicated()]
lr=np.log(d.c).diff(); sig=lr.rolling(168,min_periods=100).std()
rv24=lr.rolling(24).std(); rvq=rv24.rolling(24*365,min_periods=2000).rank(pct=True)
et=d.index.tz_convert('America/New_York'); d['day']=et.date; d['hr']=et.hour
rows=[]
for day,g in d.groupby('day'):
    g=g.set_index('hr')
    if not {0,9,16}.issubset(g.index) or pd.Timestamp(day).dayofweek>=5: continue
    o9=g.loc[9,'o']; o16=g.loc[16,'o']; o0=g.loc[0,'o']
    pre=np.log(o9/o0)  # Asia+London move into NY
    for k in (11,12,13,14):
        if k-1 not in g.index or k not in g.index: continue
        ck=g.loc[k-1,'c']; s=g.loc[k-1].name
        tsk=g.loc[k-1]; i=d.index.get_loc(d.index[(d.day==day)&(d.hr==k-1)][0])
        sg=sig.iloc[i]*np.sqrt(k-9); D=np.log(ck/o9)/sg
        rows.append(dict(day=pd.Timestamp(day),k=k,D=D,pre=pre/(sig.iloc[i]*3),fwd=np.log(o16/g.loc[k,'o'])*1e4,
                         fwd1=np.log(g.loc[k+1,'o']/g.loc[k,'o'])*1e4 if k+1 in g.index else np.nan,rvq=rvq.iloc[i],wd=pd.Timestamp(day).dayofweek))
E=pd.DataFrame(rows); E['P']=np.where(E.day<'2023-01-01','A20-22',np.where(E.day<'2025-01-01','B23-24','C25-26'))
E.to_parquet('/tmp/btc/ny_events.parquet')
pd.set_option('display.width',220)
E['Db']=pd.cut(E.D,[-99,-2,-1.5,-1,1,1.5,2,99])
def tab(by,val='fwd'):
    t=E.groupby(by+['P'])[val].agg(['mean','count']).unstack(); return t.round(1)
print('== all checkpoints: return from next open to NY close (bp) by deviation bucket (sigma)'); print(tab(['Db']).to_string())
E['volreg']=pd.cut(E.rvq,[0,1/3,2/3,1],labels=['lowvol','midvol','highvol'])
print('== by vol regime'); print(tab(['volreg','Db']).to_string())
E['align']=np.where(np.sign(E.pre)==np.sign(E.D),'same_as_pre','against_pre')
print('== aligned with Asia+London move into NY?'); print(tab(['align','Db']).to_string())
print('== by checkpoint hour'); print(tab(['k','Db']).to_string())
