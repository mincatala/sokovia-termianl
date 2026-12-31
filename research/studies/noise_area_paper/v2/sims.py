import sys;sys.path.insert(0,'/tmp/imp')
import var,pandas as pd,numpy as np,json
from statistics import NormalDist
N01=NormalDist()
A=var.A;T=var.trades(side='B');T.to_pickle('T.pkl')
def sim(t,kind,cap,levL=2,levS=1,fee=0.62,tick=0.5,spread=1.5,slip=0.5,step=0.01,shorts=True,first='2015-01-01',last='2025-12-31'):
  t=t[t.fecha.between(first,last)]
  if not shorts:t=t[t.lado==1]
  dates=A.loc[first:last].index;pnl=pd.Series(0.0,index=dates);eq=cap;cost_tot=0;prior=None;n=0
  for r in t.itertuples():
    if r.fecha!=prior:prior=r.fecha;day=eq
    lev=levL if r.lado==1 else levS
    if kind=='MNQ':
      q=int(day*lev*r.peso/(2*r.entrada))
      if q<=0:continue
      g=q*2*r.lado*(r.salida-r.entrada);c=q*2*(fee+tick)
    else:
      q=np.floor(day*lev*r.peso/r.entrada/step)*step
      if q<0.01:continue
      g=q*r.lado*(r.salida-r.entrada);c=q*(spread+slip)
    pnl[r.fecha]+=g-c;eq+=g-c;cost_tot+=c;n+=1
  e=cap+pnl.cumsum();ret=pnl/e.shift(fill_value=cap)
  return e,ret,cost_tot,n
def st(e,ret,cap):
  yrs=len(ret)/252;dd=(e/e.cummax().clip(lower=cap)-1).min()
  return dict(final=round(float(e.iloc[-1])),anual=round(100*((e.iloc[-1]/cap)**(1/yrs)-1),1),sharpe=round(float(np.sqrt(252)*ret.mean()/ret.std()),2),dd=round(100*dd,1))
R={};S={}
for name,kw in {'CFD 1.000 $':dict(kind='CFD',cap=1000),'MNQ 50.000 $ IBKR':dict(kind='MNQ',cap=50000),'MNQ 50.000 $ conservador':dict(kind='MNQ',cap=50000,fee=1.36,tick=0.5)}.items():
  for sh_ in (False,True):
    key=name+(' · L+S½' if sh_ else ' · solo largos')
    e,r,c,n=sim(T,shorts=sh_,**kw);R[key]=(e,r)
    S[key]=dict(todo=st(e,r,kw['cap']),p1523=st(*[x[:'2023'] for x in (e,r)],kw['cap']),p2425=dict(sharpe=round(float(np.sqrt(252)*r['2024':].mean()/r['2024':].std()),2)),costes=round(c),ops=n)
    print(key,S[key])
pd.to_pickle(R,'R.pkl')
# ---- estadística
def nw_t(x,L=5):
  x=np.asarray(x);x=x-x.mean()*0;m=x.mean();u=x-m;n=len(x)
  g0=(u@u)/n;s=g0
  for l in range(1,L+1):s+=2*(1-l/(L+1))*(u[l:]@u[:-l])/n
  return m/np.sqrt(s/n)
def skew_kurt(x):
  u=x-x.mean();s=x.std();return (u**3).mean()/s**3,(u**4).mean()/s**4
def dsr(r,N,Vann):
  r=np.asarray(r);sr=r.mean()/r.std();T_=len(r);g3,g4=skew_kurt(r)
  V=Vann/252;e=np.e;gam=0.5772156649
  sr0=np.sqrt(V)*((1-gam)*N01.inv_cdf(1-1/N)+gam*N01.inv_cdf(1-1/(N*e)))
  den=np.sqrt(1-g3*sr+(g4-1)/4*sr**2)
  psr0=N01.cdf(sr*np.sqrt(T_-1)/den);d=N01.cdf((sr-sr0)*np.sqrt(T_-1)/den)
  return psr0,d,sr0*np.sqrt(252)
trialSR=[0.83,0.87,0.66,0.69,0.72,0.39,0.62,0.83, 0.62,0.78,0.86,0.55,0.83,0.83,0.55,0.90,0.76, 0.94,0.92,0.91, 0.62,0.88,1.02,0.54,0.94,0.99,0.53,0.96,0.91]
Vann=float(np.var(trialSR,ddof=1));stat={}
for key in ['CFD 1.000 $ · solo largos','CFD 1.000 $ · L+S½']:
  r=R[key][1]
  for per,rr in [('2015-25',r),('2024-25',r['2024':])]:
    t=nw_t(rr.values);p=2*(1-N01.cdf(abs(t)))
    psr,d,sr0=dsr(rr.values,60,Vann) if per=='2015-25' else (None,None,None)
    stat[key+' '+per]=dict(t=round(float(t),2),p=round(float(p),4),psr=None if psr is None else round(psr,3),dsr=None if d is None else round(d,3),sr0=None if sr0 is None else round(float(sr0),2))
# shorts alone and difference
rL=R['CFD 1.000 $ · solo largos'][1];rC=R['CFD 1.000 $ · L+S½'][1]
ts=var.daily(T[T.lado==-1],lev=1);stat['cortos solos']=dict(t=round(float(nw_t(ts.values)),2),sharpe=round(float(np.sqrt(252)*ts.mean()/ts.std()),2),corr_largos=round(float(ts.corr(var.daily(T[T.lado==1]))),2))
# bootstrap of Sharpe difference (combo - long), 5-day blocks
rng=np.random.default_rng(1);a=rL.values;b=rC.values;m=len(a);diff=[]
for _ in range(2000):
  ids=((rng.integers(m,size=m//5+1)[:,None]+np.arange(5)).ravel()[:m])%m
  diff.append(np.sqrt(252)*(b[ids].mean()/b[ids].std()-a[ids].mean()/a[ids].std()))
stat['dif_sharpe']=dict(media=round(float(np.mean(diff)),2),p_mejora=round(float((np.array(diff)>0).mean()),3),ic90=[round(float(x),2) for x in np.percentile(diff,[5,95])])
stat['Vann']=round(Vann,4);stat['N']=60
print(json.dumps(stat,indent=1))
json.dump(dict(S=S,stat=stat),open('tab.json','w'),indent=1,default=str)
