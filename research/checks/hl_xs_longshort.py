import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H='/mnt/project-files/research-hist/'
d=pd.read_parquet(H+'hl_daily.parquet')
C=d.pivot_table(index='ts',columns='coin',values='c'); V=d.pivot_table(index='ts',columns='coin',values='v')*C
f=pd.read_parquet(H+'hl_funding_all.parquet'); f['d']=f.ts.dt.floor('D'); F=f.pivot_table(index='d',columns='coin',values='funding',aggfunc='sum').reindex(C.index).fillna(0)
R=C.pct_change(); LR=np.log(C).diff()
dv=V.rolling(30,min_periods=10).median(); age=C.notna().cumsum()
univ=(dv.rank(axis=1,ascending=False)<=40)&(dv>1e6)&C.notna()&(age>=60)
btc=R['BTC']; ew=R.where(univ.shift(1)).mean(axis=1)
def book(score,h=5,q=0.2,beta_neutral=False,cost=10e-4):
    s=score.where(univ); rk=s.rank(axis=1,pct=True)
    L=(rk>1-q).astype(float); S=(rk<=q).astype(float)
    L=L.div(L.sum(axis=1),axis=0); S=S.div(S.sum(axis=1),axis=0)
    if beta_neutral:
        b=(LR.rolling(60).cov(LR['BTC']) if False else LR.apply(lambda x:x.rolling(60).cov(LR['BTC'])).div(LR['BTC'].rolling(60).var(),axis=0)).clip(0.2,3)
        bl=(L*b).sum(axis=1); bs=(S*b).sum(axis=1); S=S.mul(bl/bs,axis=0)
    W=(L-S).fillna(0)
    reb=W.index[::h]; W=W.loc[reb].reindex(W.index).ffill().fillna(0)
    W=W.shift(1)   # decide at close D, hold from D+1 close? use next-close entry
    pnl=(W.shift(1)*R).sum(axis=1)-(W.shift(1)*F).sum(axis=1)-(W.diff().abs().sum(axis=1)*cost)
    return pnl,W
def rep(name,pnl):
    for a,b in (('2023-07-01','2024-06-30'),('2024-07-01','2025-06-30'),('2025-07-01','2025-12-23'),('2023-07-01','2025-12-23')):
        p=pnl[a:b]; X=pd.concat([btc[a:b],ew[a:b]],axis=1).fillna(0); X.insert(0,'c',1.0)
        coef=np.linalg.lstsq(X.values,p.values,rcond=None)[0]; res=p-X.values@coef
        print(f"{name:26s} {a[:7]}→{b[:7]} Sharpe {p.mean()/p.std()*np.sqrt(365):+.2f} ret {p.mean()*365:+.2f} beta_btc {coef[1]:+.2f} beta_ew {coef[2]:+.2f} alpha_ann {coef[0]*365:+.2f} alpha_t {coef[0]/res.std()*np.sqrt(len(p)):+.1f}")
for nm,sc in {'low_vol30':-LR.rolling(30).std(),'neg_max30':-LR.rolling(30).max(),'near_90d_high':np.log(C/C.rolling(90).max())}.items():
    for bn in (False,True):
        p,W=book(sc,beta_neutral=bn); rep(nm+(' βneutral' if bn else ''),p)
    print()
# new listings: short coins aged 7-60d, hedged long BTC same notional, weekly
m=((age>=7)&(age<60)&(dv>1e6)&C.notna()).astype(float)
S=m.div(m.sum(axis=1),axis=0).fillna(0); W=-S.copy(); W['BTC']=W['BTC']+S.sum(axis=1)
reb=W.index[::5]; W=W.loc[reb].reindex(W.index).ffill().fillna(0).shift(1)
pnl=(W.shift(1)*R).sum(axis=1)-(W.shift(1)*F).sum(axis=1)-(W.diff().abs().sum(axis=1)*15e-4)
rep('short new listings vs BTC',pnl.where(pnl.index>=pd.Timestamp('2023-07-01',tz='UTC')).dropna())
print('avg n new',m.sum(axis=1)['2023-07-01':].mean())
