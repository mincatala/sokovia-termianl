import pandas as pd,numpy as np
cal=pd.to_datetime(pd.read_csv('/tmp/ctl/calendario.csv').iloc[:,0])
def load(f):
  x=pd.read_csv(f'/tmp/fut/{f}_1min.csv',encoding='utf-8-sig')
  t=pd.to_datetime(x.Date+' '+x.Time)+pd.Timedelta(minutes=59)   # Chicago end-of-bar -> NY start-of-bar
  x.index=t;x=x[~x.index.duplicated()]
  x['d']=x.index.normalize();x['m']=x.index.hour*60+x.index.minute
  return x[(x.m>=570)&(x.m<960)]
out={}
for f in ['MNQ','MES','MYM','M2K']:
  x=load(f);x=x[x.d.isin(cal)]
  out[f]={k:x.pivot_table(index='d',columns='m',values=k).reindex(cal) for k in ['Open','High','Low','Close']}
  print(f,len(x))
pd.to_pickle(out,'/tmp/ps2/piv.pkl')
