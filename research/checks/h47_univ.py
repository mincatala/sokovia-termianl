import json, subprocess, pandas as pd, time
rows=[]; cur=None; n=0
while True:
    u='https://gamma-api.polymarket.com/events/keyset?tag_slug=daily-temperature&closed=true&limit=100'+(f'&after_cursor={cur}' if cur else '')
    for k in range(4):
        r=subprocess.run(['curl','-s','--compressed','--max-time','90',u],capture_output=True,text=True)
        try: d=json.loads(r.stdout); break
        except Exception: time.sleep(3)
    ev=d.get('events') if isinstance(d,dict) else d
    if not ev: break
    for e in ev:
        for m in e.get('markets') or []:
            try: pr=json.loads(m.get('outcomePrices') or '[]')
            except Exception: pr=[]
            rows.append(dict(event=e['slug'],series=e.get('seriesSlug'),id=str(m['id']),cond=m.get('conditionId'),slug=m.get('slug'),
              p0=float(pr[0]) if pr else None,created=m.get('createdAt'),end=m.get('endDate'),vol=float(m.get('volumeNum') or m.get('volume') or 0),
              rs=m.get('resolutionSource'),fee=json.dumps(m.get('feeSchedule'))))
    n+=1; cur=d.get('next_cursor') if isinstance(d,dict) else None
    if n%20==0: print(n,len(rows),flush=True)
    if not cur: break
U=pd.DataFrame(rows).drop_duplicates('id'); U.to_parquet('/tmp/sokodb/hist/pm_wx_universe.parquet',index=False)
U['c']=pd.to_datetime(U.created,utc=True,format='mixed')
print(len(U), U.event.nunique(), U.c.min(), U.c.max()); print(U.groupby(U.c.dt.to_period('M')).agg(m=('id','size'),vol=('vol','sum')).to_string())
