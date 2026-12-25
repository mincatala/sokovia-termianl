import pandas as pd, numpy as np, sys
sys.path.insert(0,'.')
from scipy.stats import norm, t as tdist
from sokoresearch import polycrypto as pc
X=pd.read_parquet('/tmp/w/x26.parquet')
K=pd.read_parquet('/tmp/sokodb/hist/binance_spot_1h.parquet'); K={s:d.drop_duplicates('ts').set_index('ts').c.sort_index() for s,d in K.groupby('sym')}
def spot_at(a,ts):
    k=K[a]; i=k.index.searchsorted(ts,side='right')-1; return k.iloc[i]
X['S24']=[spot_at(a,ts-pd.Timedelta(hours=24)) for a,ts in zip(X.asset,X.ts)]
def prob(S,v,cdf=norm.cdf):
    s=v*np.sqrt(X.tau); z=lambda K_: np.where(np.isinf(K_),np.inf,np.log(np.maximum(K_,1e-9)/S)/s)
    return cdf(z(X.hi))-cdf(z(X.lo))
base=X.model.copy()
res={}
def ev(name):
    for th in (0.08,):
        b=pc.bets(X,th); res[name]=(len(b),round(100*b.net.mean(),2),round(100*b[b.age_h>24].net.mean(),2) if 'age_h' in b else None)
X=X.sort_values(['id','ts']); X['age_h']=(X.ts-X.groupby('id').ts.transform('min')).dt.total_seconds()/3600
ev('base lognormal')
nu=4; tc=lambda z: tdist.cdf(z*np.sqrt(nu/(nu-2)),nu)
X['model']=0.5*prob(X.S,X.v7,tc)+0.5*prob(X.S,X.v30,tc); ev('Student-t nu=4 (fat tails)')
X['model']=0.5*prob(X.S,X.v7*1.3)+0.5*prob(X.S,X.v30*1.3); ev('vol x1.3')
X['model']=0.5*prob(X.S24,X.v7)+0.5*prob(X.S24,X.v30); ev('PLACEBO spot 24 h old')
X['model']=0.5*prob(X.S,X.v7)+0.5*prob(X.S,X.v30)
# shuffle model within event-time (same asset & resolution & ts) - breaks strike link
rng=np.random.default_rng(0); X['model']=X.groupby(['asset','T','ts']).model.transform(lambda s: rng.permutation(s.values)); ev('PLACEBO model shuffled across strikes of same event & time')
X['model']=base.reindex(X.index)
# no model: fade any price that moved >8c from 0.5? mean-reversion to 'prior'
for k,v in res.items(): print(f'{k:60s} bets {v[0]:5d}  net {v[1]:+6.2f} c   (markets >24h old {v[2]:+6.2f} c)')
