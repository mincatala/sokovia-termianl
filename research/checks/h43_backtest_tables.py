import pandas as pd, numpy as np, json, sys
sys.path.insert(0,'.')
from sokoresearch import polycrypto as pc
X26=pd.read_parquet('/tmp/w/x26.parquet')
X25=pc.panel('pm_crypto_markets','pm_crypto_prices')
out={}
def prep(X,tag):
    X=X.sort_values(['id','ts']).copy(); X['age_h']=(X.ts-X.groupby('id').ts.transform('min')).dt.total_seconds()/3600
    b=pc.bets(X,0.08)
    b2=pc.bets(X,0.08,half=0.02).set_index('id').net
    b['net2']=b.id.map(b2)
    b['set']=tag; return b
B=pd.concat([prep(X25,'2025 (discovery)'),prep(X26,'2026 (test)')])
B['stake']=10.0
B['pnl']=B.stake*B.net/B.price      # $10 of shares bought at `price`
B['pnl2']=B.stake*B.net2/(B.price+0.01)
B['day']=B['T'].dt.tz_convert(None).dt.floor('D')   # P&L booked on resolution day
B.to_parquet('/tmp/w/b43.parquet')
def stats(d):
    r=d.groupby('day').pnl.sum(); eq=r.cumsum()
    dd=(eq-eq.cummax()).min()
    days=pd.date_range(r.index.min(),r.index.max()); rr=r.reindex(days,fill_value=0)
    return dict(bets=len(d),hit=d.won.mean(),c_share=100*d.net.mean(),c_share_stress=100*d.net2.mean(),pnl=d.pnl.sum(),pnl_stress=d.pnl2.sum(),
                staked=d.stake.sum(),roi=d.pnl.sum()/d.stake.sum(),maxdd=dd,sharpe_daily_ann=rr.mean()/rr.std()*np.sqrt(365) if rr.std()>0 else np.nan,
                worst_day=r.min(),best_day=r.max(),pos_days=(r>0).mean())
res={}
for s,d in B.groupby('set'):
    res[s]={'all':stats(d)}
    res[s]['asset']={a:stats(g) for a,g in d.groupby('asset')}
    res[s]['age']={k:stats(g) for k,g in d.groupby(pd.cut(d.age_h,[-1,12,24,48,1000],labels=['0-12 h','12-24 h','24-48 h','>48 h']),observed=True)}
    res[s]['side']={k:stats(g) for k,g in d.groupby(np.where(d.yes,'Yes (named outcome)','No'))}
    res[s]['month']={str(k):stats(g) for k,g in d.groupby(d.day.dt.to_period('M'))}
    res[s]['excl_new']=stats(d[d.age_h>24])
# curves
curves={}
for s,d in B.groupby('set'):
    r=d.groupby('day')[['pnl','pnl2']].sum().sort_index()
    curves[s]=[{'d':str(i.date()),'eq':round(float(a),2),'eq2':round(float(b),2)} for i,a,b in zip(r.index,r.pnl.cumsum(),r.pnl2.cumsum())]
    for a,g in d.groupby('asset'):
        rr=g.groupby('day').pnl.sum().sort_index().cumsum()
        curves[f'{s}|{a}']=[{'d':str(i.date()),'eq':round(float(v),2)} for i,v in rr.items()]
    g=d[d.age_h>24]; rr=g.groupby('day').pnl.sum().sort_index().cumsum()
    curves[f'{s}|excl']=[{'d':str(i.date()),'eq':round(float(v),2)} for i,v in rr.items()]
json.dump({'stats':res,'curves':curves},open('/tmp/w/bt43.json','w'),default=float)
for s in res: print(s, {k:round(v,3) for k,v in res[s]['all'].items()}); print(' excl new', {k:round(v,3) for k,v in res[s]['excl_new'].items()})
for s in res:
    print(s, {a:(v['bets'],round(v['c_share'],1),round(v['pnl'])) for a,v in res[s]['asset'].items()})
