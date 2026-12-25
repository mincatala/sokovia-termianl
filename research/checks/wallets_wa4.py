import pandas as pd, numpy as np
Q=pd.read_parquet('/tmp/w/Q.parquet'); T=pd.read_parquet('/tmp/sokodb/hist/pm_wallet_trades7d.parquet')
Q['pb']=pd.cut(Q.avg_price,[-.01,.2,.5,.8,.95,1.01],labels=['<0.2','0.2-0.5','0.5-0.8','0.8-0.95','>0.95'])
F=Q.groupby('wallet').agg(n=('total_pnl','size'),pnl=('total_pnl','sum'),cost=('cost','sum'),win=('total_pnl',lambda x:(x>0).mean()),
    hold_h=('hold_h','median'),lead_d=('lead_d','median'),med_cost=('cost','median'),span_d=('last_event_at',lambda x:(x.max()-x.min())/86400))
F['roi']=F.pnl/F.cost
pos=Q[Q.total_pnl>0].groupby('wallet').total_pnl
F['top10_share']=pos.apply(lambda x:x.nlargest(10).sum()/x.sum())
for b in ['<0.2','0.2-0.5','0.5-0.8','0.8-0.95','>0.95']:
    F['px'+b]=Q[Q.pb==b].groupby('wallet').cost.sum()/F.cost
cc=Q.groupby(['wallet','cat']).cost.sum().unstack().fillna(0); F['main_cat']=cc.idxmax(axis=1); F['main_cat_share']=cc.max(axis=1)/cc.sum(axis=1)
both=Q.groupby(['wallet','condition_id']).outcome_index.nunique(); F['both_sides']=(both>1).groupby('wallet').mean()
t=T.groupby('wallet').agg(fills=('t','size'),taker=('taker','mean'),hours=('t',lambda x:pd.to_datetime(x,unit='s').dt.hour.nunique()))
F=F.join(t); F['fills']=F.fills.fillna(0); F['fills_day']=F.fills/7; F['maker']=1-F.taker
def arche(r):
    if r.fills_day>=100 and r.maker>=0.6: return 'market maker (bot)'
    if r.fills_day>=100 and r.maker<0.6: return 'fast taker (bot)'
    if (r['px>0.95']+r['px0.8-0.95'])>=0.6: return 'favourites grinder'
    if r['px<0.2']>=0.35: return 'longshot hunter'
    if r.n<=300 and r.top10_share>=0.6: return 'concentrated conviction'
    return 'discretionary / mixed'
F['arch']=F.apply(arche,axis=1)
F.to_parquet('/tmp/w/F.parquet')
pd.set_option('display.width',250)
A=F.groupby('arch').agg(wallets=('pnl','size'),pnl=('pnl','sum'),cost=('cost','sum'),roi_med=('roi','median'),win=('win','median'),positions=('n','median'),
   fills_day=('fills_day','median'),maker=('maker','median'),hours=('hours','median'),hold_h=('hold_h','median'),lead_d=('lead_d','median'),top10=('top10_share','median'),both=('both_sides','median'))
A['roi_agg %']=100*A.pnl/A.cost; print(A.sort_values('pnl',ascending=False).round(3).to_string())
print('\nmain category by archetype (wallet counts):'); print(pd.crosstab(F.arch,F.main_cat).to_string())
print('\nROI by archetype x main category (aggregate %):'); x=F.groupby(['arch','main_cat']).apply(lambda g:100*g.pnl.sum()/g.cost.sum()).unstack(); print(x.round(1).to_string())
