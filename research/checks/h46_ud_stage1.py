import pandas as pd, numpy as np
U=pd.read_parquet('/tmp/sokodb/hist/pm_updown5.parquet'); U=U[U.up.notna()].sort_values(['asset','start'])
U['half']=np.where(U.start<'2026-07-01','H1','H2')
print(U.groupby(['asset','half']).agg(n=('up','size'),up=('up','mean'),vol=('volume','median'),fees=('fees','mean')).round(4))
U['prev']=U.groupby('asset').up.shift(1); U['gap']=U.groupby('asset').start.diff().dt.total_seconds()
V=U[U.gap==300]
print('\nP(up | prev) by asset, half')
for (a,h),g in V.groupby(['asset','half']):
    p1=g[g.prev==1].up.mean(); p0=g[g.prev==0].up.mean(); n=len(g)
    print(a,h,'after up %.4f after down %.4f diff %+.4f (se %.4f)'%(p1,p0,p1-p0,np.sqrt(.25/ (n/2))*np.sqrt(2)))
# streaks
V=V.copy(); V['s']=V.groupby('asset').up.transform(lambda x:(x!=x.shift()).cumsum()); V['run']=V.groupby(['asset','s']).cumcount()+1
V['runp']=V.groupby('asset').run.shift(1); V['prevv']=V.prev
print('\nP(same as previous) by previous run length (pooled assets)')
for h in ('H1','H2'):
    g=V[V.half==h]; g=g[g.runp.notna()]
    print(h,{int(k):'%.4f n%d'%((x.up==x.prevv).mean(),len(x)) for k,x in g.groupby(g.runp.clip(upper=6))})
# cross-asset: other assets' previous window
W=U.pivot_table(index='start',columns='asset',values='up')
Wp=W.shift(1); Wp.index=W.index
print('\nhour of day (UTC) up rate, pooled, by half')
U['hr']=U.start.dt.hour
t=U.groupby(['half','hr']).up.mean().unstack(0); print((t-0.5).round(4).T.to_string())
