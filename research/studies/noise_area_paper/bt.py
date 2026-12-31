import numpy as np,pandas as pd,sys
d=pd.read_csv('/tmp/mnq/z/NQ.csv',index_col=0,parse_dates=True)
c=d.X.dropna();d['prev']=c.reindex(d.index).ffill().shift()
d['w']=(.01/c.pct_change().rolling(20).std()).clip(upper=1).reindex(d.index).ffill().shift().fillna(0)
A=d[~d.breve&(d.N>=375)].copy()
def trades(look=14,k=1.0):
  a=A;U={}
  for m in range(30,390,30):
    s=str(m);sc=(a['C'+s]/a.O-1).abs().dropna().rolling(look).mean().reindex(a.index).ffill().shift()
    U[m]=(np.maximum(a.O,a.prev)*(1+k*sc)).values
  log=[]
  cols={m:(a['C'+str(m)].values,a['V'+str(m)].values,a['P'+str(m)].values) for m in range(30,390,30)}
  for i,(dt,w,E) in enumerate(zip(a.index,a.w.values,a.E.values)):
    if w<=0:continue
    held=False
    for m in range(30,390,30):
      cl,vw,p=cols[m][0][i],cols[m][1][i],cols[m][2][i]
      if np.isfinite(cl+vw+p):
        if held and cl<=vw: log.append((dt,st,m+1,en,p,w));held=False
        elif not held and cl>vw and cl>U[m][i]: st=m+1;en=p;held=True
    if held: log.append((dt,st,389,en,E,w))
  return pd.DataFrame(log,columns=['fecha','ini','fin','entrada','salida','peso'])
def sim(t,cap=1000,lev=1,spread=1.5,slip=0.5,step=0.01,first='2015-01-01',last='2025-12-31',minsize=0.01):
  t=t[t.fecha.between(first,last)];dates=A.loc[first:last].index
  eq=cap;pnl=pd.Series(0.0,index=dates);rows=[]
  for r in t.itertuples():
    if r.fecha not in pnl.index:continue
    size=np.floor(eq*lev*r.peso/r.entrada/step)*step  # $ per point
    if size<minsize:continue
    gross=size*(r.salida-r.entrada);cost=size*(spread+2*slip/2*2/2)  # spread RT + slip
    cost=size*(spread+slip)
    net=gross-cost;pnl[r.fecha]+=net;eq+=net
    rows.append((r.fecha,r.ini,r.fin,size,r.entrada,r.salida,gross,cost,net,eq))
  e=cap+pnl.cumsum();ret=pnl/e.shift(fill_value=cap)
  return e,ret,pd.DataFrame(rows,columns=['fecha','ini','fin','usd_pt','entrada','salida','bruto','coste','neto','capital'])
def st(e,ret,cap):
  yrs=len(ret)/252;dd=(e/e.cummax().clip(lower=cap)-1).min()
  return dict(final=round(e.iloc[-1],0),anual=round(100*((e.iloc[-1]/cap)**(1/yrs)-1),2),sharpe=round(np.sqrt(252)*ret.mean()/ret.std(),2),DD=round(100*dd,1))
