import pandas as pd,numpy as np
from statistics import NormalDist
N_=NormalDist()
D1=pd.read_pickle('/tmp/mr/d1.pkl');D23=pd.read_pickle('/tmp/mr/d23.pkl')
cal=__import__('sys').path.insert(0,'/tmp/res')
exec(open('/tmp/res/mr.py').read().split('n=len(cal)')[0].split('F={}')[0])
conf={'R1a':('2006','2026-12-31'),'R1b':('2006','2026-12-31'),'R1c':('2006','2026-12-31'),'R2a':('2016','2026-12-31'),'R2b':('2016','2026-12-31'),'R3a':('2015','2026-12-31'),'R3b':('2015','2026-12-31')}
allO={**D1,**D23};S={};P={}
for k,(a,b) in conf.items():
  m=(cal>=a)&(cal<=b);x=np.nan_to_num(allO[k]['ser'][m]);S[k]=x;P[k]=max(allO[k]['res']['placebo_p'],0.0005)
srd={k:x.mean()/x.std() for k,x in S.items()}
def dsr(k,N,V=None):
  x=S[k];T=len(x);sk=pd.Series(x).skew();ku=pd.Series(x).kurt()+3
  V=np.var(list(srd.values()),ddof=1) if V is None else V
  g=0.5772156649;e=np.e
  sr0=np.sqrt(V)*((1-g)*N_.inv_cdf(1-1/N)+g*N_.inv_cdf(1-1/(N*e)))
  s=srd[k];z=(s-sr0)*np.sqrt(T-1)/np.sqrt(1-sk*s+(ku-1)/4*s*s)
  return N_.cdf(z),sr0*np.sqrt(252)
print('annual SR conf',{k:round(v*np.sqrt(252),2) for k,v in srd.items()})
print('std of annual SRs',round(np.std([v*np.sqrt(252) for v in srd.values()],ddof=1),2))
for k in ['R1a','R2b']:
  for N in (7,60):
    d,s0=dsr(k,N);print(k,'N',N,'DSR',round(d,3),'SR0 annual',round(s0,2))
  d,s0=dsr('R1a',7,V=(0.5/np.sqrt(252))**2) if k=='R1a' else (None,None)
# BH
ps=sorted(P.items(),key=lambda x:x[1]);m=len(ps);ok=[]
for i,(k,p) in enumerate(ps,1):
  print(k,p,'thr',round(0.10*i/m,4))
