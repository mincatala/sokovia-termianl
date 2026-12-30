# Beta of the diagnostic copy series against BTC.
import sys,numpy as np,pandas as pd
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import hlcopy as H
C=H.load_candles('/tmp/hlw/raw/candles_1h')
ts,px=C['BTC']; b=pd.Series(px,index=ts); b=b.pct_change().dropna(); bd=H.daily(b)
D=pd.read_parquet(sys.argv[1])
print('BTC 210d ret', round((1+bd).prod()-1,3))
rows=[]
for c in D.columns:
    y=D[c].dropna(); x=bd.reindex(y.index).fillna(0)
    beta=np.cov(y,x)[0,1]/x.var(); a=y-beta*x
    rows.append(dict(cfg=c,sh=y.mean()/y.std()*np.sqrt(365),beta=beta,alpha_sh=a.mean()/a.std()*np.sqrt(365),corr=np.corrcoef(y,x)[0,1]))
R=pd.DataFrame(rows).sort_values('alpha_sh'); print(R.round(2).to_string(index=False))
