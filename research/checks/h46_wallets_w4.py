import pandas as pd, numpy as np
W=pd.read_parquet('/tmp/w/W3.parquet')
W=W.sort_values(['id','t']).reset_index(drop=True)
# revealed ask for the traded outcome: BUY token X at p -> ask on X = p; SELL X at p -> ask on other = 1-p
W['side_first']=np.where(W.buy,W['first'],~W['first']); W['ask']=np.where(W.buy,W.price,1-W.price)
pay_side=np.where(W.side_first,W.up,1-W.up)
fee=lambda p,r,e:r*(p*(1-p))**e
G={k:(g.t.values,g.side_first.values,g.ask.values) for k,g in W.groupby('id')}
T=W[(W.grp=='top15')&W.buy].copy()
res={}
for lag in (0,1,2,3,5,10,20):
    px=[]
    for r in T.itertuples():
        if lag==0: px.append(r.ask); continue
        t,s,a=G[r.id]; k=np.where((t>=r.t+lag)&(t<r.t0+300)&(s==r.side_first))[0]
        px.append(a[k[0]] if len(k) else np.nan)
    px=np.array(px); ok=~np.isnan(px)
    won=np.where(T.side_first,T.up,1-T.up)
    net=won-px-fee(px,T.fee_rate.fillna(0).values,T.fee_exp.fillna(1).values)
    res[lag]=(ok.mean(),np.nanmean(net[ok]),np.nanmean(net[ok]*T.usd.values[ok]/px[ok])*0+np.nansum((net*T['size'].values)[ok]))
    print('lag %2ds: price available %.2f | net per share %+.2fc | PnL $%+.0f on these trades'%(lag,res[lag][0],100*res[lag][1],res[lag][2]))
# Same for a simple rule: buy after Binance move >1.5 sigma in last 3s, at next revealed ask >= lag
