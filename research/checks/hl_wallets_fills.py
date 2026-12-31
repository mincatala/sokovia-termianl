# Hyperliquid wallets study (25 Dec 2026), step 'fills'. Paths point at the scratch download folder /tmp/hlw (see hl_wallets_download.py).
import json,gzip,glob,os,numpy as np,pandas as pd
rows=[]
for f in glob.glob('/tmp/hlw/raw/fills/*.gz'):
    a=os.path.basename(f)[:-8]
    for x in json.load(gzip.open(f)):
        rows.append((a,x['coin'],float(x['px']),float(x['sz']),x['side'],x['time'],float(x['startPosition']),x['dir'],float(x['closedPnl']),bool(x['crossed']),float(x['fee']),x.get('feeToken'),x.get('twapId') is not None,float(x.get('builderFee') or 0),x['oid']))
F=pd.DataFrame(rows,columns=['a','coin','px','sz','side','t','start','dir','cpnl','crossed','fee','feetok','twap','bfee','oid'])
F['ntl']=F.px*F.sz
F['spot']=F.coin.str.startswith('@')|F.coin.str.contains('/')|F.dir.str.startswith('Spot')|F.dir.isin(['Buy','Sell'])
F['hip3']=F.coin.str.contains(':')
F.to_parquet('/tmp/hlw/work/fills.parquet')
print(F.shape,F.a.nunique()); print(F.dir.value_counts().head(12)); print(F.coin.value_counts().head(15))
