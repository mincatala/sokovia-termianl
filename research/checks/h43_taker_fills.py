import json,pandas as pd,numpy as np,sys
B=pd.read_parquet('/tmp/w/b43.parquet'); B=B[B['set']=='2026 (test)'].set_index('id')
R=json.load(open(sys.argv[1])); FEE=0.07
W=int(sys.argv[2]) if len(sys.argv)>2 else 7200
rows=[]
for x in R:
    b=B.loc[x['id']]; t0=int(b.ts.timestamp())
    ours_yes=bool(b.yes)
    tr=[]
    for t in x['trades']:
        if not (t0 < t['timestamp'] <= t0+W): continue
        is_yes_tok = t['token_id']==x['yes_tok']
        # price paid for OUR token by a taker buying it
        if t['side']=='BUY' and is_yes_tok==ours_yes: tr.append((t['timestamp'],t['price'],t['size']))
        elif t['side']=='SELL' and is_yes_tok!=ours_yes: tr.append((t['timestamp'],1-t['price'],t['size']))
    tr.sort()
    usd=0; sh=0
    for ts,p,s in tr:
        take=min(p*s,10-usd); usd+=take; sh+=take/p
        if usd>=10-1e-9: break
    filled=usd>=10-1e-9
    vw=usd/sh if sh else np.nan
    n_all=len([t for t in x['trades'] if t0<t['timestamp']<=t0+W])
    rows.append(dict(id=x['id'],asset=b.asset,age=b.age_h,yes=ours_yes,q=b.q,won=b.won,trades_win=n_all,our_side_trades=len(tr),filled10=filled,vwap=vw,
                     slip=vw-b.q if sh else np.nan,net_mid=b.net,net_fill=(float(b.won)-vw-FEE*vw*(1-vw)) if filled else np.nan,
                     first_px=tr[0][1] if tr else np.nan))
D=pd.DataFrame(rows); D.to_parquet(sys.argv[1].replace('.json','_fill.parquet'))
pd.set_option('display.width',200)
print('bets',len(D),'any trade in window',(D.trades_win>0).mean().round(3),'our-side trade',(D.our_side_trades>0).mean().round(3),'filled $10',D.filled10.mean().round(3))
f=D[D.filled10]
print('filled: mean slip vs mid %.2fc median %.2fc; net at mid %.2fc vs net at real fills %.2fc (n=%d)'%(100*f.slip.mean(),100*f.slip.median(),100*f.net_mid.mean(),100*f.net_fill.mean(),len(f)))
print('unfilled net at mid %.2fc (n=%d)'%(100*D[~D.filled10].net_mid.mean(),(~D.filled10).sum()))
for k,g in D.groupby('asset'): ff=g[g.filled10]; print(k,len(g),'fill %.2f'%g.filled10.mean(),'net_fill %.2fc'%(100*ff.net_fill.mean()),'net_mid(filled) %.2fc'%(100*ff.net_mid.mean()),'slip %.2fc'%(100*ff.slip.mean()))
for k,g in D.groupby(pd.cut(D.age,[-1,12,24,48,1e4])): ff=g[g.filled10]; print(k,len(g),'fill %.2f'%g.filled10.mean(),'net_fill %.2fc'%(100*ff.net_fill.mean()),'net_mid(filled) %.2fc'%(100*ff.net_mid.mean()),'slip %.2fc'%(100*ff.slip.mean()))
