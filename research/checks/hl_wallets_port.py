# Hyperliquid wallets study (25 Dec 2026), step 'port'. Paths point at the scratch download folder /tmp/hlw (see hl_wallets_download.py).
import json,gzip,glob,os,numpy as np,pandas as pd
rows=[]
for f in glob.glob('/tmp/hlw/raw/portfolio/*.gz'):
    a=os.path.basename(f)[:-8]
    try: d=dict(json.load(gzip.open(f)))
    except Exception: continue
    p=d['perpAllTime']; h=p['pnlHistory']; v=dict((x[0],float(x[1])) for x in p['accountValueHistory'])
    for t,x in h: rows.append((a,t,float(x),v.get(t,np.nan)))
df=pd.DataFrame(rows,columns=['a','t','pnl','av'])
df['ts']=pd.to_datetime(df.t,unit='ms',utc=True)
# weekly grid: Thursdays (snap to week)
df['wk']=df.ts.dt.floor('7D')
w=df.sort_values('t').groupby(['a','wk']).last()[['pnl','av']].reset_index()
w.to_parquet('/tmp/hlw/work/port_weekly.parquet')
print(w.shape, w.a.nunique(), w.wk.min(), w.wk.max())
