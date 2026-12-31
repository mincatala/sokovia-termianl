import var,pandas as pd,numpy as np
A=var.A
def combo(cost=2.0,**kw):
  t=var.trades(side='B',**kw);rl=var.daily(t[t.lado==1],cost=cost);rs=var.daily(t[t.lado==-1],cost=cost);return rl,rs
rl,rs=combo();y=rl+.5*rs;f=rl[:'2023'].std()/y[:'2023'].std();y=y*f;y.to_pickle('y.pkl');rl.to_pickle('rl.pkl')
sh=lambda r:round(np.sqrt(252)*r.mean()/r.std(),2)
# stagnation
def under(r):
  e=(1+r).cumprod();pk=e.cummax();rows=[];i=0;d=e.index
  start=None
  for j in range(len(e)):
    if e.iloc[j]<pk.iloc[j]:
      if start is None:start=j
    elif start is not None:
      seg=e.iloc[start-1:j+1];rows.append((d[start-1].date(),seg.idxmin().date(),d[j].date(),round(100*(seg.min()/seg.iloc[0]-1),1),j-start+1));start=None
  if start is not None:seg=e.iloc[start-1:];rows.append((d[start-1].date(),seg.idxmin().date(),None,round(100*(seg.min()/seg.iloc[0]-1),1),len(e)-start+1))
  return pd.DataFrame(rows,columns=['pico','valle','recupera','caida','sesiones']).sort_values('sesiones',ascending=False)
for n,r in [('base',rl),('combo',y)]:
  u=under(r);print(n,'\n',u.head(6).to_string(index=False))
  print('frac tiempo en caida',round((((1+r).cumprod()<(1+r).cumprod().cummax())).mean(),2))
# rolling 12m sharpe
for n,r in [('base',rl),('combo',y)]:
  rs12=r.rolling(252).apply(lambda v:np.sqrt(252)*v.mean()/v.std());print(n,'Sharpe12m<0 frac',round((rs12<0).mean(),2),'min',round(rs12.min(),2),rs12.idxmin().date())
  print(' ventanas 12m perdiendo',round(((1+r).rolling(252).apply(np.prod,raw=True)<1).mean(),2))
# delay
for px in ['Q']:
  a,b=combo(px=px);z=(a+.5*b)*f;print('retraso 2 min',sh(z[:'2023']),sh(z['2024':]),'base',sh(a[:'2023']),sh(a['2024':]))
for c in [1,3,4]:
  a,b=combo(cost=c);z=(a+.5*b)*f;print('coste',c,sh(z),'base',sh(a))
G=[]
for look in [10,14,20]:
  for k in [.8,1,1.2]:
    a,b=combo(look=look,k=k);z=a+.5*b;G.append((look,k,sh(z[:'2023']),sh(z['2024':]),sh(a[:'2023'])))
print(pd.DataFrame(G,columns=['look','k','combo15-23','combo24-25','base15-23']).to_string(index=False))
for w in [.25,.5,.75]:z=rl+w*rs;print('peso cortos',w,sh(z[:'2023']),sh(z['2024':]))
# regimes known ex-ante
c=var.d.X.dropna();vol=c.pct_change().rolling(20).std().shift().reindex(A.index)
q=vol.rank(pct=True);ma=(var.d.prev>c.rolling(50).mean().reindex(var.d.index).ffill().shift()).reindex(A.index)
for n,r in [('base',rl),('combo',y),('cortos',rs)]:
  print(n,'vol baja/media/alta',[sh(r[(q>lo)&(q<=hi)]) for lo,hi in [(0,1/3),(1/3,2/3),(2/3,1)]],'tendencia alcista/bajista',sh(r[ma]),sh(r[~ma]))
# day concentration
for n,r in [('base',rl),('combo',y)]:
  s=r.sort_values(ascending=False);tot=np.log1p(r).sum()
  print(n,'sin 10 mejores dias Sharpe',sh(r.drop(s.index[:10])),'sin 20',sh(r.drop(s.index[:20])),'top10 share',round(np.log1p(s[:10]).sum()/tot,2))
