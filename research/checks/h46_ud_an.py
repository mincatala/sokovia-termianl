import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
import pandas as pd, numpy as np, statsmodels.api as sm
T=pd.read_parquet('/tmp/w/ud_T2.parquet')
T=T[T.fair.notna()&T.pu_prev.notna()].copy()
T['per']=np.where(T.t0<pd.Timestamp('2026-10-16',tz='UTC').timestamp(),'disc','conf')
L=lambda p:np.log(np.clip(p,.003,.997)/(1-np.clip(p,.003,.997)))
w=1/T.groupby('id').id.transform('size')
def fit(D,cols):
    X=sm.add_constant(np.c_[[L(D[c].values) for c in cols]].T); ww=w[D.index]
    return sm.GLM(D.up.values,X,family=sm.families.Binomial(),freq_weights=ww*len(D)/ww.sum()/20).fit().params
def pred(D,cols,b): return 1/(1+np.exp(-(sm.add_constant(np.c_[[L(D[c].values) for c in cols]].T)@b)))
D,C=T[T.per=='disc'],T[T.per=='conf']
br=lambda p,X:np.average((p-X.up)**2,weights=w[X.index])
for nm,cols in (('price',['pu_prev']),('fair',['fair']),('fair+price',['fair','pu_prev'])):
    b=fit(D,cols); bc=fit(C,cols)
    print('%-10s disc→conf Brier %.5f   conf→disc %.5f   coefs disc %s conf %s'%(nm,br(pred(C,cols,b),C),br(pred(D,cols,bc),D),np.round(b,3),np.round(bc,3)))
print('raw Brier: disc price %.5f fair %.5f | conf price %.5f fair %.5f'%(br(D.pu_prev,D),br(D.fair,D),br(C.pu_prev,C),br(C.fair,C)))
# by time left
for per,X in (('disc',D),('conf',C)):
    X=X.copy(); X['tb']=pd.cut(X.tau,[0,10,30,60,120,200,300])
    print(per,{str(k):'price %.4f fair %.4f n%d'%(br(x.pu_prev,x),br(x.fair,x),len(x)) for k,x in X.groupby('tb')})
