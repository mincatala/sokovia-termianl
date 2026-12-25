import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
exec(open('/tmp/opt/long.py').read().split("rows=[]")[0])   # builds Y,R,fe,win
idx=R.index; k=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
fs=pd.Series(k.groupby(ym).cumcount().values+1,index=idx)
r5=R['DGS5']; r2=R['DGS2']; r10=R['DGS10']
def tt(x,m):
    i,o=x[m],x[~m]; return (i.mean()-o.mean())*1e4,(i.mean()-o.mean())/np.sqrt(i.var()/len(i)+o.var()/len(o))
P={'disc':('1990','2007'),'conf':('2008','2025-12-23')}
print('Day profile 5y excess bp/day (disc | conf)')
for lab,m in [*[(f'fe-{j}',fe==j) for j in range(10,0,-1)],*[(f'fs+{j}',fs==j) for j in range(1,11)]]:
    print(lab, ' | '.join(f"{tt(r5[a:b].dropna(),m.reindex(r5[a:b].dropna().index))[0]:+5.1f} (t{tt(r5[a:b].dropna(),m.reindex(r5[a:b].dropna().index))[1]:+.1f})" for a,b in P.values()))
# calendar day of month around 15th
dom=pd.Series(idx.day,index=idx)
print('\ncalendar-day buckets 5y')
for lab,m in [('d13-15',(dom>=13)&(dom<=15)),('d16-18',(dom>=16)&(dom<=18)),('d14-16',(dom>=14)&(dom<=16))]:
    print(lab,' | '.join(f"{tt(r5[a:b].dropna(),m.reindex(r5[a:b].dropna().index))[0]:+5.1f} (t{tt(r5[a:b].dropna(),m.reindex(r5[a:b].dropna().index))[1]:+.1f})" for a,b in P.values()))
# weekday
for d,n in enumerate(['Mon','Tue','Wed','Thu','Fri']):
    m=pd.Series(idx.dayofweek==d,index=idx)
    print(n,' | '.join(f"{tt(r5[a:b].dropna(),m.reindex(r5[a:b].dropna().index))[0]:+5.1f} (t{tt(r5[a:b].dropna(),m.reindex(r5[a:b].dropna().index))[1]:+.1f})" for a,b in P.values()))
# month-end window by month type
w=R[win]; tr=w.groupby(w.index.to_period('M')).sum()
mon=tr.index.month
for lab,m in [('refunding Feb/May/Aug/Nov',np.isin(mon,[2,5,8,11])),('quarter-end Mar/Jun/Sep/Dec',np.isin(mon,[3,6,9,12])),('other',np.isin(mon,[1,4,7,10])),('December',mon==12)]:
    for a,b in P.values():
        x=tr['DGS5'][a:b]; mm=pd.Series(m,index=tr.index)[a:b]
        print(lab,a,f"{x[mm].mean()*1e4:+.1f}bp n{mm.sum()}",end=' || ')
    print()
# conditional on equity MTD (S&P) up to window start: pension rebalancing
y=pd.read_parquet('/mnt/project-files/research-hist/yahoo_daily.parquet'); sp=y[y.sym=='^GSPC'].assign(d=lambda x:pd.to_datetime(x.ts,utc=True).dt.tz_localize(None).dt.normalize()).set_index('d').ac.sort_index()
sp=sp.reindex(idx).ffill()
starts=idx[(fe==4).values]; rows=[]
for d0 in starts:
    m0=d0.to_period('M'); first=idx[(ym==m0)][0]; prevend=idx[idx<first][-1] if (idx<first).any() else None
    if prevend is None: continue
    eq_mtd=sp[d0]/sp[prevend]-1
    # bond MTD (5y excess) up to d0
    b_mtd=R['DGS5'][first:d0].sum()
    rows.append(dict(m=m0,eq=eq_mtd,bmtd=b_mtd,diff=eq_mtd-b_mtd*1))
C=pd.DataFrame(rows).set_index('m').join(tr)
for a,b in P.values():
    c=C[a[:4]:b[:4]]
    for v in ('eq','diff','bmtd'):
        q=c[v].rank(pct=True); hi=c.DGS5[q>0.67].mean()*1e4; lo=c.DGS5[q<0.33].mean()*1e4
        print(f"{a}: window 5y return when {v} high {hi:+.1f} vs low {lo:+.1f} (corr {c[v].corr(c.DGS5):+.2f})")
# following month start: fs+1..+3 after strong window?
