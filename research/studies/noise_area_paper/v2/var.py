import numpy as np,pandas as pd,sys
sys.path.insert(0,'/tmp/pp');import bt
A=bt.A;d=bt.d
c=d.X.dropna();ma=c.rolling(50).mean().reindex(d.index).ffill().shift();up=(d.prev>ma).reindex(A.index).values
def trades(look=14,k=1.0,side='L',stop='vwap',maxent=99,filt=None,px='P',vwin=True,band=True,exitvw=True,first=30):
  a=A;U={};D={}
  for m in range(30,390,30):
    s=str(m);sc=(a['C'+s]/a.O-1).abs().dropna().rolling(look).mean().reindex(a.index).ffill().shift()
    U[m]=(np.maximum(a.O,a.prev)*(1+k*sc)).values;D[m]=(np.minimum(a.O,a.prev)*(1-k*sc)).values
  cols={m:(a['C'+str(m)].values,a['V'+str(m)].values,a[px+str(m)].values) for m in range(30,390,30)}
  log=[]
  for i,(dt,w,E) in enumerate(zip(a.index,a.w.values,a.E.values)):
    if w<=0:continue
    pos=0;n=0
    for m in range(first,390,30):
      cl,vw,p=cols[m][0][i],cols[m][1][i],cols[m][2][i];u,dn=U[m][i],D[m][i]
      if not np.isfinite(cl+vw+p):continue
      lstop=max(u,vw) if stop=='band' else vw; sstop=min(dn,vw) if stop=='band' else vw
      if exitvw and pos==1 and cl<=lstop: log.append((dt,1,en,p,w));pos=0
      elif exitvw and pos==-1 and cl>=sstop: log.append((dt,-1,en,p,w));pos=0
      if pos==0 and n<maxent:
        okL=filt is None or up[i]; okS=filt is None or not up[i]
        if (cl>vw or not vwin) and (cl>u or not band) and okL: pos=1;en=p;n+=1
        elif side=='B' and (cl<vw or not vwin) and (cl<dn or not band) and okS: pos=-1;en=p;n+=1
    if pos: log.append((dt,pos,en,E,w))
  return pd.DataFrame(log,columns=['fecha','lado','entrada','salida','peso'])
def daily(t,lev=2,cost=2.0):
  # return per day, size fixed fraction: notional = lev*peso*eq -> ret = lev*peso*(side*(x-e)-cost)/e
  r=t.peso*lev*(t.lado*(t.salida-t.entrada)-cost)/t.entrada
  return r.groupby(t.fecha).sum().reindex(A.index,fill_value=0)
def stats(r):
  return dict(sh=round(np.sqrt(252)*r.mean()/r.std(),2),an=round(100*((1+r).prod()**(252/len(r))-1),1),dd=round(100*((1+r).cumprod()/(1+r).cumprod().cummax()-1).min(),1))
