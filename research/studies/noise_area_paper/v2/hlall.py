import sys;sys.path.insert(0,'/tmp/imp');sys.path.insert(0,'/tmp/fp')
import var,pandas as pd,numpy as np,json
from statistics import NormalDist
N01=NormalDist();A=var.A
CB=1.8e-4  # maker entrada 0,3 pb + taker salida 0,9 pb + 0,6 pb diferencial/desliz.
def dr(t,cb=CB,wS=.5,levL=2):
  r=t.peso*levL*np.where(t.lado==1,1,wS)*(t.lado*(t.salida/t.entrada-1)-cb)
  return pd.Series(r.values,index=t.fecha).groupby(level=0).sum().reindex(A.index,fill_value=0)
sh=lambda r:round(float(np.sqrt(252)*r.mean()/r.std()),2)
T=pd.read_pickle('T.pkl');out={}
L=dr(T[T.lado==1]);C=dr(T);S=dr(T[T.lado==-1],wS=1)
out['largos']=[sh(L),sh(L[:'2023']),sh(L['2024':])];out['combo']=[sh(C),sh(C[:'2023']),sh(C['2024':])];out['cortos']=[sh(S),sh(S[:'2023']),sh(S['2024':])]
for w in [.25,.5,.75,1]:out[f'peso{w}']=[sh(dr(T,wS=w)[:'2023']),sh(dr(T,wS=w)['2024':])]
rng=np.random.default_rng(1);a=L.values;b=C.values;m=len(a);d=[]
for _ in range(3000):
  ids=((rng.integers(m,size=m//5+1)[:,None]+np.arange(5)).ravel()[:m])%m;d.append(np.sqrt(252)*(b[ids].mean()/b[ids].std()-a[ids].mean()/a[ids].std()))
out['dif']=dict(media=round(float(np.mean(d)),2),p=round(float((np.array(d)>0).mean()),3),ic90=[round(float(x),2) for x in np.percentile(d,[5,95])])
print(out)
# shorts by year
print('cortos por año %',(S.groupby(S.index.year).sum()*100).round(1).to_dict())
# ablation with HL cost
V={'Motor completo':{},'Sin condición VWAP en la entrada':dict(vwin=False),'Sin banda de ruido (solo VWAP)':dict(band=False),'Sin salida por VWAP (hasta el cierre)':dict(exitvw=False),'Sin la revisión de las 10:00':dict(first=60)}
ab=[]
for n,kw in V.items():
  t=var.trades(side='B',**kw);c=dr(t);ab.append((n,len(t),sh(c[:'2023']),sh(c['2024':])))
t=T.assign(peso=np.where(T.peso>0,1.0,0));c=dr(t);ab.append(('Sin peso por volatilidad (tamaño fijo)',len(t),sh(c[:'2023']),sh(c['2024':])))
ab=pd.DataFrame(ab,columns=['variante','ops','L+S/2 15-23','L+S/2 24-25']);print(ab);ab.to_csv('abl_hl.csv',index=False)
# cost sensitivity
out['coste']={f'{c:.1f}':sh(dr(T,cb=c*1e-4)) for c in [0.6,1.2,1.8,2.4,3.6,5.0]}
out['coste2425']={f'{c:.1f}':sh(dr(T,cb=c*1e-4)['2024':]) for c in [0.6,1.2,1.8,2.4,3.6,5.0]}
# delay 2 min
t=var.trades(side='B',px='Q');c=dr(t);out['retraso']=[sh(c[:'2023']),sh(c['2024':])]
# WF
G={}
for look in [10,14,20]:
  for k in [.8,1,1.2]:G[(look,k)]=dr(var.trades(look=look,k=k,side='B'))
wf=[];ch=[]
for Y in range(2018,2026):
  best=max(G,key=lambda p:sh(G[p][str(Y-3):str(Y-1)]));ch.append((Y,)+best);wf.append(G[best][str(Y)])
wf=pd.concat(wf);fx=G[(14,1)]['2018':]
out['wf']=dict(wf=sh(wf),fijo=sh(fx),wf2425=sh(wf['2024':]),fijo2425=sh(fx['2024':]),eleccion=ch,grid={f'{a}/{b}':sh(v[:'2023']) for (a,b),v in G.items()})
pd.to_pickle((wf,fx),'wf_hl.pkl')
# top days
s=C.sort_values(ascending=False);out['sin10']=sh(C.drop(s.index[:10]));out['top10share']=round(float(np.log1p(s[:10]).sum()/np.log1p(C).sum()),2)
# underwater
e=(1+C).cumprod();out['frac_bajo_max']=round(float((e<e.cummax()).mean()),2)
print(json.dumps(out,indent=0,default=str))
json.dump(out,open('hlall.json','w'),indent=1,default=str)
