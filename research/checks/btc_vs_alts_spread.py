import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H='/mnt/project-files/research-hist/'
d=pd.read_parquet(H+'hl_daily.parquet')
C=d.pivot_table(index='ts',columns='coin',values='c'); V=(d.pivot_table(index='ts',columns='coin',values='v')*C)
f=pd.read_parquet(H+'hl_funding_all.parquet'); f['d']=f.ts.dt.floor('D'); F=f.pivot_table(index='d',columns='coin',values='funding',aggfunc='sum').reindex(C.index).fillna(0)
R=C.pct_change(); LR=np.log(C).diff(); age=C.notna().cumsum()
# universe: before HL volume exists (pre-2023) use all available coins aged>=60; after, top 30 by volume
dv=V.rolling(30,min_periods=10).median()
pre=C.index<pd.Timestamp('2023-07-01',tz='UTC')
u_post=(dv.rank(axis=1,ascending=False)<=31)&(dv>1e6)
univ=((age>=60)&C.notna()&(u_post|pd.DataFrame(np.repeat(pre[:,None],C.shape[1],axis=1),index=C.index,columns=C.columns)))
univ['BTC']=False
alts=R.where(univ.shift(1)).mean(axis=1); falt=F.where(univ.shift(1)).mean(axis=1)
b=LR.rolling(60).apply(lambda x:0,raw=True) if False else None
la=np.log1p(alts); beta=la.rolling(90).cov(LR['BTC'])/LR['BTC'].rolling(90).var()
# spread: long BTC 1, short alts with notional 1/beta_alt_on_btc? alts beta to BTC >1 -> short 1/beta
hb=(1/beta).clip(0.3,1.5).shift(1)
spr=R['BTC']-hb*alts - (F['BTC']-hb*falt)
print('n alts per year',univ.sum(axis=1).groupby(C.index.year).mean().round(1).to_dict())
y=spr.groupby(spr.index.year).agg(lambda r:pd.Series([(1+r).prod()-1])).iloc[:,0] if False else spr.groupby(spr.index.year).apply(lambda r:pd.Series({'ret':(1+r).prod()-1,'sharpe':r.mean()/r.std()*np.sqrt(365)}))
print('BTC minus beta-hedged alts, per year'); print(y.unstack().round(2))
# trend-timed: hold spread only when its own 30d trend is positive (decide every 5d, delay 1)
idx=spr.dropna().index; s=spr.reindex(idx).fillna(0); eq=(1+s).cumprod()
for L in (14,30,60,90):
    sig=np.sign(np.log(eq/eq.shift(L))); pos=sig.iloc[::5].reindex(idx).ffill().shift(1).fillna(0)
    pnl=pos*s-pos.diff().abs()*12e-4
    per=pnl.groupby(pnl.index.year).apply(lambda r:r.mean()/r.std()*np.sqrt(365)).round(2).to_dict()
    lf=(pos.clip(lower=0)*s-pos.clip(lower=0).diff().abs()*12e-4)
    print(f'trend L{L} LS Sharpe {pnl.mean()/pnl.std()*np.sqrt(365):.2f}',per,f'| long-spread-only Sharpe {lf.mean()/lf.std()*np.sqrt(365):.2f}')
print('static spread Sharpe all',round(s.mean()/s.std()*np.sqrt(365),2),'since 2023-07',round(s['2023-07':].mean()/s['2023-07':].std()*np.sqrt(365),2))
