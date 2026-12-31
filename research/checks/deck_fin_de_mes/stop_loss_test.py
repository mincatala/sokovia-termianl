import json,numpy as np,pandas as pd
d=json.load(open('/tmp/opt/fut/ZF=F.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
f=pd.DataFrame({'o':q['open'],'h':q['high'],'l':q['low'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; f=f[~f.index.duplicated(keep='last')]
f=f[:'2026-11-30']
idx=f.index; ym=idx.to_period('M'); k=pd.Series(np.arange(len(idx)),index=idx)
fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
sd=f.c.diff().rolling(20).std()   # daily price sd (points), known at entry
COST=22.3; M=2000; FX=1.12
res={}
ents=[i for i in np.where(fe==4)[0] if i+3<len(f) and fe[i+3]==1 and not f.index[i+3].month in (3,6,9,12)]
for K in [None,0.75,1.0,1.5,2.0,2.5]:
  for mode in (['close'] if K is None else ['close','intraday']):
    pnl=[];stopped=0
    for i in ents:
        e=f.c.iloc[i]; s=sd.iloc[i]; out=None
        for j in (1,2,3):
            if K is not None and j<3:
                lvl=e-K*s*np.sqrt(j) if mode=='close' else e-K*s*np.sqrt(3)
                px=f.c.iloc[i+j] if mode=='close' else f.l.iloc[i+j]
                if px<=lvl:
                    out=(f.c.iloc[i+j] if mode=='close' else min(lvl,f.o.iloc[i+j]))-1/128; stopped+=1; break
        if out is None: out=f.c.iloc[i+3]
        pnl.append(((out-e)*M-COST-(15.6 if out!=f.c.iloc[i+3] else 0))/FX)
    p=pd.Series(pnl,index=f.index[[i+3 for i in ents]])
    y=p.groupby(p.index.year).sum()
    res[(K,mode)]=dict(stops=stopped,eur_yr=round(y.mean()),sharpe=round(p.mean()/p.std()*np.sqrt(12),2),worst=round(p.min()),maxdd=round((p.cumsum()-p.cumsum().cummax()).min()),
        p2026=round(p['2026'].sum()),worst5=round(p.nsmallest(5).mean()))
print(pd.DataFrame(res).T.to_string())
print('months',len(ents))
