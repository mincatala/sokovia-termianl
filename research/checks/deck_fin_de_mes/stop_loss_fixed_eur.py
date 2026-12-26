import json,numpy as np,pandas as pd
d=json.load(open('/tmp/opt/fut/ZF=F.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
f=pd.DataFrame({'o':q['open'],'h':q['high'],'l':q['low'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; f=f[~f.index.duplicated(keep='last')][:'2026-11-30']
idx=f.index; ym=idx.to_period('M'); k=pd.Series(np.arange(len(idx)),index=idx)
fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
ents=[i for i in np.where(fe==4)[0] if i+3<len(f) and fe[i+3]==1 and not f.index[i+3].month in (3,6,9,12)]
COST=22.3;M=2000;SLIP=15.6
fd=pd.read_parquet('/mnt/project-files/research-hist/fred_daily.parquet'); eu=fd[fd.sid=='DEXUSEU'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
rows=[]
for L in [None,500,750,1000,1250,1500,1750,2000,2500,3000]:
    pnl=[];st=0
    for i in ents:
        e=f.c.iloc[i]; fx=float(eu[:f.index[i]].iloc[-1]) if len(eu[:f.index[i]]) else 1.1
        out=f.c.iloc[i+3]; hit=False
        if L:
            lvl=e-(L-COST/fx)*fx/M
            for j in (1,2,3):
                o,l=f.o.iloc[i+j],f.l.iloc[i+j]
                if l<=lvl: out=min(lvl,o); hit=True; break
        st+=hit
        pnl.append(((out-e)*M-COST-(SLIP if hit else 0))/fx)
    p=pd.Series(pnl,index=f.index[[i+3 for i in ents]]); y=p.groupby(p.index.year).sum()
    rows.append(dict(stop=L or 'sin stop',salidas=st,eur_yr=round(y.mean()),sharpe=round(p.mean()/p.std()*np.sqrt(12),2),peor=round(p.min()),maxdd=round((p.cumsum()-p.cumsum().cummax()).min()),
        anos_neg=int((y<0).sum()),y2026=round(p['2026'].sum()),
        pre=round(y[y.index<=2012].mean()),post=round(y[y.index>=2013].mean())))
print(pd.DataFrame(rows).to_string(index=False))
