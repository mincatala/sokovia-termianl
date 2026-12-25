import pandas as pd, numpy as np
U=pd.read_parquet('/tmp/sokodb/hist/pm_wx_universe.parquet')
x=U.event.str.extract(r'^(highest|lowest)-temperature-in-(.+?)-on-([a-z]+)-(\d+)(?:-(\d{4}))?$')
U['kind'],U['city'],U['mon'],U['dd'],U['yy']=x[0],x[1],x[2],x[3],x[4]
U['yy']=U.yy.fillna(pd.to_datetime(U.created,utc=True,format='mixed').dt.year.astype(str))
U['day']=pd.to_datetime(U.mon+'-'+U.dd+'-'+U.yy,format='%B-%d-%Y',errors='coerce')
print('unparsed events:',U[U.day.isna()].event.nunique(), U[U.day.isna()].event.head(3).tolist())
U=U.dropna(subset=['day'])
seen=(U.day>='2026-12-16')&(U.day<='2026-12-25'); U=U[~seen]
ev=U.event.drop_duplicates().sample(2000,random_state=47)
S=U[U.event.isin(ev)].copy(); print(len(S),'markets', S.event.nunique(),'events', S.city.nunique(),'cities'); print(S.groupby(S.day.dt.to_period('M')).event.nunique().to_dict())
S.to_parquet('/tmp/sokodb/hist/pm_wx_test_markets.parquet',index=False)
