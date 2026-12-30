import json,subprocess,pandas as pd
M="FlowInExNtv,FlowOutExNtv,SplyExNtv,AdrActCnt,TxCnt,TxTfrCnt,FeeTotNtv,HashRate,IssTotNtv,CapMVRVCur,PriceUSD,SplyCur,AdrBalCnt"
rows=[];url=f"https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc,eth&metrics={M}&frequency=1d&start_time=2014-01-01&page_size=10000&pretty=false"
while url:
    d=json.loads(subprocess.run(['curl','-s','-m','120',url],capture_output=True,text=True).stdout)
    rows+=d['data']; url=d.get('next_page_url')
df=pd.DataFrame(rows); df['ts']=pd.to_datetime(df.time,utc=True)
for c in M.split(','): df[c]=pd.to_numeric(df.get(c),errors='coerce')
df.drop(columns='time').to_parquet('/tmp/oc/cm_onchain.parquet'); print(df.groupby('asset').ts.agg(['min','max','count'])); print(df.tail(2).T)
