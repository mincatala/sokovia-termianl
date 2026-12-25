import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polytape as P
import pandas as pd, numpy as np, statsmodels.api as sm
E=pd.read_parquet('/tmp/w/h45_E25rn.parquet'); E=E[E.rn.notna()].copy()
tr=pd.read_parquet('/tmp/w/h45_tr25.parquet')
E=E.sort_values(['id','t','n'],ascending=[True,True,False]).reset_index(drop=True); E['gap']=E.groupby('id').t.diff()
mid=E.t.median(); iA=(E['T']<mid).values; iB=(E.t>mid).values
w=(1/E.groupby('id').id.transform('size')).values
L=P.logit
FS={'price':['lp'],'rn':['lr'],'har':['lm'],'rn+price':['lr','lp'],'har+price':['lm','lp'],'rn+har':['lr','lm'],'all3':['lr','lm','lp'],'all3+short':['lr','lm','lp','lr_s','lm_s']}
X=pd.DataFrame({'lp':L(E.pf_prev.values),'lr':L(E.rn.values),'lm':L(E.model.values)}); sh=(E.tau.values<24)
X['lr_s']=X.lr*sh; X['lm_s']=X.lm*sh
def fit(cols,ix):
    A=sm.add_constant(X.loc[ix,cols].values,has_constant='add'); ww=w[ix]
    return sm.GLM(E.y.values[ix],A,family=sm.families.Binomial(),freq_weights=ww*ix.sum()/ww.sum()/50).fit().params
def pred(cols,b,ix): return 1/(1+np.exp(-(sm.add_constant(X.loc[ix,cols].values,has_constant='add')@b)))
print('events',len(E),'markets',E.id.nunique(),'A',iA.sum(),'B',iB.sum())
br=lambda p,ix:np.average((p-E.y.values[ix])**2,weights=w[ix])
print('raw Brier  A: price %.5f rn %.5f har %.5f | B: price %.5f rn %.5f har %.5f'%(br(E.pf_prev.values[iA],iA),br(E.rn.values[iA],iA),br(E.model.values[iA],iA),br(E.pf_prev.values[iB],iB),br(E.rn.values[iB],iB),br(E.model.values[iB],iB)))
PR={}
for nm,cols in FS.items():
    bA=fit(cols,iA); bB=fit(cols,iB)
    pB=pred(cols,bA,iB); pA=pred(cols,bB,iA)
    PR[nm]=(pA,pB)
    print('%-11s fitA→B %.5f  fitB→A %.5f   coefA %s coefB %s'%(nm,br(pB,iB),br(pA,iA),np.round(bA,2),np.round(bB,2)))
np.save('/tmp/w/rn_preds.npy',{k:v for k,v in PR.items()},allow_pickle=True)
def taker(D,th):
    F=P.fills(D,tr,th,every_s=3600)
    if not len(F): return 'none'
    mk=F.groupby('id').net.sum(); return 'n %5d net %+.2fc (se %.2f)'%(len(F),100*F.net.mean(),100*mk.std()*np.sqrt(len(mk))/len(F))
def maker(D,m):
    PY=np.where(D.side_first,D.P,1-D.P); yY=np.where(D.side_first,D.y,1-D.y); ours=PY+m
    hit=(D.ask.values>ours+1e-9)&(ours<0.98)&(ours>0.02)&(D.gap.values<=600)
    F=D[hit].copy(); F['px']=ours[hit]; F['yY']=yY[hit]; F['slot']=F.t//600
    F=F.drop_duplicates(['id','slot','side_first']); F['sh']=np.minimum(F.usd/F.ask,10/(1-F.px)); F['net']=F.px-F.yY
    mk=(F.net*F.sh).groupby(F.id).sum()
    mo=(F.net*F.sh).groupby(pd.to_datetime(F.t,unit='s').dt.month).sum()
    return 'n %5d net %+.2fc (se %.2f) months+ %d/%d'%(len(F),100*np.average(F.net,weights=F.sh),100*mk.std()*np.sqrt(len(mk))/F.sh.sum(),(mo>0).sum(),len(mo))
for nm in ('rn','rn+price','all3','all3+short'):
    pA,pB=PR[nm]
    DA=E[iA].copy(); DA['P']=pA; DB=E[iB].copy(); DB['P']=pB
    for th in (0.03,0.05,0.08):
        print('TAKER %-10s th %.2f  A: %s   B: %s'%(nm,th,taker(DA,th),taker(DB,th)))
    for m in (0.01,0.02,0.03,0.05):
        print('MAKER %-10s m %.2f  A: %s   B: %s'%(nm,m,maker(DA,m),maker(DB,m)))
