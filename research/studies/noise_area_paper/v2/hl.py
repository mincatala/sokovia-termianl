import sys;sys.path.insert(0,'/tmp/imp')
import var,pandas as pd,numpy as np,json
A=var.A;T=pd.read_pickle('T.pkl')
def sim(t,cap,fin,fout,sp_bp=0.6,levL=2,levS=1,shorts=True):
  if not shorts:t=t[t.lado==1]
  dates=A.index;pnl=pd.Series(0.0,index=dates);eq=cap;prior=None;ct=0
  for r in t.itertuples():
    if r.fecha!=prior:prior=r.fecha;day=eq
    lev=levL if r.lado==1 else levS
    q=np.floor(day*lev*r.peso/r.entrada/1e-4)*1e-4
    if q*r.entrada<10:continue
    g=q*r.lado*(r.salida-r.entrada);c=q*r.entrada*fin+q*r.salida*fout+q*r.entrada*sp_bp/1e4
    pnl[r.fecha]+=g-c;eq+=g-c;ct+=c
  e=cap+pnl.cumsum();ret=pnl/e.shift(fill_value=cap);return e,ret,ct
def st(e,r,cap):
  yrs=len(r)/252;return dict(final=round(float(e.iloc[-1])),anual=round(100*((e.iloc[-1]/cap)**(1/yrs)-1),1),sharpe=round(float(np.sqrt(252)*r.mean()/r.std()),2),s1523=round(float(np.sqrt(252)*r[:'2023'].mean()/r[:'2023'].std()),2),s2425=round(float(np.sqrt(252)*r['2024':].mean()/r['2024':].std()),2),dd=round(100*(e/e.cummax().clip(lower=cap)-1).min(),1))
SC={'Taker/taker (crecimiento activo)':(0.00009,0.00009),'Maker entrada / taker salida':(0.00003,0.00009),'Maker/maker':(0.00003,0.00003),'Sin modo crecimiento (taker 0,09 %)':(0.0009,0.0009)}
out={};R={}
for n,(a,b) in SC.items():
  for sh in (False,True):
    e,r,c=sim(T,1000,a,b,shorts=sh);k=n+(' · L+S½' if sh else ' · largos');out[k]=dict(st(e,r,1000),costes=round(c),rt_bp=round((a+b)*1e4+0.6,2));R[k]=(e,r);print(k,out[k])
json.dump(out,open('hl.json','w'),indent=1);pd.to_pickle(R,'Rhl.pkl')
