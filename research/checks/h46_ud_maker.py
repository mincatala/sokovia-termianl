import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
import pandas as pd, numpy as np, statsmodels.api as sm
T=pd.read_parquet('/tmp/w/ud_T2.parquet')
T['per']=np.where(T.t0<pd.Timestamp('2026-10-16',tz='UTC').timestamp(),'disc','conf')
L=lambda p:np.log(np.clip(p,.003,.997)/(1-np.clip(p,.003,.997)))
E=T[T.fair.notna()&T.pu_prev.notna()].copy(); E['gap']=E.groupby('id').t.diff()
w=1/E.groupby('id').id.transform('size')
def fit(D):
    X=sm.add_constant(np.c_[L(D.fair.values),L(D.pu_prev.values)]); ww=w[D.index]
    return sm.GLM(D.up.values,X,family=sm.families.Binomial(),freq_weights=ww*len(D)/ww.sum()/20).fit().params
def pred(D,b): return 1/(1+np.exp(-(sm.add_constant(np.c_[L(D.fair.values),L(D.pu_prev.values)])@b)))
D,C=E[E.per=='disc'].copy(),E[E.per=='conf'].copy(); C['P']=pred(C,fit(D)); D['P']=pred(D,fit(C))
def mk(X,m,src):
    P=X[src].values; PY=np.where(X.side_up,P,1-P); yY=np.where(X.side_up,X.up,1-X.up); ours=PY+m
    hit=(X.ask.values>ours+1e-9)&(ours<0.97)&(ours>0.03)&(X.gap.values<=10)
    F=X[hit].copy(); F['px']=ours[hit]; F['yY']=yY[hit]; F['sl']=F.t//10
    F=F.drop_duplicates(['id','sl','side_up']); F['sh']=np.minimum(F.usd/F.ask,20/(1-F.px)); F['net']=F.px-F.yY
    reb=0.2*F.fee_rate*(F.ask*(1-F.ask))**F.fee_exp      # maker rebate: 20 % of the taker fee
    F['net']+=reb
    g=(F.net*F.sh).groupby(F.id).sum()
    return 'fills %6d net %+.2fc (se %.2f) | %s'%(len(F),100*np.average(F.net,weights=F.sh),100*g.std()*np.sqrt(len(g))/F.sh.sum(),' '.join(f'{a}:{100*np.average(x.net,weights=x.sh):+.1f}' for a,x in F.groupby('asset')))
for src in ('P','pu_prev','fair'):
    for m in (0.005,0.01,0.02,0.04):
        print('%-7s m %.3f | disc: %s | conf: %s'%(src,m,mk(D,m,src),mk(C,m,src)))
