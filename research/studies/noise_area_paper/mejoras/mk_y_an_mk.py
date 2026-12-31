import pandas as pd,numpy as np,os,sys,glob
tk=sys.argv[1];f=sorted(glob.glob(os.path.expanduser('~/mnt/data 67/%s_ohlcv_1min_*.csv'%tk)))[0]
x=pd.read_csv(f,parse_dates=['timestamp'],usecols=['timestamp','open','high','low','close','volume'])
ts=x.timestamp.dt.tz_localize('UTC').dt.tz_convert('America/New_York')
x['m']=(ts.dt.hour*60+ts.dt.minute-570).values;x['d']=ts.dt.tz_localize(None).dt.normalize().values
x=x[(x.m>=0)&(x.m<390)]
cnt=x.groupby('d').m.agg(['size','max']);full=cnt[(cnt['max']>=389)&(cnt['size']>=370)].index
x=x[x.d.isin(full)]
P=x.pivot(index='d',columns='m',values='close').ffill(axis=1);O=x.pivot(index='d',columns='m',values='open')[0]
x['tpv']=(x.high+x.low+x.close)/3*x.volume
W=x.pivot(index='d',columns='m',values='tpv').fillna(0).cumsum(axis=1)/x.pivot(index='d',columns='m',values='volume').fillna(0).cumsum(axis=1)
ix=P.index;X=P[389];ant=X.shift();E=P[388]
peso=(.01/X.pct_change().rolling(20).std().shift()).clip(upper=1).fillna(0)
out={}
for side in (1,-1):
  g=pd.Series(0.0,index=ix);n=g.copy();inside=pd.Series(False,index=ix);entry=pd.Series(1.0,index=ix)
  for m in range(30,390,30):
    c=P[m-1];w=W[m-1];b=(c/O-1).abs().rolling(14).mean().shift()
    up=np.maximum(O,ant)*(1+b);lo=np.minimum(O,ant)*(1-b);ok=c.notna()&O.notna()&b.notna()
    sig=((c>up)&(c>w)) if side==1 else ((c<lo)&(c<w))
    ex=(c<=w) if side==1 else (c>=w)
    sell=inside&ok&ex;buy=(~inside)&ok&sig&~sell
    g[sell]+=side*(P[m][sell]/entry[sell]-1)*1e4;n[sell]+=1
    entry[buy]=P[m][buy];inside=(inside&~sell)|buy
  g[inside]+=side*(E[inside]/entry[inside]-1)*1e4;n[inside]+=1
  out['g%+d'%side]=g*peso;out['n%+d'%side]=n*peso
pd.DataFrame(out).to_csv('mk_%s.csv.gz'%tk)
print(tk,len(ix),ix.min().date())
import pandas as pd,numpy as np
C={'SPY':1,'QQQ':1,'DIA':1,'IWM':3,'GLD':2,'TLT':2,'USO':3,'XLE':3}
def sh(y):return round(np.sqrt(252)*y.mean()/y.std(),2)
R={}
for t,c in C.items():
  d=pd.read_csv('mk_%s.csv.gz'%t,index_col=0,parse_dates=True)
  for s in ('+1','-1'):
    y=(d['g'+s]-c*d['n'+s])/1e4;R[t+s]=y
    print(t,s,'2010-23',sh(y[:'2023']),'2024-26',sh(y['2024':]),'bruto10-23',sh(d['g'+s][:'2023']),'ops/año',round((d['n'+s]>0).groupby(d.index.year).sum().mean()))
R=pd.DataFrame(R).fillna(0);R.to_pickle('R_mk.pkl')
L=[t+'+1' for t in C];print('corr longs\n',R[L][:'2023'].corr().round(2))
