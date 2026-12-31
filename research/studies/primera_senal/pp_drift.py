# Is it just intraday drift? Same entry minutes, all days (placebo of timing) 
import sys;sys.path.insert(0,'/tmp/res')
from pp_pre import *
rng=np.random.default_rng(1)
for nm,insts,a,b in [('2019-26 4idx',['NQ','ES','YM','RTY'],'2019-05-06','2026-05-01'),('2006-19 3idx',['NQ','ES','YM'],'2006-01-05','2019-05-03')]:
  cal=mkcal(insts,pd.Timestamp('2006-01-05') if '3' in nm else pd.Timestamp('2017-07-10'),pd.Timestamp('2026-05-01'))
  r,s,raw=run('NQ',insts,cal,cost=0)
  O=P0['NQ']['Open'].reindex(cal).reindex(columns=range(570,960)).bfill(axis=1);ex=O[959]
  sel=(cal>=a)&(cal<=b);L=(s==1)&sel
  # recover entry minutes for longs
  oT=O[570].values;c=np.stack([np.stack([P0[f]['Close'].reindex(cal)[m-1].values for f in insts],1) for m in CHK],1)
  op=np.stack([P0[f]['Open'].reindex(cal)[570].values for f in insts],1);ret=np.log(c[:,:,0]/oT[:,None]);band=pd.DataFrame(np.abs(ret)).rolling(20,min_periods=15).mean().shift().values
  gap=oT/prevc('NQ',cal).values-1;sig=(ret>band)&(c>op[:,None,:]).all(2)&(gap[:,None]>=0);j=sig.argmax(1);em=np.array([CHK[i]+1 for i in j])
  drift={m:np.nanmean((ex/O[m]-1)[sel]) for m in set(em[L.values])}
  exp=np.array([drift[m] for m in em[L.values]])
  act=raw[L].values
  # random-day placebo: same entry minutes, random days in the window, 2000 draws
  idx=np.where(sel)[0];R=[]
  for _ in range(2000):
    dd=rng.choice(idx,size=L.sum());R.append(np.nanmean([(ex.values[d]/O.values[d,m-570]-1) for d,m in zip(dd,em[L.values])]))
  R=np.array(R)
  print(nm,'long trades',L.sum(),'mean gross bp',round(act.mean()*1e4,1),'unconditional drift same minutes bp',round(exp.mean()*1e4,1),'placebo p95 bp',round(np.quantile(R,.95)*1e4,1),'p(placebo>=actual)',round((R>=act.mean()).mean(),4))
