# Hyperliquid wallets study: diagnostic run of the HLW1 grid on the biased universe (current leaders).
import sys, os, glob, gzip, json, numpy as np, pandas as pd
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import hlcopy as H
univ=sys.argv[1]; raw={'top':'/tmp/hlw/raw','rnd':'/tmp/hlw/raw_rnd'}[univ]
C=H.load_candles('/tmp/hlw/raw/candles_1h')
paths={};t0s={}
for f in glob.glob(raw+'/fills/*.gz'):
    a=os.path.basename(f)[:-8]; p,t0=H.positions(H._load(f)); paths[a]=p; t0s[a]=t0
P,A=H.load_portfolio('/tmp/hlw/raw/portfolio',set(paths))
fd=pd.read_parquet('/mnt/project-files/research-hist/hl_funding_all.parquet')
fd=fd[fd.ts>='2026-04-01']; fd['h']=(fd.ts.astype('int64')//10**6//H.HOUR)*H.HOUR
FUND={c:g.groupby('h').funding.last() for c,g in fd.groupby('coin')}
print(len(paths), sum(t is not None for t in t0s.values()))
rows=[]; series={}
for how in ['roi','usd','sharpe']:
  for lb in [4,12]:
    for n in [5,10,20]:
      for side in ['top','bottom']:
        for k in [1,6,24]:
          E=H.copy_exposure(paths,t0s,P,A,C,how=how,lookback=lb,n=n,k=k,side=side)
          r=H.exposure_returns(E,C,FUND)
          if r.empty: continue
          d=H.daily(r); key=f'{how}_{lb}_{n}_{side}_k{k}'; series[key]=d
          rows.append(dict(cfg=key,days=len(d),ret=d.sum(),sh=d.mean()/d.std()*np.sqrt(365) if d.std()>0 else 0,gross=E.abs().sum(axis=1).mean()))
R=pd.DataFrame(rows); print(R.sort_values('sh').round(3).to_string(index=False))
pd.DataFrame(series).to_parquet(f'/tmp/hlw/work/copy_daily_{univ}.parquet')
