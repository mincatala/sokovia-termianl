import pandas as pd, requests, json, concurrent.futures as cf
T=pd.read_parquet('/tmp/sokodb/hist/pm_wallet_trades7d.parquet')
w=T[T.slug.fillna('').str.contains('temperature')]
conds=w.cond.unique().tolist(); print(len(conds))
S=requests.Session()
def get(batch):
    r=S.get('https://gamma-api.polymarket.com/markets',params=[('condition_ids',c) for c in batch]+[('limit',100),('closed','true')],timeout=60)
    out=[]
    for m in r.json():
        try: pr=json.loads(m.get('outcomePrices') or '[]')
        except: pr=[]
        out.append(dict(cond=m['conditionId'],slug=m['slug'],closed=m.get('closed'),p0=float(pr[0]) if pr else None,end=m.get('endDate'),
                        rs=m.get('resolutionSource'),desc=(m.get('description') or '')[:600],fee=json.dumps(m.get('feeSchedule'))))
    return out
B=[conds[i:i+40] for i in range(0,len(conds),40)]
rows=[]
with cf.ThreadPoolExecutor(6) as ex:
    for o in ex.map(get,B): rows+=o
M=pd.DataFrame(rows).drop_duplicates('cond'); print(len(M), M.closed.mean(), M.p0.value_counts().head())
M.to_parquet('/tmp/w/wx/M.parquet')
print(M.rs.value_counts().head(10)); print(M.desc.iloc[0]); print(M.fee.value_counts().head(3))
