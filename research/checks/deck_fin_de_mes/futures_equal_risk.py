import numpy as np,pandas as pd,json
T=pd.read_pickle('/tmp/opt/fut/T.pkl')
fd=pd.read_parquet('/mnt/project-files/research-hist/fred_daily.parquet'); eu=fd[fd.sid=='DEXUSEU'].assign(d=lambda x:pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
out={}
for s,t in T.items():
    k=t[~t.q]; ratio=k.gross.sum()/k.model.sum()
    t['adj']=np.where(t.q,t.model*ratio,t.gross)-t.cost
    t['fx']=eu.reindex(t.index,method='ffill').fillna(1.12).values
    T[s]=t
# A: common period equal risk to 2 ZF
A={}
ref=T['ZF=F'].loc['2011':'2025-12'].adj.std()*2
for s,t in T.items():
    x=t.loc['2011':'2025-12']; n=ref/x.adj.std(); e=(x.adj*n/x.fx)
    eq=e.cumsum(); A[s]=dict(n=round(n,2),eur_yr=round(e.groupby(e.index.year).sum().mean()),sharpe=round(e.mean()/e.std()*np.sqrt(12),2),
      maxdd=round((eq-eq.cummax()).min()),hit=round((e>0).mean()*100),worst=round(e.min()),cost_share=round((x.cost.mean()/x.gross.clip(lower=None).mean())*100) if x.gross.mean()>0 else None,
      months=len(x),margin={'ZT=F':1100,'ZF=F':1700,'ZN=F':2300,'TN=F':3000,'ZB=F':4300,'UB=F':6400}[s])
print(pd.DataFrame(A).T.to_string())
# B: ZF 2 contracts
z=T['ZF=F'].loc[:'2025-12']; e=z.adj*2/z.fx; eq=e.cumsum(); yr=e.groupby(e.index.year).sum()
dd=(eq-eq.cummax())
B=dict(start=str(z.index[0].date()),n=len(e),total=round(e.sum()),eur_yr=round(yr.mean()),sharpe=round(e.mean()/e.std()*np.sqrt(12),2),hit=round((e>0).mean()*100),
       maxdd=round(dd.min()),maxdd_date=str(dd.idxmin().date()),worst=round(e.min()),best=round(e.max()),pos_years=int((yr>0).sum()),years=len(yr),
       cost_per_rt_usd=round(z.cost.iloc[-1]*2,2),cost_total=round((z.cost*2/z.fx).sum()))
print(B); print(yr.round().to_string())
# sub-periods
for a,b in (('2000','2008'),('2009','2017'),('2018','2025')):
    x=e[a:b]; print(a,b,'€/yr',round(x.groupby(x.index.year).sum().mean()),'Sh',round(x.mean()/x.std()*np.sqrt(12),2))
json.dump(dict(A=A,B=B,yr={int(k):round(v) for k,v in yr.items()},eq=[[str(i.date()),round(v)] for i,v in eq.items()]),open('/tmp/opt/fut/res.json','w'))
