import json,numpy as np,pandas as pd
def load(s):
    d=json.load(open(f'/tmp/opt/fut/{s}.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
    f=pd.DataFrame({'o':q['open'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
    f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; return f[~f.index.duplicated(keep='last')].c
fr=pd.read_parquet('/mnt/project-files/research-hist/fred_cmt_yields.parquet'); fr['d']=pd.to_datetime(fr.ts).dt.tz_localize(None).dt.normalize()
Y=fr.pivot_table(index='d',columns='sid',values='v').sort_index()
SPEC={'ZT=F':(2000,7.8125/2,0.80,'DGS2',1.9),'ZF=F':(1000,7.8125/2,0.80,'DGS5',4.2),'ZN=F':(1000,15.625/2,0.80,'DGS7',6.0),
      'TN=F':(1000,15.625/2,0.80,'DGS10',8.0),'ZB=F':(1000,31.25/2,0.87,'DGS20',12.),'UB=F':(1000,31.25/2,0.95,'DGS30',17.)}
COMM=0.85+0.02
cal=load('ZF=F').index
cal=cal.append(pd.DatetimeIndex(['2026-12-28','2026-12-29','2026-12-30','2026-12-31'])).unique().sort_values()
T={}
for s,(mult,half,fee,tn,dur) in SPEC.items():
    p=load(s); rows=[]
    for m,g in pd.Series(cal,index=cal).groupby(cal.to_period('M')):
        if len(g)<8: continue
        e,x=g.iloc[-4],g.iloc[-1]
        if e not in p.index or x not in p.index: continue
        gross=(p[x]-p[e])*mult; cost=2*(half+fee+COMM)
        mod=-(Y[tn].asof(x)-Y[tn].asof(e))/100*dur*p[e]*mult if tn in Y else np.nan
        rows.append(dict(d=x,gross=gross,cost=cost,net=gross-cost,notional=p[e]*mult,model=mod,q=x.month in (3,6,9,12)))
    T[s]=pd.DataFrame(rows).set_index('d')
    t=T[s]; diff=(t.gross-t.model)
    print(s,t.index[0].date(),t.index[-1].date(),len(t),f"net/mo ${t.net.mean():.0f} sd {t.net.std():.0f}; yahoo-model diff: quarter-months {diff[t.q].mean():+.0f}$ others {diff[~t.q].mean():+.0f}$")
pd.to_pickle(T,'/tmp/opt/fut/T.pkl')
