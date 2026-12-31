import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
prevs=pd.read_pickle('/tmp/ps2/prevs.pkl');CB=1.8e-4
T='MNQ';one,side,en,ex=build(T,1,0,prevs[T]);s=side.values
O=P[T]['Open'];H=P[T]['High'];L=P[T]['Low'];mins=list(O.columns)
out={st:np.zeros(len(cal)) for st in [None,0.005,0.0075,0.01,0.015,0.02]}
for i,d in enumerate(cal):
  if s[i]==0:continue
  row=O.loc[d]
  if s[i]==1:m0=[m for m in range(601,901,5) if row.get(m)==en[i]][0];m1=959
  else:m0,m1=631,690
  o=O.loc[d,m0:m1-1].values;h=H.loc[d,m0:m1-1].values;l=L.loc[d,m0:m1-1].values
  for st in out:
    rr=s[i]*(ex[i]/en[i]-1)
    if st is not None:
      if s[i]==1:
        hit=np.where(l<=en[i]*(1-st))[0]
        if len(hit):k=hit[0];px=min(en[i]*(1-st),o[k]) if np.isfinite(o[k]) else en[i]*(1-st);rr=px/en[i]-1-0.5e-4
      else:
        hit=np.where(h>=en[i]*(1+st))[0]
        if len(hit):k=hit[0];px=max(en[i]*(1+st),o[k]) if np.isfinite(o[k]) else en[i]*(1+st);rr=-(px/en[i]-1)-0.5e-4
    out[st][i]=rr-CB
R=pd.DataFrame({('sin stop' if k is None else f'stop {k*100:g}%'):v for k,v in out.items()},index=cal)
R.to_pickle('/tmp/ps2/stops.pkl')
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
for c in R:print(f'{c:10s} SR {sh(R[c]):.2f} | 19-22 {sh(R[c][:"2022"]):.2f} 23-24 {sh(R[c]["2023":"2024"]):.2f} 25-26 {sh(R[c]["2025":]):.2f} | peor {R[c].min()*100:.2f}% | win {100*(R[c][s!=0]>0).mean():.0f}%')
