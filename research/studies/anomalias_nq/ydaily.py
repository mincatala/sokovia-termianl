import json,glob,os,pandas as pd,numpy as np
Z={}
for f in glob.glob('/tmp/yd/*.json'):
  t=os.path.basename(f)[:-5]
  try:
    r=json.load(open(f))['chart']['result'][0];q=r['indicators']['quote'][0]
    d=pd.DataFrame({'o':q['open'],'c':q['close']},index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna()
  except Exception as e:print('fallo',t,e);continue
  d=d[(d.o>0)&(d.c>0)];d=d[~d.index.duplicated()]
  on=np.log(d.o/d.c.shift());dr=np.log(d.c/d.c.shift());sd=dr.rolling(20).std().shift()
  Z[t]=pd.DataFrame({'z':on/on.abs().rolling(60).mean().shift(),'r':d.c/d.o-1,'vr':sd/sd.expanding(250).median()})
pd.to_pickle(Z,'ydZ.pkl')
CB=1.8e-4;sh=lambda r:round(float(np.sqrt(252)*r.mean()/r.std()),2)
DISC={'AMZN','NVDA','AAPL'};IN7={'GOOGL','META','MSFT','TSLA'};ETF={'SPY','QQQ'}
rows=[]
for t,s in Z.items():
  if t in ETF:continue
  hv=s.r[(s.z<=-3)&(s.vr>1)]-CB;lv=s.r[(s.z<=-3)&(s.vr<=1)]-CB
  rows.append(dict(t=t,n=len(hv),hv=hv.mean()*1e4,lv=lv.mean()*1e4,hit=(hv>0).mean()*100,a=hv[:'2009'].mean()*1e4,b=hv['2010':'2018'].mean()*1e4,c=hv['2019':].mean()*1e4))
D=pd.DataFrame(rows).set_index('t').round(0)
new=D[~D.index.isin(DISC|IN7)]
print('acciones nuevas',len(new),'con media>0:',int((new.hv>0).sum()),'| alta>baja:',int((new.hv>new.lv).sum()))
print('media de medias alta',round(new.hv.mean()),'baja',round(new.lv.mean()))
def port(ts,cond):
  P=pd.concat([(Z[t].r-CB).where(cond(Z[t])).rename(t) for t in ts],axis=1).loc['2001':];n=P.notna().sum(axis=1);p=(P.sum(axis=1)/n.clip(lower=1)).fillna(0);e=(1+p).cumprod();ev=P.stack()
  return dict(ops=len(ev),bp=round(ev.mean()*1e4),hit=round((ev>0).mean()*100),SR=sh(p),SR01_09=sh(p[:'2009']),SR10_18=sh(p['2010':'2018']),SR19_26=sh(p['2019':]),final=round(1000*e.iloc[-1]),DD=round((e/e.cummax()-1).min()*100,1),anual=round(100*(e.iloc[-1]**(252/len(p))-1),1)),p
res={}
for nm,ts in {'nuevas (93)':list(new.index),'originales 3':list(DISC),'las 7 intradía':list(DISC|IN7)}.items():
  for cn,c in {'alta':lambda s:(s.z<=-3)&(s.vr>1),'baja':lambda s:(s.z<=-3)&(s.vr<=1),'todas':lambda s:s.z<=-3}.items():
    st,p=port(ts,c);res[(nm,cn)]=p;print(nm,cn,st)
pd.to_pickle(res,'ydres.pkl');D.to_csv('yd_by_stock.csv')
print(new.sort_values('hv').iloc[[0,1,2,3,4,-5,-4,-3,-2,-1]].to_string())
s=Z['SPY'];spy=s.r.loc['2001':];print('SPY open-close SR',sh(spy))
