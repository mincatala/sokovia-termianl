# HB12 through TLT options (diagnostic, same signal): Black-Scholes on Cboe VXTLT (TLT 30-day implied vol, Yahoo ^VXTLT saved to /tmp/opt/vxtlt.csv), 2-week Friday expiry, flat skew. Costs assumed: 0.02 half-spread + 0.65/contract.
import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from scipy.stats import norm
H='/mnt/project-files/research-hist/'
y=pd.read_parquet(H+'yahoo_daily.parquet'); y=y[y.sym=='TLT'].copy(); y['d']=pd.to_datetime(y.ts,utc=True).dt.tz_localize(None).dt.normalize()
px=y.set_index('d').c.sort_index()
iv=pd.read_csv('/tmp/opt/vxtlt.csv',index_col=0,parse_dates=True).iloc[:,0]/100
fd=pd.read_parquet(H+'fred_daily.parquet'); print(sorted(fd.sid.unique())[:40])
rr=fd[fd.sid.isin(['DTB3','DGS3MO'])]; rr=rr[rr.sid==rr.sid.iloc[0]]; rr=rr.assign(d=pd.to_datetime(rr.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()/100
D=pd.DataFrame({'S':px,'iv':iv}).dropna(); D['r']=rr.reindex(D.index).ffill().fillna(0.02)
idx=D.index; s=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
from_end=s.groupby(ym).transform('count').values-s.groupby(ym).cumcount().values
D['from_end']=from_end
def bs(S,K,T,r,v,call=True):
    T=max(T,1e-6); d1=(np.log(S/K)+(r+v*v/2)*T)/(v*np.sqrt(T)); d2=d1-v*np.sqrt(T)
    return S*norm.cdf(d1)-K*np.exp(-r*T)*norm.cdf(d2) if call else K*np.exp(-r*T)*norm.cdf(-d2)-S*norm.cdf(-d1)
def next_friday_after(d,min_days):
    t=d+pd.Timedelta(days=min_days); return t+pd.Timedelta(days=(4-t.dayofweek)%7)
HALF=0.02; COMM=0.0065   # $ per share per side (0.65 per contract); verify against live chain
rows=[]
ent=D[D.from_end==4]   # buy at this close; exit at close of from_end==1
for d0,row in ent.iterrows():
    after=D.loc[d0:]; d1=after.index[after.from_end.values==1][0]
    S0,v0,r0=row.S,row.iv,row.r; S1,v1=D.loc[d1,'S'],D.loc[d1,'iv']
    exp=next_friday_after(d0,10); T0=(exp-d0).days/365; T1=(exp-d1).days/365
    K=round(S0); K2=round(S0*(1+v0*np.sqrt(T0)))   # ATM and ~+1 sigma
    c0,c1=bs(S0,K,T0,r0,v0),bs(S1,K,T1,r0,v1)
    s0,s1=bs(S0,K2,T0,r0,v0),bs(S1,K2,T1,r0,v1)
    p0,p1=bs(S0,K,T0,r0,v0,False),bs(S1,K,T1,r0,v1,False)
    tc=HALF+COMM
    rows.append(dict(d0=d0,d1=d1,S0=S0,iv0=v0,iv1=v1,etf=(S1-S0-0.02)/S0,
        call=(c1-c0-2*tc)/S0, call_prem=(c1-c0-2*tc)/(c0+tc),
        spread=((c1-s1)-(c0-s0)-4*tc)/S0, spread_prem=((c1-s1)-(c0-s0)-4*tc)/(c0-s0+2*tc),
        short_put=(p0-p1-2*tc)/S0, call_nocost=(c1-c0)/S0, prem0=c0/S0, delta=norm.cdf((np.log(S0/K)+(r0+v0*v0/2)*T0)/(v0*np.sqrt(T0)))))
R=pd.DataFrame(rows).set_index('d0')
def summ(x,lab):
    return f"{lab:24s} mean {x.mean()*1e4:+6.1f}bp hit {(x>0).mean():.0%} Sharpe(12/yr) {x.mean()/x.std()*np.sqrt(12):+.2f} worst {x.min()*1e4:+.0f}bp"
print('trades',len(R),R.index[0].date(),R.index[-1].date(),'avg ATM call premium % of S',round(R.prem0.mean()*100,2),'avg delta',round(R.delta.mean(),2))
for col,lab in [('etf','TLT shares 1x'),('call_nocost','ATM call, no costs'),('call','ATM call'),('spread','call spread ATM/+1σ'),('short_put','short ATM put')]:
    print(summ(R[col],lab+' (% of S)'))
    for a,b in (('2006','2012'),('2013','2019'),('2020','2025')):
        print('   ',a,b,summ(R[col][a:b],''))
print(summ(R.call_prem,'ATM call (% of premium)')); print(summ(R.spread_prem,'spread (% of premium)'))
# delta-matched comparison: ETF with 0.5x
print(summ(R.etf*R.delta,'TLT shares at call delta'))
print('IV change entry->exit (vol pts) mean',round((R.iv1-R.iv0).mean()*100,2))
R.to_csv('/tmp/opt/trades.csv')
