import pandas as pd, numpy as np, re
F=pd.read_parquet('/tmp/w/F.parquet'); T=pd.read_parquet('/tmp/sokodb/hist/pm_wallet_trades7d.parquet')
T['weather']=T.slug.fillna('').str.contains('temperature|highest-temp|lowest-temp|weather|rain|snow')
wt=T[T.weather]
print('weather fills in 7d:',len(wt),'wallets',wt.wallet.nunique())
top=wt.groupby('wallet').size().sort_values(ascending=False).head(12)
print(F.loc[top.index,['arch','main_cat','roi','pnl','fills_day','maker','hours']].assign(weather_fills=top.values).round(3).to_string(index=False))
wt=wt.assign(dt=pd.to_datetime(wt.t,unit='s'))
wt['min']=wt.dt.dt.minute; wt['hr']=wt.dt.dt.hour
k=wt.wallet.isin(top.index[:8])
print('\nUTC hour distribution of weather fills (top weather wallets) %:'); print((100*wt[k].hr.value_counts(normalize=True).sort_index()).round(1).to_dict())
print('minute-of-hour distribution, 5-min buckets %:'); print((100*(wt[k]['min']//5*5).value_counts(normalize=True).sort_index()).round(1).to_dict())
print('\ncities:', wt.slug.str.extract(r'temperature-in-([a-z-]+?)-on')[0].value_counts().head(12).to_dict())
print('price bands of their buys %:', (100*pd.cut(wt[k&(wt.side=="BUY")].price,[0,.05,.2,.5,.8,.95,1]).value_counts(normalize=True).sort_index()).round(1).to_dict())
