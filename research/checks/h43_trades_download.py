import json,subprocess,pandas as pd,numpy as np,sys,time,os
from concurrent.futures import ThreadPoolExecutor
def get(u):
    for k in range(4):
        try:
            r=subprocess.run(['curl','-s','--compressed','-m','60',u],capture_output=True,text=True); return json.loads(r.stdout)
        except Exception: time.sleep(2*(k+1))
    return None
sys.path.insert(0,'/home/user/sokovia-termianl/research')
B=pd.read_parquet('/tmp/w/b43.parquet'); B=B[B['set']=='2026 (test)']
N=int(sys.argv[1]) if len(sys.argv)>1 else 40
smp=B.sample(min(N,len(B)),random_state=1) if N<len(B) else B
ids=list(smp.id)
cond={}
for i in range(0,len(ids),40):
    q='&'.join(f'id={x}' for x in ids[i:i+40])
    for m in get(f'https://gamma-api.polymarket.com/markets?{q}&limit=50&closed=true') or []: cond[str(m['id'])]=(m['conditionId'],json.loads(m['clobTokenIds']))
print('cond',len(cond),'of',len(ids),flush=True)
def one(r):
    c=cond.get(str(r.id))
    if not c: return None
    t0=int(r.ts.timestamp()); out=[]; cur=None; pages=0
    while True:
        d=get(f'https://data-api.polymarket.com/v2/trades?condition_id={c[0]}&limit=500'+(f'&cursor={cur}' if cur else ''))
        if not d or 'data' not in d: break
        pages+=1
        x=d['data']; out+=[t for t in x if t0-3600<=t['timestamp']<=t0+6*3600]
        if not x or x[-1]['timestamp']<t0-3600: break
        cur=d.get('pagination',{}).get('next_cursor')
        if not cur or pages>60: break
    return dict(id=r.id,pages=pages,trades=[{k:t[k] for k in ('side','token_id','size','price','timestamp','outcome_index')} for t in out],yes_tok=c[1][0])
with ThreadPoolExecutor(10) as ex: R=[x for x in ex.map(one,smp.itertuples()) if x]
json.dump(R,open(f'/tmp/w/trades_{N}.json','w'))
print('pages mean',np.mean([x['pages'] for x in R]),'max',max(x['pages'] for x in R),'trades in window mean',np.mean([len(x['trades']) for x in R]))
