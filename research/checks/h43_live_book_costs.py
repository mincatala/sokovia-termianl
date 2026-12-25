import json,subprocess,numpy as np,pandas as pd,sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch.polycrypto import strikes
def get(u):
    try: return json.loads(subprocess.run(['curl','-s','--compressed','-m','30',u],capture_output=True,text=True).stdout)
    except Exception: return None
now=pd.Timestamp.now(tz='UTC'); mk=[]
for s in ["solana-multi-strikes-weekly","xrp-multi-strikes-weekly","solana-neg-risk-weekly","xrp-neg-risk-weekly","btc-multi-strikes-weekly","ethereum-multi-strikes-weekly"]:
    for e in get(f"https://gamma-api.polymarket.com/events?series_slug={s}&closed=false&active=true&limit=30") or []:
        for m in e.get('markets',[]):
            if not strikes(m.get('question','')): continue
            T=pd.Timestamp(m.get('endDate') or e['endDate']); created=pd.Timestamp(m.get('createdAt') or m.get('startDate') or e.get('startDate'))
            mk.append(dict(series=s,asset=s.split('-')[0],q=m['question'],tau=(T-now).total_seconds()/3600,age=(now-created).total_seconds()/3600,tok=json.loads(m['clobTokenIds'])))
def cost(levels,usd):
    # walk asks (price asc): average price paid for `usd` dollars
    got=0;spent=0
    for p,sz in levels:
        take=min(sz*p,usd-spent); spent+=take; got+=take/p
        if spent>=usd-1e-9: return spent/got
    return None
def one(m):
    b=get(f"https://clob.polymarket.com/book?token_id={m['tok'][0]}") or {}
    bids=sorted(((float(x['price']),float(x['size'])) for x in b.get('bids',[])),reverse=True)
    asks=sorted((float(x['price']),float(x['size'])) for x in b.get('asks',[]))
    if not bids or not asks: return None
    mid=(bids[0][0]+asks[0][0])/2
    noasks=[(1-p,sz) for p,sz in bids]  # buying NO = hitting YES bids
    r=dict(m,bid=bids[0][0],ask=asks[0][0],mid=mid,spread=asks[0][0]-bids[0][0])
    for usd in (10,100,500):
        cy=cost(asks,usd); cn=cost(noasks,usd)
        r[f'yes{usd}']=None if cy is None else cy-mid          # extra over mid per share
        r[f'no{usd}']=None if cn is None else cn-(1-mid)
    return r
with ThreadPoolExecutor(8) as ex: R=[r for r in ex.map(one,mk) if r]
D=pd.DataFrame(R); D.drop(columns=['tok']).to_csv('/tmp/w/books_now.csv',index=False)
D=D[(D.mid>0.03)&(D.mid<0.97)]
pd.set_option('display.width',200)
print(len(D)); print(D.groupby('asset')[['spread','yes10','no10','yes100','no100','yes500','no500']].median().round(4))
print(D.groupby('asset')[['spread','yes10','no10','yes100','no100']].quantile(.75).round(4))
D['ageb']=pd.cut(D.age,[0,12,24,48,1e4]); print(D[D.asset.isin(['solana','xrp'])].groupby('ageb',observed=True)[['spread','no10','no100']].agg(['median','count']).round(4))
