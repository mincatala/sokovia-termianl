import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
prevs=pd.read_pickle('/tmp/ps2/prevs.pkl');CB=1.8e-4
def tr(T):
  one,side,en,ex=build(T,1,0,prevs[T]);m=(side!=0).values
  H=P[T]['High'];L=P[T]['Low'];cols=H.columns.values
  # entry minute
  _,_,_,_=0,0,0,0
  return side,en,ex
res={}
for T in ['MNQ','MES']:
  one,side,en,ex=build(T,1,0,prevs[T]);s=side.values
  # find entry minute: long -> first check j; recompute j
  O=P[T]['Open'];H=P[T]['High'];L=P[T]['Low']
  mae=np.zeros(len(cal));r=np.zeros(len(cal))
  # entry minute index from en price matching
  for i,d in enumerate(cal):
    if s[i]==0:continue
    row=O.loc[d].values;mins=O.columns.values
    if s[i]==1:
      cand=[m for m in range(601,901,5) if np.isfinite(row[mins.tolist().index(m)]) and row[mins.tolist().index(m)]==en[i]]
      m0=cand[0];m1=959
    else:m0,m1=631,690
    sl=slice(m0,m1-1)
    lo=L.loc[d,m0:m1-1].min();hi=H.loc[d,m0:m1-1].max()
    mae[i]=(lo/en[i]-1) if s[i]==1 else -(hi/en[i]-1)
    r[i]=s[i]*(ex[i]/en[i]-1)-CB
  res[T]=pd.DataFrame({'r':r,'mae':np.minimum(mae,0),'side':s},index=cal)
  t=res[T][res[T].side!=0];print(T,'MAE media',round(t.mae.mean()*100,2),'% p95',round(t.mae.quantile(.05)*100,2),'% peor',round(t.mae.min()*100,2),'%')
pd.to_pickle(res,'/tmp/ps2/lev.pkl')
