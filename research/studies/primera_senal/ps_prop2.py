import pandas as pd,numpy as np
exec(open("/tmp/res/ps_prop.py").read().split("def topstep")[0]);allidx=np.arange(len(pnl));rec=np.where(LV.index>="2025-01-01")[0]
def ts_eval(nc,seq):
  bal=peak=best=0
  for k,i in enumerate(seq):
    x=nc*pnl[i];lo=nc*mae[i];mll=min(peak,2000)-2000
    if bal+lo<=mll:return 0,k+1
    bal+=x;peak=max(peak,bal);best=max(best,x)
    if bal>=3000 and best<=0.55*bal:return 1,k+1
  return 0,len(seq)
def ts_fund(nc,seq):
  bal=peak=0;first=False;wins=0;paid=0;npay=0
  for k,i in enumerate(seq):
    x=nc*pnl[i];lo=nc*mae[i];mll=0 if first else min(peak,2000)-2000
    if bal+lo<=mll:return paid,npay,k+1,0
    bal+=x;peak=max(peak,bal)
    if x>=150:wins+=1
    if wins>=5 and bal>0:
      amt=min(0.5*bal,2000)
      if amt>=125:paid+=0.9*amt;bal-=amt;first=True;wins=0;npay+=1
  return paid,npay,len(seq),1
def ap_eval(nc,seq):
  bal=peak=0
  for k,i in enumerate(seq[:21]):
    x=max(nc*pnl[i],-1000);bal+=x
    if bal<=peak-2000:return 0,k+1
    peak=max(peak,bal)
    if bal>=3000:return 1,k+1
  return 0,min(21,len(seq))
def ap_fund(nc,seq):
  nc=min(nc,40);bal=peak=0;lock=False;q=0;npay=0;paid=0;caps=[1500,1500,2000,2500,2500,3000];ps=[]
  for k,i in enumerate(seq):
    x=nc*pnl[i];bal+=x;thr=100 if lock else peak-2000
    if bal<=thr:return paid,npay,k+1,0
    peak=max(peak,bal);lock=lock or peak>=2100;ps.append(x);q+=x>=250;tot=sum(ps)
    if q>=5 and bal>=2600 and tot>0 and max(ps)<=0.5*tot:
      amt=min(caps[npay],bal-2100)
      if amt>=500:paid+=amt;bal-=amt;npay+=1;q=0;ps=[]
      if npay==6:return paid,npay,k+1,1
  return paid,npay,len(seq),1
FIRMS={'Topstep':(ts_eval,ts_fund,lambda days:49*(1+days//21),149),'Apex':(ap_eval,ap_fund,lambda days:20.27,79)}
H=252;NP=2000
for nm,pool in [('histórico 2019-26',allidx),('solo 2025-26',rec)]:
  print('=====',nm)
  for nc in [2,3,4,6,8]:
    I=paths(pool,H*3,P=NP)
    for firm,(fe,ff,fee,act) in FIRMS.items():
      p1=[];fpaid=[];fnp=[];fsurv=[];yr=[]
      for p in range(NP):
        seq=I[p];ok,dd=fe(nc,seq[:H]);p1.append(ok)
        if ok:
          pd_,npy,dl,sv=ff(nc,seq[dd:dd+H]);fpaid.append(pd_);fnp.append(npy);fsurv.append(sv)
        # un año con reinicios: comprar prueba, si pasa operar fondeada; si se pierde, volver a empezar
        d=0;cost=0;cash=0
        while d<H:
          ok,dd=fe(nc,seq[d:H]);cost+=fee(dd);d+=dd
          if ok and d<H:
            cost+=act;pd_,npy,dl,sv=ff(nc,seq[d:H]);cash+=pd_;d+=dl
            if sv:break
        yr.append(cash-cost)
      yr=np.array(yr);fpaid=np.array(fpaid)
      print(f'  {firm:7s} {nc} MNQ | pasa al 1.er intento {100*np.mean(p1):5.1f}% | fondeada: ≥1 cobro {100*(fpaid>0).mean():5.1f}%  cobro medio {fpaid.mean():6.0f}$  sobrevive 1 año {100*np.mean(fsurv):5.1f}% | año con reinicios: neto medio {yr.mean():6.0f}$  mediana {np.median(yr):6.0f}$  P(neto>0) {100*(yr>0).mean():4.1f}%')
