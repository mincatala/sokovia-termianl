import pandas as pd,numpy as np
P=pd.read_pickle('/tmp/ps2/piv.pkl')
cal=P['MNQ']['Open'].index
d0=pd.read_csv('/tmp/ctl/MNQ_dia.csv',index_col=0,parse_dates=True)
def prevclose(f):
  x=pd.read_csv(f'/tmp/fut/{f}_1min.csv',encoding='utf-8-sig');t=pd.to_datetime(x.Date+' '+x.Time)+pd.Timedelta(minutes=59)
  s=pd.Series(x.Close.values,index=t);s=s[~s.index.duplicated()];m=s.index.hour*60+s.index.minute
  s=s[(m>=570)&(m<960)];last=s.groupby(s.index.normalize()).last();lt=s.index.to_series().groupby(s.index.normalize()).last()
  return last.shift().reindex(cal),lt
CHK=list(range(600,900,5))  # 10:00..14:55
def build(T,MULT,cost_rt,prev=None,longonly=False,short=True,wick=0.4,look=20,minobs=15,idx=True,gapf=True,k=1.0,chk_end=900,exitm=959):
  O={f:P[f]['Open'][570] for f in P}
  CH=[m for m in CHK if m<chk_end]
  c=np.stack([np.stack([P[f]['Close'][m-1].values for f in ['MNQ','MES','MYM','M2K']],1) for m in CH],1)  # day,chk,4
  op=np.stack([O[f].values for f in ['MNQ','MES','MYM','M2K']],1)
  ti=['MNQ','MES','MYM','M2K'].index(T)
  cT=np.stack([P[T]['Close'][m-1].values for m in CH],1)
  enT=np.stack([P[T]['Open'][m+1].values if (m+1) in P[T]['Open'] else np.nan for m in CH],1)
  exT=P[T]['Open'][exitm].values;oT=P[T]['Open'][570].values
  ret=np.log(cT/oT[:,None]);band=pd.DataFrame(np.abs(ret)).rolling(look,min_periods=minobs).mean().shift().values
  gap=pd.Series(oT/prev.values-1,index=cal)
  sig=(ret>band)&((c>op[:,None,:]).all(2) if idx else True)&((gap.values[:,None]>=0) if gapf else True)
  j=sig.argmax(1);go=sig.any(1)
  en=enT[np.arange(len(cal)),j]
  lng=pd.Series(np.where(go,MULT*(exT-en)-cost_rt,0),index=cal)
  # short leg
  H=P[T]['High'].loc[:,570:629].max(1);L=P[T]['Low'].loc[:,570:629].min(1);C1=P[T]['Close'][629];n=P[T]['Close'].loc[:,570:629].notna().sum(1)
  med=gap.abs().dropna().rolling(look).median().reindex(cal).ffill().shift()
  ent=P[T]['Open'][631];sal=P[T]['Open'][690]
  hs=(gap>med)&((H-np.maximum(O[T],C1))>wick*(H-L))&(n==60)&ent.notna()&sal.notna()
  sh=(MULT*(ent-sal)-cost_rt).where(hs,0)
  if longonly or not short:return lng,pd.Series(np.where(go,1,0),index=cal),en,exT
  one=lng.where(~(hs&(~go|(j>=7))),sh)
  side=pd.Series(np.where(hs&(~go|(j>=7)),-1,np.where(go,1,0)),index=cal)
  return one,side,np.where(side==-1,ent,en),np.where(side==-1,sal,exT)
if __name__=='__main__':
  prev=d0.prev.reindex(cal)
  one,side,_,_=build('MNQ',2,3.72,prev)
  orig=pd.read_csv('/tmp/ctl/original.csv',index_col=0,parse_dates=True)
  print('rebuild trades',(one!=0).sum(),'sum',round(one.sum(),2),'| original 387 12533.36')
  o=orig.neto.reindex(cal,fill_value=0);diff=(one-o).abs()
  print('días distintos',(diff>0.01).sum());print(pd.DataFrame({'mine':one,'orig':o})[diff>0.01].head(10))
  myprev,_=prevclose('MNQ');print('prev igual a MNQ_dia:',np.allclose(myprev.dropna(),prev.reindex(myprev.dropna().index),equal_nan=True),(myprev-prev).abs().max())

def prevclose2(f):
  import json
  r=json.load(open('/tmp/yd/SPY.json'))['chart']['result'][0];nyse=pd.DatetimeIndex(pd.to_datetime(r['timestamp'],unit='s').normalize()).unique()
  x=pd.read_csv(f'/tmp/fut/{f}_1min.csv',encoding='utf-8-sig');t=pd.to_datetime(x.Date+' '+x.Time)+pd.Timedelta(minutes=59)
  s=pd.Series(x.Close.values,index=t);s=s[~s.index.duplicated()];d=s.index.normalize();m=s.index.hour*60+s.index.minute
  full=s[(m>=570)&(m<=959)].groupby(d[(m>=570)&(m<=959)]).last()
  early=s[(m>=570)&(m<=779)].groupby(d[(m>=570)&(m<=779)]).last()
  ny=nyse[(nyse>=cal.min()-pd.Timedelta(days=10))&(nyse<=cal.max())]
  cl=pd.Series([full.get(dd,np.nan) if dd in cal else early.get(dd,np.nan) for dd in ny],index=ny)
  return cl.shift().reindex(cal)
