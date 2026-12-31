import sys;sys.path.insert(0,'/tmp/imp')
import var,pandas as pd,numpy as np,json
G={}
for look in [10,14,20]:
  for k in [.8,1,1.2]:
    t=var.trades(look=look,k=k,side='B');G[(look,k)]=var.daily(t[t.lado==1])+.5*var.daily(t[t.lado==-1])
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
wf=[];ch=[]
for Y in range(2018,2026):
  best=max(G,key=lambda p:sh(G[p][str(Y-3):str(Y-1)]));ch.append((Y,)+best);wf.append(G[best][str(Y)])
wf=pd.concat(wf);fixed=G[(14,1)]['2018':]
out=dict(wf=round(sh(wf),2),fijo=round(sh(fixed),2),wf2425=round(sh(wf['2024':]),2),fijo2425=round(sh(fixed['2024':]),2),eleccion=ch,
  wf_anual=round(100*((1+wf).prod()**(252/len(wf))-1),1),fijo_anual=round(100*((1+fixed).prod()**(252/len(fixed))-1),1),
  grid={f'{a}/{b}':round(sh(v[:'2023']),2) for (a,b),v in G.items()})
pd.to_pickle((wf,fixed,G),'wf.pkl');print(out)
R=pd.read_pickle('R.pkl');r=R['CFD 1.000 $ · L+S½'][1].values;m=len(r)
rng=np.random.default_rng(3);mc={}
for H,lab in [(252,'1y'),(1260,'5y')]:
  P=np.empty((5000,H))
  for i in range(5000):
    ids=((rng.integers(m,size=H//5+1)[:,None]+np.arange(5)).ravel()[:H])%m;P[i]=np.cumprod(1+r[ids])
  np.save(f'P{lab}.npy',P[:300]);f=P[:,-1];dd=(P/np.maximum.accumulate(P,axis=1)-1).min(1)
  u=P<np.maximum.accumulate(P,axis=1);run=np.array([max((len(s) for s in ''.join('1' if x else '0' for x in row).split('0')),default=0) for row in u[:1000]])/252
  mc[lab]=dict(p5=round(1000*np.percentile(f,5)),p50=round(1000*np.median(f)),p95=round(1000*np.percentile(f,95)),perder=round(100*(f<1).mean(),1),dd50=round(100*np.median(dd),1),dd95=round(100*np.percentile(dd,5),1),racha50=round(float(np.median(run)),2),racha95=round(float(np.percentile(run,95)),2))
print(mc);t=json.load(open('tab.json'));t['wf']=out;t['mc']=mc;json.dump(t,open('tab.json','w'),indent=1,default=str)
