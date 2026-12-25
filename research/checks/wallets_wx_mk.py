import pandas as pd, requests, json, re, concurrent.futures as cf
M=pd.read_parquet('/tmp/w/wx/M.parquet')
S=requests.Session()
def get(batch):
    r=S.get('https://gamma-api.polymarket.com/markets',params=[('condition_ids',c) for c in batch]+[('limit',100),('closed','true')],timeout=60)
    return [(m['conditionId'],str(m['id']),m.get('startDate'),m.get('createdAt'),m.get('umaEndDate') or m.get('closedTime')) for m in r.json()]
B=[M.cond.tolist()[i:i+40] for i in range(0,len(M),40)]
rows=[]
with cf.ThreadPoolExecutor(6) as ex:
    for o in ex.map(get,B): rows+=o
I=pd.DataFrame(rows,columns=['cond','id','start','created','closed_t']).drop_duplicates('cond')
M=M.merge(I,on='cond')
x=M.slug.str.extract(r'^(highest|lowest)-temperature-in-(.+?)-on-([a-z]+-\d+-\d{4})-(.+)$')
M['kind'],M['city'],M['day'],M['bucket']=x[0],x[1],x[2],x[3]
M['station']=M.rs.str.extract(r'ids=([A-Z0-9]{4})')[0]
print(len(M), M.kind.value_counts().to_dict(), M.city.nunique(), M.station.nunique())
print(M.groupby('city').station.first().to_dict())
M.to_parquet('/tmp/sokodb/hist/pm_wx_markets.parquet',index=False)
