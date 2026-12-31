import pandas as pd,numpy as np
R=pd.read_pickle('/tmp/ps2/stops.pkl');LV=pd.read_pickle('/tmp/ps2/lev.pkl')['MNQ']
CB=1.8e-4;NOT=27100*2;COST=3.72
r=R['stop 1%']+CB*(LV.side!=0)            # gross with stop (incl 0.5bp stop slip)
pnl=(r*NOT-COST*(LV.side!=0)).values       # $ per MNQ contract
mae=np.maximum(LV.mae.values,-0.0102)*NOT-COST*(LV.side!=0).values  # worst intraday $ per contract
mae=np.minimum(mae,pnl)
rng=np.random.default_rng(11)
def paths(idx_pool,n,P=20000,b=5):
  st=rng.choice(idx_pool,size=(P,(n+b-1)//b));return ((st[:,:,None]+np.arange(b)).reshape(P,-1)[:,:n])%len(pnl)
def topstep(nc,I):
  P,n=I.shape;out=[]
  for p in range(P):
    d=0;fees=0;paid=0;passed=False
    # ---- combine (re-buy on failure, until pass or 252 days)
    while d<n and not passed:
      fees+=49;bal=0;peak=0;best=0;start=d
      while d<n:
        if (d-start)%21==0 and d>start:fees+=49
        i=I[p,d];x=nc*pnl[i];lo=nc*mae[i];d+=1
        mll=min(peak,2000)-2000   # trails EOD peak, locks at 0 (start balance)
        if bal+lo<=mll:break
        bal+=x;peak=max(peak,bal);best=max(best,x)
        if bal>=3000 and best<=0.55*bal:passed=True;break
    if not passed:out.append((0,fees,0,0));continue
    fees+=149;dpass=d
    # ---- XFA
    bal=0;peak=0;first=False;wins=0;npay=0
    while d<n:
      i=I[p,d];x=nc*pnl[i];lo=nc*mae[i];d+=1
      mll=0 if first else min(peak,2000)-2000
      if bal+lo<=mll:break
      bal+=x;peak=max(peak,bal)
      if x>=150:wins+=1
      if wins>=5 and bal>0:
        amt=min(0.5*bal,2000)
        if amt>=125:paid+=0.9*amt;bal-=amt;first=True;wins=0;npay+=1
    out.append((1,fees,paid,npay))
  return np.array(out)
def apex(nc,I):
  P,n=I.shape;out=[]
  for p in range(P):
    d=0;fees=0;paid=0;passed=False
    while d<n and not passed:
      fees+=20.27;bal=0;peak=0;start=d
      while d<n and d-start<21:
        i=I[p,d];x=max(nc*pnl[i],-1000);d+=1   # DLL 1000 closes the trade
        bal+=x
        if bal<=peak-2000:break
        peak=max(peak,bal)
        if bal>=3000:passed=True;break
    if not passed:out.append((0,fees,0,0));continue
    fees+=79
    bal=0;peak=0;lock=False;q=0;npay=0;caps=[1500,1500,2000,2500,2500,3000];prof_since=[];
    ncp=min(nc,40)
    while d<n and npay<6:
      i=I[p,d];x=ncp*pnl[i];d+=1
      bal+=x
      thr=100 if lock else peak-2000
      if bal<=thr:break
      peak=max(peak,bal)
      if peak>=2100:lock=True
      prof_since.append(x)
      if x>=250:q+=1
      tot=sum(prof_since)
      if q>=5 and bal>=2600 and tot>0 and max(prof_since)<=0.5*tot:
        amt=min(caps[npay],bal-2100)
        if amt>=500:paid+=amt;bal-=amt;npay+=1;q=0;prof_since=[]
    out.append((1,fees,paid,npay))
  return np.array(out)
allidx=np.arange(len(pnl));rec=np.where(LV.index>='2025-01-01')[0]
act=LV.side.values!=0
t=pnl[act];print('por contrato MNQ (nocional actual 54.200 $): media',round(t.mean(),1),'$ win',round(100*(t>0).mean()),'% ganancia media',round(t[t>0].mean()),'pérdida media',round(t[t<=0].mean()),'peor',round(t.min()),'días con ≥150$ por contrato',round(100*(t>=150).mean()),'%')
for nm,pool in [('histórico 2019-26',allidx),('solo 2025-26',rec)]:
  print('=====',nm,'(1 año, 252 sesiones, 3000 caminos)')
  for nc in [2,3,4,5,6,8,10]:
    I=paths(pool,252,P=3000)
    for firm,f in [('Topstep',topstep),('Apex',apex)]:
      o=f(nc,I);ok=o[:,0]==1
      net=o[:,2]-o[:,1]
      print(f'  {firm:7s} {nc:2d} MNQ: P(pasar) {100*ok.mean():5.1f}%  cobros medios {o[:,2].mean():7.0f}$  coste medio {o[:,1].mean():5.0f}$  neto medio {net.mean():7.0f}$  mediana {np.median(net):6.0f}$  P(neto>0) {100*(net>0).mean():4.1f}%  nº pagos {o[ok,3].mean() if ok.any() else 0:.1f}  ROI {100*net.mean()/o[:,1].mean():6.0f}%')
