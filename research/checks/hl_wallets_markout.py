# Hyperliquid wallets study: markouts of the leaders' fills at +5 min and +1 h on 5-minute opens.
import sys,numpy as np,pandas as pd
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import hlcopy as H
C5=H.load_candles('/tmp/hlw/raw/candles_5m'); C1=H.load_candles('/tmp/hlw/raw/candles_1h')
F=pd.read_parquet('/tmp/hlw/work/fills.parquet'); F=F[~F.spot]
S=pd.read_parquet('/tmp/hlw/work/wallet_styles.parquet')[['style']]
F=F.join(S,on='a',how='inner')
out=[]
for c,g in F.groupby('coin'):
    if c not in C5: continue
    ts,px=C5[c]; g=g[(g.t>ts[0])&(g.t<ts[-1]-3600e3)]
    if g.empty: continue
    sg=np.where(g.side=='B',1,-1)
    res={'a':g.a.values,'style':g['style'].values,'maker':~g.crossed.values,'ntl':g.ntl.values,'coin':c}
    for lab,dt in [('5m',300e3),('1h',3600e3)]:
        i=np.searchsorted(ts,g.t.values+dt)   # first bar open at/after t+dt (ceil to next 5m)
        res['mo_'+lab]=sg*(px[np.clip(i,0,len(px)-1)]/g.px.values-1)*1e4
    out.append(pd.DataFrame(res))
M=pd.concat(out)
def w(d,col): return np.average(d[col],weights=d.ntl)
rows=[]
for (s,m),d in M.groupby(['style','maker']):
    rows.append(dict(style=s,maker=m,fills=len(d),ntl_M=d.ntl.sum()/1e6,**{c:w(d,c) for c in ['mo_5m','mo_1h']}))
pd.set_option('display.width',200); print(pd.DataFrame(rows).round(2).to_string(index=False))
M.to_parquet('/tmp/hlw/work/markouts.parquet')
