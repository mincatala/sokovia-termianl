import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np, lightgbm as lgb
E=pd.read_parquet('/tmp/w/h45_E25s.parquet'); X=pd.read_parquet('/tmp/w/h45_X25.parquet'); tr=pd.read_parquet('/tmp/w/h45_tr25.parquet')
FE=['lm','lp','tau','asset','r5','r30','r120','hv','dp1h','n1h','flow1h','age']
PAR=dict(objective='binary',num_leaves=15,min_data_in_leaf=5000,learning_rate=0.05,feature_fraction=0.8,bagging_fraction=0.7,bagging_freq=1,
         lambda_l2=10,verbose=-1,monotone_constraints=[1,1]+[0]*(len(FE)-2),seed=1)
mid=E.t.median(); iA=(E['T']<mid).values; iB=(E.t>mid).values
w=(1/E.groupby('id').id.transform('size')).values
def fit(ix):
    return lgb.train(PAR,lgb.Dataset(X.loc[ix,FE],E.y[ix],weight=w[ix],categorical_feature=['asset']),num_boost_round=300)
def stats(F):
    if len(F)==0: return 'none'
    mk=F.groupby('id').net.sum(); day=F.assign(d=F.t//86400).groupby('d').net.sum()*10
    return 'fills %5d mkts %4d net %+.2fc (se %.2f) daySR %.2f'%(len(F),len(mk),100*F.net.mean(),100*mk.std()*np.sqrt(len(mk))/len(F),day.mean()/day.std()*np.sqrt(365))
for tr_ix,te_ix,nm in ((iA,iB,'train A → test B'),(iB,iA,'train B → test A')):
    m=fit(tr_ix); D=E[te_ix].copy(); D['P']=m.predict(X.loc[te_ix,FE])
    ww=w[te_ix]; br=lambda p:np.average((p-D.y)**2,weights=ww)
    beta=P.blend_fit(E[tr_ix]); pb=P.blend(D,beta)
    print(nm,'Brier price %.5f blend %.5f gbm %.5f'%(br(D.pf_prev),br(pb),br(D.P)))
    imp=pd.Series(m.feature_importance('gain'),FE); print('  gain', (imp/imp.sum()).round(3).sort_values(ascending=False).to_dict())
    Pq=np.where(D.side_first,D.P,1-D.P); won=(D.y==1)==D.side_first
    edge=Pq-D.ask-0.07*D.ask*(1-D.ask); gross=won-D.ask-0.07*D.ask*(1-D.ask)
    print('  realised at revealed asks by edge: '+' '.join('%+.2f..%+.2f:%+.2fc(%d)'%(lo,hi,100*np.average(gross[(edge>lo)&(edge<=hi)],weights=ww[(edge>lo)&(edge<=hi)]),((edge>lo)&(edge<=hi)).sum()) for lo,hi in ((-1,-.05),(-.05,0),(0,.02),(.02,.05),(.05,.1),(.1,1))))
    for th in (0.03,0.05,0.08):
        for ft in (False,True):
            F=P.fills(D,tr,th,every_s=3600,first_touch=ft)
            print('   th %.2f %-7s signals %5d %s | %s'%(th,'touch' if ft else 'delay60',F.attrs['signals'],stats(F),' '.join(f'{k}:{100*g.net.mean():+.1f}({len(g)})' for k,g in F.groupby('asset'))))
