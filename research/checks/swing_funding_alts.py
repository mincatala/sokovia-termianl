import numpy as np,pandas as pd
k=pd.read_parquet('/mnt/project-files/research-hist/binance_alt_1h.parquet'); f=pd.read_parquet('/mnt/project-files/research-hist/binance_alt_funding.parquet')
for s in k.sym.unique():
    c=k[k.sym==s].set_index('ts').c.sort_index(); c=c[~c.index.duplicated()]; c=c.groupby(c.index.floor('D')).last()
    fr=f[f.sym==s].groupby(f[f.sym==s].ts.dt.floor('D')).f.sum().reindex(c.index).fillna(0)
    x=fr.rolling(7).sum().shift(1); m=np.log(c/c.shift(30)).shift(1)
    out=[]
    for H in (5,20):
        y=np.log(c.shift(-H)/c); z=pd.concat([x,y,m],axis=1).dropna(); z.columns=['x','y','m']
        r=[]
        for a,b in (('2020','2022-12-31'),('2023','2024-12-31'),('2025','2026-12-31')):
            q=z[a:b]; xr,yr,mr=q.x.rank(),q.y.rank(),q.m.rank()
            r.append(round(np.corrcoef(xr-np.polyval(np.polyfit(mr,xr,1),mr), yr-np.polyval(np.polyfit(mr,yr,1),mr))[0,1],3))
        out.append((H,r))
    print(s,out)
