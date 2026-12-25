import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
import pandas as pd, numpy as np, statsmodels.api as sm
T=pd.read_parquet('/tmp/w/ud_T2.parquet')
T['per']=np.where(T.t0<pd.Timestamp('2026-10-16',tz='UTC').timestamp(),'disc','conf')
L=lambda p:np.log(np.clip(p,.003,.997)/(1-np.clip(p,.003,.997)))
E=T[T.fair.notna()&T.pu_prev.notna()].copy()
w=1/E.groupby('id').id.transform('size')
def fit(D):
    X=sm.add_constant(np.c_[L(D.fair.values),L(D.pu_prev.values)]); ww=w[D.index]
    return sm.GLM(D.up.values,X,family=sm.families.Binomial(),freq_weights=ww*len(D)/ww.sum()/20).fit().params
def pred(D,b): return 1/(1+np.exp(-(sm.add_constant(np.c_[L(D.fair.values),L(D.pu_prev.values)])@b)))
D,C=E[E.per=='disc'].copy(),E[E.per=='conf'].copy()
C['P']=pred(C,fit(D)); D['P']=pred(D,fit(C))
fee=lambda p,r,e:r*(p*(1-p))**e
G={k:g for k,g in T.groupby('id')}
def run(X,th,delay,cap=20.0,slot=30,lim=0.01,raw=False):
    X=X.copy(); P=X.fair if raw else X.P
    X['Pq']=np.where(X.side_up,P,1-P); X['edge']=X.Pq-X.ask-fee(X.ask,X.fee_rate,X.fee_exp)
    S=X[(X.edge>th)&(X.ask>0.02)&(X.ask<0.98)].assign(sl=lambda d:d.t//slot).drop_duplicates(['id','sl'])
    out=[]
    for r in S.itertuples():
        d=G[r.id]; ww=d[(d.t>=r.t+delay)&(d.t<r.t0+300)&(d.t<=r.t+delay+30)&(d.side_up==r.side_up)&(d.ask<=r.ask+lim)]
        usd=sh=0.0
        for a,u in zip(ww.ask.values,ww.usd.values):
            tk=min(u,cap-usd); usd+=tk; sh+=tk/a
            if usd>=cap-1e-9: break
        if usd<cap-1e-9: continue
        px=usd/sh; won=(r.up==1)==r.side_up
        out.append((r.id,r.asset,r.t,r.tau,px,float(won)-px-fee(px,r.fee_rate,r.fee_exp)))
    F=pd.DataFrame(out,columns=['id','asset','t','tau','px','net'])
    if not len(F): return 'none'
    mk=F.groupby('id').net.sum()
    return 'sig %5d fills %5d net %+.2fc (se %.2f) %s'%(len(S),len(F),100*F.net.mean(),100*mk.std()*np.sqrt(len(mk))/len(F),' '.join(f'{a}:{100*g.net.mean():+.1f}' for a,g in F.groupby('asset')))
for raw in (False,True):
  for th in (0.03,0.06,0.10):
    for delay in (1,3,10):
        print('%s th %.2f delay %2ds | disc: %s | conf: %s'%('fair' if raw else 'blend',th,delay,run(D,th,delay,raw=raw),run(C,th,delay,raw=raw)),flush=True)
