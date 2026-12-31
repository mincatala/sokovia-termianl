import sys,json;sys.path.insert(0,'/tmp/imp')
import var,pandas as pd,numpy as np
A=var.A;CB=1.8e-4
ms=list(range(30,390,30))
Cm={m:A['C'+str(m)] for m in ms}
step={};prev=A.O
for m in ms:step[m]=(Cm[m]/prev-1).abs();prev=Cm[m]
path={};acc=0
for m in ms:acc=acc+step[m];path[m]=acc
rv={m:(path[m]/path[m].rolling(14).mean().shift()).clip(0.5,2) for m in ms}
v=json.load(open('/tmp/yd/VIX.json'))['chart']['result'][0];V=pd.Series(v['indicators']['quote'][0]['close'],index=pd.to_datetime(v['timestamp'],unit='s').normalize());V=V[~V.index.duplicated()].reindex(A.index).ffill()
vx=(V.shift()/V.shift().rolling(20).mean()).clip(0.5,2)
def trades(mult):
  a=A;U={};D={}
  for m in ms:
    sc=(a['C'+str(m)]/a.O-1).abs().rolling(14).mean().shift()*mult(m)
    U[m]=(np.maximum(a.O,a.prev)*(1+sc)).values;D[m]=(np.minimum(a.O,a.prev)*(1-sc)).values
  cols={m:(a['C'+str(m)].values,a['V'+str(m)].values,a['P'+str(m)].values) for m in ms};log=[]
  for i,(dt,w,E) in enumerate(zip(a.index,a.w.values,a.E.values)):
    if w<=0:continue
    pos=0
    for m in ms:
      cl,vw,p=cols[m][0][i],cols[m][1][i],cols[m][2][i];u,dn=U[m][i],D[m][i]
      if not np.isfinite(cl+vw+p+u+dn):continue
      if pos==1 and cl<=vw:log.append((dt,1,en,p,w));pos=0
      elif pos==-1 and cl>=vw:log.append((dt,-1,en,p,w));pos=0
      if pos==0:
        if cl>vw and cl>u:pos=1;en=p
        elif cl<vw and cl<dn:pos=-1;en=p
    if pos:log.append((dt,pos,en,E,w))
  t=pd.DataFrame(log,columns=['fecha','lado','entrada','salida','peso'])
  lev=np.where(t.lado==1,2,1);r=pd.Series(np.asarray(t.peso*lev*(t.lado*(t.salida/t.entrada-1)-CB)),index=t.fecha).groupby(level=0).sum().reindex(A.index,fill_value=0)
  return r,len(t)
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
V_={'V0 paper':lambda m:1,'V1 ruido de hoy':lambda m:rv[m].fillna(1),'V1b raíz':lambda m:np.sqrt(rv[m].fillna(1)),'V2 VIX':lambda m:vx.fillna(1)}
R={}
for k,f in V_.items():
  r,n=trades(f);R[k]=r;e=(1+r).cumprod()
  print(f'{k:18s} ops {n:4d} SR {sh(r):.2f} | 15-21 {sh(r[:"2021"]):.2f} | 22-25 {sh(r["2022":]):.2f} | anual {100*(e.iloc[-1]**(252/len(r))-1):.1f}% DD {(e/e.cummax()-1).min()*100:.1f}%')
rng=np.random.default_rng(0);b=R['V0 paper'].values;m=len(b)
for k in list(R)[1:]:
  a=R[k].values;dd=[]
  for _ in range(2000):
    ids=((rng.integers(m,size=m//5+1)[:,None]+np.arange(5)).ravel()[:m])%m;dd.append(sh(pd.Series(a[ids]))-sh(pd.Series(b[ids])))
  print(k,'ΔSR',round(sh(R[k])-sh(R['V0 paper']),2),'P(mejora)',round((np.array(dd)>0).mean(),2))
pd.to_pickle(R,'ruido_R.pkl')
