import sys;sys.path.insert(0,'/tmp/imp')
import pandas as pd,numpy as np,json
from statistics import NormalDist
N01=NormalDist()
H=pd.read_pickle('Rhl.pkl');k='Maker entrada / taker salida · L+S½';kl='Maker entrada / taker salida · largos'
exec(open('sims.py').read().split('# ---- estadística')[1].split('trialSR=')[0])  # nw_t, skew_kurt, dsr
trialSR=[0.83,0.87,0.66,0.69,0.72,0.39,0.62,0.83,0.62,0.78,0.86,0.55,0.83,0.83,0.55,0.90,0.76,0.94,0.92,0.91,0.62,0.88,1.02,0.54,0.94,0.99,0.53,0.96,0.91,0.97,1.11,1.26,0.85,0.96,1.08]
V=float(np.var(trialSR,ddof=1));st={}
for n,key in [('L+S½',k),('largos',kl),('taker L+S½','Taker/taker (crecimiento activo) · L+S½')]:
  r=H[key][1]
  for per,rr in [('15-25',r),('24-25',r['2024':])]:
    t=nw_t(rr.values);p=2*(1-N01.cdf(abs(t)));res=dict(t=round(float(t),2),p=round(float(p),4))
    if per=='15-25':psr,d,sr0=dsr(rr.values,64,V);res.update(psr=round(psr,3),dsr=round(d,3),sr0=round(float(sr0),2))
    st[n+' '+per]=res
print(st)
r=H[k][1].values;m=len(r);rng=np.random.default_rng(3);mc={}
for Hh,lab in [(252,'1y'),(1260,'5y')]:
  P=np.empty((5000,Hh))
  for i in range(5000):
    ids=((rng.integers(m,size=Hh//5+1)[:,None]+np.arange(5)).ravel()[:Hh])%m;P[i]=np.cumprod(1+r[ids])
  np.save(f'Phl{lab}.npy',P[:300]);f=P[:,-1];dd=(P/np.maximum.accumulate(P,axis=1)-1).min(1)
  u=P[:1000]<np.maximum.accumulate(P[:1000],axis=1);run=np.array([max(len(s) for s in ''.join('1' if x else '0' for x in row).split('0')) for row in u])/252
  mc[lab]=dict(p5=round(1000*np.percentile(f,5)),p50=round(1000*np.median(f)),p95=round(1000*np.percentile(f,95)),perder=round(100*(f<1).mean(),1),dd50=round(100*np.median(dd),1),dd95=round(100*np.percentile(dd,5),1),racha50=round(float(np.median(run)),2),racha95=round(float(np.percentile(run,95)),2),p_racha1=round(float((run>1).mean()),2))
print(mc)
e,rr=H[k];yr=((1+rr).groupby(rr.index.year).prod()-1)*100;print('anual',yr.round(1).to_dict())
T=pd.read_pickle('T.pkl');T['bp']=T.lado*(T.salida/T.entrada-1)*1e4-1.8
for n,t in [('L',T[T.lado==1]),('S',T[T.lado==-1])]:print(n,round((t.bp>0).mean()*100,1),round(t.bp[t.bp>0].sum()/-t.bp[t.bp<0].sum(),2))
json.dump(dict(st=st,mc=mc,anual=yr.round(1).to_dict(),V=V),open('hlfin.json','w'),indent=1,default=str)
