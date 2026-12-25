import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np, statsmodels.api as sm
T=pd.read_parquet('/tmp/w/ud_T2.parquet')
T['per']=np.where(T.t0<pd.Timestamp('2026-10-16',tz='UTC').timestamp(),'disc','conf')
L=lambda p:np.log(np.clip(p,.003,.997)/(1-np.clip(p,.003,.997)))
# window features: previous outcome, previous Binance-TWAP move vs outcome disagreement
F=[]
for a in ('BTC','ETH'):
    S=P.spot1s(a,[f'2026-{k:02d}' for k in range(7,13)]); W=P.window_frame(a,S)
    t,c,_,_=S; cs=np.r_[0,np.cumsum(c)]
    def twap(ts): i,j=np.searchsorted(t,ts,'right'),np.searchsorted(t,ts-60,'right'); return (cs[i]-cs[j])/np.maximum(i-j,1)
    W['tw0']=twap(W.t0.values); W['rb']=np.log(W.tw1/W.tw0); W['z']=W.rb/(W.s1*np.sqrt(300))
    W['up_p']=W.up.shift(); W['z_p']=W.z.shift(); W['dis_p']=np.where(((W.rb>=0)!=(W.up==1)).shift().fillna(False),np.where(W.up.shift()==1,1,-1),0)
    F.append(W[['up_p','z_p','dis_p']])
F=pd.concat(F)
O=T[(T.el>=0)&(T.el<20)].copy(); O=O.join(F,on='id')
O=O.groupby('id').agg(pu=('pu','mean'),up=('up','first'),per=('per','first'),asset=('asset','first'),up_p=('up_p','first'),z_p=('z_p','first'),dis_p=('dis_p','first'),fair=('fair','mean'))
O=O.dropna()
for per,g in O.groupby('per'):
    X=sm.add_constant(np.c_[L(g.pu.values),2*g.up_p-1,g.z_p.clip(-4,4),g.dis_p]); r=sm.Logit(g.up.values,X).fit(disp=0)
    print(per,len(g),'logit(up) on [const, logit(avg price first 20s), prev outcome, prev z, prev disagreement]',np.round(r.params,3),'t',np.round(r.tvalues,1))
    X2=sm.add_constant(np.c_[L(g.pu.values),L(g.fair.values)]); r2=sm.Logit(g.up.values,X2).fit(disp=0); print('    with fair:',np.round(r2.params,3),'t',np.round(r2.tvalues,1))
