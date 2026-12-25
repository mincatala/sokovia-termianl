import pandas as pd, numpy as np
from zoneinfo import ZoneInfo
TZ={'amsterdam':'Europe/Amsterdam','ankara':'Europe/Istanbul','atlanta':'America/New_York','austin':'America/Chicago','beijing':'Asia/Shanghai','buenos-aires':'America/Argentina/Buenos_Aires','busan':'Asia/Seoul','cape-town':'Africa/Johannesburg','chengdu':'Asia/Shanghai','chicago':'America/Chicago','chongqing':'Asia/Shanghai','dallas':'America/Chicago','denver':'America/Denver','guangzhou':'Asia/Shanghai','helsinki':'Europe/Helsinki','hong-kong':'Asia/Hong_Kong','houston':'America/Chicago','istanbul':'Europe/Istanbul','jeddah':'Asia/Riyadh','karachi':'Asia/Karachi','kuala-lumpur':'Asia/Kuala_Lumpur','london':'Europe/London','los-angeles':'America/Los_Angeles','lucknow':'Asia/Kolkata','madrid':'Europe/Madrid','manila':'Asia/Manila','mexico-city':'America/Mexico_City','miami':'America/New_York','milan':'Europe/Rome','moscow':'Europe/Moscow','munich':'Europe/Berlin','nyc':'America/New_York','panama-city':'America/Panama','paris':'Europe/Paris','qingdao':'Asia/Shanghai','san-francisco':'America/Los_Angeles','sao-paulo':'America/Sao_Paulo','seattle':'America/Los_Angeles','seoul':'Asia/Seoul','shanghai':'Asia/Shanghai','shenzhen':'Asia/Shanghai','singapore':'Asia/Singapore','taipei':'Asia/Taipei','tel-aviv':'Asia/Jerusalem','tokyo':'Asia/Tokyo','toronto':'America/Toronto','warsaw':'Europe/Warsaw','wellington':'Pacific/Auckland','wuhan':'Asia/Shanghai'}
M=pd.read_parquet('/tmp/sokodb/hist/pm_wx_markets.parquet'); X=pd.read_parquet('/tmp/sokodb/hist/pm_wx_trades.parquet')
X=X.merge(M[['id','p0','city','kind','day','station']],on='id')
X['dt']=X.ts; X['t']=(X.ts-pd.Timestamp('1970-01-01',tz='UTC'))//pd.Timedelta('1s')
# local hour of trade on the market's day: hours since local midnight of market day
X['dayd']=pd.to_datetime(X.day,format='%B-%d-%Y')
def lh(g):
    tz=ZoneInfo(TZ[g.name]); mid=g.dayd.dt.tz_localize(tz)
    return (g.dt-mid).dt.total_seconds()/3600
X['lh']=X.groupby('city',group_keys=False).apply(lh)
# outcome of the traded token: first=True -> token0 (Yes); p0 = final price of Yes
X['win']=np.where(X['first'],X.p0,1-X.p0)
X['pnl']=np.where(X.buy,X.win-X.price,X.price-X.win)   # taker P&L per share before fee
X['fee']=0.01*X.price*(1-X.price)
X['usd']=X.price*X['size']; X['pnl_usd']=X.pnl*X['size']
X['minute']=X.dt.dt.minute
X.to_parquet('/tmp/w/wx/X.parquet')
def s(g): return pd.Series({'trades':len(g),'vol $k':g.usd.sum()/1e3,'taker c/sh (vw)':100*(g.pnl_usd.sum()/g['size'].sum()),'taker ROI %':100*g.pnl_usd.sum()/g.usd.sum(),'minus fee ROI %':100*(g.pnl_usd.sum()-(g.fee*g['size']).sum())/g.usd.sum()})
pd.set_option('display.width',200)
print('all taker trades'); print(s(X).round(3).to_string())
print('\nby local hour of the market day (taker P&L to resolution)'); print(X.groupby(pd.cut(X.lh,[-200,-24,-12,0,6,9,12,15,18,21,24,48])).apply(s).round(2).to_string())
print('\nby minute of the hour'); print(X.groupby(X.minute//5*5).apply(s).round(2).to_string())
print('\nby price band'); print(X.groupby(pd.cut(X.price,[0,.02,.05,.1,.2,.5,.8,.9,.95,.98,1])).apply(s).round(2).to_string())
