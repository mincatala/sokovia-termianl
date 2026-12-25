import json,pandas as pd,numpy as np
B=pd.read_parquet('/tmp/w/b43.parquet'); B=B[B['set']=='2026 (test)'].set_index('id')
R=json.load(open('/tmp/w/trades_99999.json'))
rows=[]
for x in R:
    b=B.loc[x['id']]; t0=int(b.ts.timestamp()); ours_yes=bool(b.yes)
    for off in (0.0,0.02,0.05):
        bid=b.q-off   # resting bid for our token, posted at time t0
        got=0.0
        for t in sorted(x['trades'],key=lambda t:t['timestamp']):
            if not (t0<t['timestamp']<=t0+6*3600): continue
            is_yes=t['token_id']==x['yes_tok']
            # someone sells OUR token at <= bid  (taker SELL of ours, or taker BUY of the other at >= 1-bid)
            if t['side']=='SELL' and is_yes==ours_yes and t['price']<=bid: got+=t['size']*bid
            elif t['side']=='BUY' and is_yes!=ours_yes and t['price']>=1-bid: got+=t['size']*bid
            if got>=10: break
        rows.append(dict(id=x['id'],asset=b.asset,off=off,age=b.age_h,filled=got>=10,partial=got>0,net=float(b.won)-bid,net_mid=b.net))
D=pd.DataFrame(rows)
for off,g in D.groupby('off'):
    f=g[g.filled]; print(f'bid at mid-{off:.2f}: filled $10 {g.filled.mean():.1%}  net if filled {100*f.net.mean():+.2f} c (n={len(f)}, se {100*f.net.std()/np.sqrt(max(len(f),1)):.2f})  unfilled bets net at mid {100*g[~g.filled].net_mid.mean():+.2f} c')
    print('   by asset', {a:(round(gg.filled.mean(),3), round(100*gg[gg.filled].net.mean(),1)) for a,gg in g.groupby('asset')})
