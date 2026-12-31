# Pivots RTH (NY bar start) for full-size NQ/ES/YM/RTY, NYSE calendar without early closes, 2006-01 .. 2026-05
import pandas as pd,numpy as np,json
r=json.load(open('/tmp/yd/SPY.json'))['chart']['result'][0]
nyse=pd.DatetimeIndex(pd.to_datetime(r['timestamp'],unit='s').normalize()).unique()
out={};early=set();info={}
for f in ['NQ','ES','YM','RTY']:
  x=pd.read_csv(f'/tmp/fut2/{f}_1min.csv',encoding='utf-8-sig')
  t=pd.to_datetime(x.Date+' '+x.Time)+pd.Timedelta(minutes=59)
  x.index=t;x=x[~x.index.duplicated()];d=x.index.normalize();m=x.index.hour*60+x.index.minute
  x=x.assign(d=d,m=m);x=x[(x.m>=570)&(x.m<960)&x.d.isin(nyse)]
  last=x.groupby('d').m.max();early|=set(last[last<900].index)  # no bar after 15:00 -> early close/halt
  out[f]={k:x.pivot_table(index='d',columns='m',values=k) for k in ['Open','High','Low','Close']}
  # previous NYSE regular close: last bar <=15:59, or <=12:59 on early-close days (filled later)
  out[f]['_last']=x.groupby('d').Close.last();out[f]['_e']=x[x.m<=779].groupby('d').Close.last()
  info[f]=(x.d.min(),x.d.max(),x.d.nunique())
print(info)
early=pd.DatetimeIndex(sorted(early))
print('early/half days found',len(early),list(early.strftime('%Y-%m-%d'))[:40])
pd.to_pickle({'P':out,'early':early,'nyse':nyse},'/tmp/ps2/pre_piv.pkl')
