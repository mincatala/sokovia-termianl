import pandas as pd, requests, time
M=pd.read_parquet('/tmp/sokodb/hist/pm_wx_markets.parquet')
st=sorted(M.station.dropna().unique()); rows=[]
S=requests.Session()
for s in st:
    for end in ['2026-12-20T12:00:00Z','2026-12-25T12:00:00Z']:
        for k in range(3):
            try:
                d=S.get('https://aviationweather.gov/api/data/metar',params={'ids':s,'format':'json','date':end,'hours':156},timeout=60).json(); break
            except Exception as e: time.sleep(3); d=[]
        rows+=[dict(station=s,obs=x['obsTime'],rcpt=x.get('receiptTime'),rep=x.get('reportTime'),temp=x.get('temp'),typ=x.get('metarType'),raw=x.get('rawOb')) for x in d]
    time.sleep(0.3)
R=pd.DataFrame(rows).drop_duplicates(['station','obs','raw'])
R['obs']=pd.to_datetime(R.obs,unit='s',utc=True); R['rcpt']=pd.to_datetime(R.rcpt,utc=True)
print(len(R), R.station.nunique(), R.obs.min(), R.obs.max()); print(R.groupby('station').size().describe())
print('receipt lag (min):', ((R.rcpt-R.obs).dt.total_seconds()/60).describe().round(1).to_dict())
R.to_parquet('/tmp/sokodb/hist/metar_wx.parquet',index=False)
