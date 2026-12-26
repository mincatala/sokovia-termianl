import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
def load(s):
    d=json.load(open(f'/tmp/opt/yh/{s}.json'))['chart']['result'][0]
    q=d['indicators']; c=q['adjclose'][0]['adjclose'] if 'adjclose' in q else q['quote'][0]['close']
    x=pd.Series(c,index=pd.to_datetime(d['timestamp'],unit='s').normalize()).dropna(); return x[~x.index.duplicated(keep='last')]
S=['TLT','TLH','EDV','ZROZ','TMF','ZN=F','ZB=F','UB=F']
P=pd.DataFrame({s:load(s) for s in S}).sort_index()
P=P[P.index.dayofweek<5]
spy=load('TLT').index
P=P.reindex(P.index[P.index.isin(spy)])   # NYSE trading calendar
R=P.pct_change()
idx=P.index; s=pd.Series(np.arange(len(idx)),index=idx); ym=idx.to_period('M')
fe=s.groupby(ym).transform('count').values-s.groupby(ym).cumcount().values; fs=s.groupby(ym).cumcount().values+1
# day profile TLT and ZROZ
prof={}
for k in range(6,0,-1): prof[f'-{k}']=(fe==k)
for k in (1,2,3): prof[f'+{k}']=(fs==k)
print('mean return by trading day around month end (bp), 2010-2025')
print(pd.DataFrame({s:{k:R[s][m]['2010':'2025'].mean()*1e4 for k,m in prof.items()} for s in ['TLT','EDV','ZROZ','TMF','ZB=F','UB=F','ZN=F']}).round(1).T.to_string())
# per trade: last 3 days compounded
w=pd.Series(fe<=3,index=idx)
COST={'TLT':2,'TLH':4,'EDV':4,'ZROZ':8,'TMF':4,'ZN=F':0.5,'ZB=F':0.7,'UB=F':1.0}   # bp per side, assumed
rows={}
for sname in S:
    r=R[sname]['2010':'2025-12-23']; ww=w['2010':'2025-12-23']
    tr=(1+r[ww]).groupby(r[ww].index.to_period('M')).prod()-1-2*COST[sname]/1e4
    vol=r.std()*np.sqrt(252)
    rows[sname]=dict(n=len(tr),mean_bp=tr.mean()*1e4,hit=(tr>0).mean(),sharpe=tr.mean()/tr.std()*np.sqrt(12),ann_ret=tr.mean()*12,vol_ann=vol,
                     ret_at_TLT_risk=tr.mean()*12*(R['TLT']['2010':'2025'].std()/r.std()),worst=tr.min()*1e4,
                     y20_25=(lambda t:t.mean()/t.std()*np.sqrt(12))(tr['2020':]))
print('\nlast 3 trading days, per trade, net of assumed costs, 2010-01 to 2025-12-23 (holdout untouched)')
print(pd.DataFrame(rows).T.round(3).to_string())
# same common period from 2010 already; ZROZ/EDV starts 2009-2007; UB starts 2010? report n
