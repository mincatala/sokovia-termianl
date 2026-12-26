import json,numpy as np,pandas as pd
d=json.load(open('/tmp/opt/fut/ZF=F.json'))['chart']['result'][0]; q=d['indicators']['quote'][0]
f=pd.DataFrame({'o':q['open'],'h':q['high'],'l':q['low'],'c':q['close'],'v':q['volume']},index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna()
f=f[(f.index.dayofweek<5)&((f.v>0)|(f.o!=f.c))]; f=f[~f.index.duplicated(keep='last')][:'2026-11-30']
idx=f.index; ym=idx.to_period('M'); k=pd.Series(np.arange(len(idx)),index=idx)
fe=k.groupby(ym).transform('count').values-k.groupby(ym).cumcount().values
ents=[i for i in np.where(fe==4)[0] if i+3<len(f) and fe[i+3]==1 and not f.index[i+3].month in (3,6,9,12)]
# path of each trade: cumulative move in points after day 1,2 (close) and intraday low day1,2
P=pd.DataFrame([dict(d=f.index[i+3],c1=f.c.iloc[i+1]-f.c.iloc[i],c2=f.c.iloc[i+2]-f.c.iloc[i],c3=f.c.iloc[i+3]-f.c.iloc[i],
    l1=f.l.iloc[i+1]-f.c.iloc[i],l2=f.l.iloc[i+2]-f.c.iloc[i],o2=f.o.iloc[i+2]-f.c.iloc[i]) for i in ents]).set_index('d')
COST=22.3;M=2000;FX=1.12;SLIP=15.6
def run(K,mode,pit=True):
    pnl=[];st=0
    for t in range(len(P)):
        r=P.iloc[t]
        H=P.iloc[:t] if pit else P
        if K is None or (pit and len(H)<24): out=r.c3
        else:
            out=None
            for j in (1,2):
                mu,s=H[f'c{j}'].mean(),H[f'c{j}'].std(); lvl=mu-K*s
                if mode=='close':
                    if r[f'c{j}']<=lvl: out=r[f'c{j}']; break
                else:
                    if r[f'l{j}']<=lvl: out=min(lvl, r['o2'] if j==2 else lvl); break
            if out is None: out=r.c3
            else: st+=1
        pnl.append((out*M-COST-(SLIP if out!=r.c3 else 0))/FX)
    p=pd.Series(pnl,index=P.index); y=p.groupby(p.index.year).sum()
    return dict(salidas=st,eur_yr=round(y.mean()),sharpe=round(p.mean()/p.std()*np.sqrt(12),2),peor=round(p.min()),maxdd=round((p.cumsum()-p.cumsum().cummax()).min()),y2026=round(p['2026'].sum()))
res={}
for K in [None,0.5,1.0,1.5,2.0]:
    for mode in (['close'] if K is None else ['close','intraday']):
        res[(K,mode,'pit')]=run(K,mode,True)
        if K is not None: res[(K,mode,'full')]=run(K,mode,False)
print(pd.DataFrame(res).T.to_string())
print('mean/sd path pts', P[['c1','c2','c3']].agg(['mean','std']).round(3).to_string())
