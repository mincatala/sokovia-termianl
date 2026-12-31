import var,pandas as pd,numpy as np
sh=lambda r:round(np.sqrt(252)*r.mean()/r.std(),2)
def combo(t,cost=2.0,w=True):
  if not w:t=t.assign(peso=np.where(t.peso>0,1.0,0))
  rl=var.daily(t[t.lado==1],cost=cost);rs=var.daily(t[t.lado==-1],cost=cost);return rl,rl+.5*rs
V={'Motor completo':{},'Sin condición VWAP en la entrada':dict(vwin=False),'Sin banda de ruido (solo VWAP)':dict(band=False),'Sin salida por VWAP (hasta el cierre)':dict(exitvw=False),'Sin la revisión de las 10:00':dict(first=60)}
rows=[]
for n,kw in V.items():
  t=var.trades(side='B',**kw);l,c=combo(t);rows.append((n,len(t),sh(l[:'2023']),sh(l['2024':]),sh(c[:'2023']),sh(c['2024':])))
t=var.trades(side='B');l,c=combo(t,w=False);rows.append(('Sin peso por volatilidad (tamaño fijo)',len(t),sh(l[:'2023']),sh(l['2024':]),sh(c[:'2023']),sh(c['2024':])))
l,c=combo(t,cost=0);rows.append(('Motor sin costes',len(t),sh(l[:'2023']),sh(l['2024':]),sh(c[:'2023']),sh(c['2024':])))
d=pd.DataFrame(rows,columns=['variante','ops','largo 15-23','largo 24-25','L+S/2 15-23','L+S/2 24-25']);print(d.to_string(index=False));d.to_csv('abl.csv',index=False)
