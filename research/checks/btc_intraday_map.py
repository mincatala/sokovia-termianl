import numpy as np,pandas as pd,warnings; warnings.filterwarnings('ignore')
d=pd.read_parquet('/mnt/project-files/research-hist/binance_btc_1h.parquet').set_index('ts').sort_index()
d=d[~d.index.duplicated()]
r=np.log(d.o.shift(-1)/d.o)*1e4   # bar return open->next open, bp
P=np.where(d.index<'2023-01-01','A 20-22',np.where(d.index<'2025-01-01','B 23-24','C 25-26'))
X=pd.DataFrame({'r':r,'h':d.index.hour,'wd':d.index.dayofweek,'P':P,'imb':d.tbqv/d.qv-0.5,'qv':d.qv}).dropna()
print('== hour of day UTC: mean bp | t-stat, by period'); 
g=X.groupby(['h','P']).r; T=(g.mean()/(g.std()/np.sqrt(g.count()))).unstack(); M=g.mean().unstack()
print(pd.concat([M.round(1),T.round(1)],axis=1,keys=['mean','t']).to_string())
print('== hourly vol bp by hour (all)'); print(X.groupby('h').r.std().round(0).to_string().replace('\n',' | '))
X['wkend']=X.wd>=5
print('== weekend vs weekday mean bp/h, vol'); print(X.groupby(['P','wkend']).r.agg(['mean','std','count']).round(2).to_string())
# conditional reversal by size of last 4h move (in sigma)
lr=np.log(d.c).diff(); sig=lr.rolling(168,min_periods=100).std()
z4=(np.log(d.c/d.c.shift(4))/(sig*2)).reindex(X.index)
f4=(np.log(d.o.shift(-5)/d.o.shift(-1))*1e4).reindex(X.index)   # next 4h from next open
X['z4']=z4; X['f4']=f4
X['zb']=pd.cut(X.z4,[-99,-2,-1,-0.5,0.5,1,2,99])
print('== next 4h return (bp) after last-4h move bucket (sigma)'); print(X.groupby(['zb','P']).f4.mean().unstack().round(1).to_string()); print(X.groupby('zb').f4.count().to_string())
# funding settlement hours 0,8,16: return in the hour before and after
