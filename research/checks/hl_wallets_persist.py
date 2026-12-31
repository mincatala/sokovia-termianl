# Hyperliquid wallets study (25 Dec 2026), step 'persist'. Paths point at the scratch download folder /tmp/hlw (see hl_wallets_download.py).
import numpy as np,pandas as pd,warnings
warnings.filterwarnings('ignore')
from scipy.stats import spearmanr
w=pd.read_parquet('/tmp/hlw/work/port_weekly.parquet')
top=set(open('/tmp/hlw/w_top.txt').read().split())
P=w.pivot(index='wk',columns='a',values='pnl').sort_index()
A=w.pivot(index='wk',columns='a',values='av').sort_index()
P=P.reindex(pd.date_range(P.index.min(),P.index.max(),freq='7D',tz='UTC')).ffill()
A=A.reindex(P.index).ffill()
dP=P.diff(); R=(dP/A.shift(1).where(A.shift(1)>1e3)).clip(-1,3)   # weekly ROI
rnd=[c for c in P.columns if c not in top]
res=[]
for crit in ['roi','usd','sharpe']:
 for L,H in [(4,4),(12,4),(12,12),(26,13)]:
  for grp,cols in [('random',rnd),('top',[c for c in P.columns if c in top])]:
    rs=[];tm=[];bm=[];th=[];allm=[]
    for i in range(L,len(P)-H,4):
        av=A.iloc[i][cols]; fr=R.iloc[i-L+1:i+1][cols]; fw=R.iloc[i+1:i+H+1][cols]
        act=(dP.iloc[i-L+1:i+1][cols].abs()>0).sum()>=L//2
        ok=(av>1e4)&act&fw.notna().all()
        if ok.sum()<40: continue
        if crit=='roi': f=fr[ok.index[ok]].sum()
        elif crit=='usd': f=(P.iloc[i]-P.iloc[i-L])[ok.index[ok]]
        else: x=fr[ok.index[ok]]; f=x.mean()/x.std().replace(0,np.nan)
        g=fw[ok.index[ok]].sum()
        f=f.dropna(); g=g[f.index]
        rs.append(spearmanr(f,g)[0]); q=f.rank(pct=True)
        tm.append(g[q>=0.9].clip(-1,1).mean()); bm.append(g[q<=0.1].clip(-1,1).mean()); th.append((g[q>=0.9]>0).mean()); allm.append(g.clip(-1,1).mean())
    rs=np.array(rs)
    res.append(dict(crit=crit,L=L,H=H,grp=grp,n=len(rs),spearman=rs.mean(),t=rs.mean()/rs.std()*np.sqrt(len(rs)/ (H/4 if H>4 else 1)),top10_fwd=np.nanmean(tm),all_fwd=np.nanmean(allm),bot10_fwd=np.nanmean(bm),top10_hit=np.nanmean(th)))
print(pd.DataFrame(res).round(3).to_string())
