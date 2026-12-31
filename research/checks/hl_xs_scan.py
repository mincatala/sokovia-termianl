import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H='/mnt/project-files/research-hist/'
d=pd.read_parquet(H+'hl_daily.parquet')
C=d.pivot_table(index='ts',columns='coin',values='c'); V=d.pivot_table(index='ts',columns='coin',values='v')*C
print('coins',C.shape, 'nonzero vol from',V[V>0].stack().index.get_level_values(0).min())
print('coins with data per year',C.notna().groupby(C.index.year).any().sum(axis=1).to_dict())
f=pd.read_parquet(H+'hl_funding_all.parquet'); f['d']=f.ts.dt.floor('D'); F=f.pivot_table(index='d',columns='coin',values='funding',aggfunc='sum').reindex(C.index)
R=np.log(C).diff()
fwd=lambda h: np.log(C.shift(-1-h)/C.shift(-1))   # enter next close
dv=V.rolling(30,min_periods=10).median()
univ=(dv.rank(axis=1,ascending=False)<=40)&(dv>1e6)&C.notna()
age=C.notna().cumsum()
def ic(x,h,mask=univ,name=''):
    y=fwd(h); out=[]
    for per,(a,b) in {'disc':('2021-01-01','2024-06-30'),'conf':('2024-07-01','2026-12-15')}.items():
        m=mask.loc[a:b]; xx=x.loc[a:b].where(m); yy=y.loc[a:b].where(m)
        ics=xx.rank(axis=1).corrwith(yy.rank(axis=1),axis=1).dropna()
        # top-bottom quintile spread per period, non-overlapping
        q=xx.rank(axis=1,pct=True); sp=(yy.where(q>0.8).mean(axis=1)-yy.where(q<=0.2).mean(axis=1)).iloc[::h].dropna()
        out.append(f"{per}: IC {ics.mean():+.3f} t {ics.mean()/ics.std()*np.sqrt(len(ics)/h):+.1f} | Q5-Q1 {sp.mean()*1e4:+.0f}bp/{h}d n{len(sp)} days{m.sum(axis=1).mean():.0f}")
    print(f"{name:28s} h{h:2d} "+' || '.join(out))
for h in (5,10,20):
    ic(np.log(C/C.shift(7)),h,name='mom7'); ic(np.log(C/C.shift(30)),h,name='mom30'); ic(np.log(C/C.shift(90)),h,name='mom90')
    ic(np.log(C.shift(7)/C.shift(60)),h,name='mom60_skip7')
    ic(-F.rolling(7,min_periods=5).sum(),h,name='neg_funding7 (carry)')
    ic(-R.rolling(30).std(),h,name='low_vol30')
    ic(-np.log(dv/dv.shift(30)),h,name='neg_volume_growth')
    ic(np.log(C/C.rolling(90).max()),h,name='near_90d_high')
    ic(R.rolling(30).skew()*-1,h,name='neg_skew30')
    # max daily return (lottery)
    ic(-R.rolling(30).max(),h,name='neg_max_ret30')
    # beta to BTC
    b=R.rolling(60).cov(R['BTC'])/R['BTC'].rolling(60).var().values[:,None] if False else R.apply(lambda s: s.rolling(60).cov(R['BTC']))/R['BTC'].rolling(60).var().to_frame().values
    ic(-b,h,name='low_beta60')
# new listings: return of coins in their first N days vs BTC
y=fwd(30); yb=y['BTC']
for lo,hi in ((1,15),(15,30),(30,60),(60,120),(120,365)):
    m=(age>=lo)&(age<hi)&(C.index>=pd.Timestamp('2023-06-01',tz='UTC'))[:,None]
    ex=(y.where(m).sub(yb,axis=0))
    s=ex.stack().dropna()
    print(f'age {lo}-{hi} d: fwd30 excess vs BTC mean {s.mean():+.3f} median {s.median():+.3f} n {len(s)} coins {m.any().sum()}', 'disc',round(ex.loc[:'2024-06-30'].stack().mean(),3),'conf',round(ex.loc['2024-07-01':].stack().mean(),3))
