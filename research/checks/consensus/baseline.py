"""Baseline: the engine's current release models (buildForecasts in collector.mjs, v50) against the consensus.

The models are rebuilt here as in the engine: today's revised FRED data, expanding-window OLS, first 60 months training,
pandemic months left out. Their out-of-sample forecast is scored against the first print (ForexFactory `actual`), the same
target the consensus is scored on, for 2012 to Feb 2023. Revised inputs flatter the models (they could not have known
them), so a loss here is conclusive and a win would need a real-time re-run.

python3 baseline.py <work dir>   (FRED csv files are fetched with curl into the work dir)
"""
import io, os, subprocess, sys
import numpy as np, pandas as pd
from surprise import F, dm, gas_m, ic, cc, SKIP

W = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fredwork'
os.makedirs(W, exist_ok=True)


def fred(sid):
    f = os.path.join(W, sid + '.csv')
    if not os.path.exists(f):
        subprocess.run(['curl', '-s', '-m', '60', '-o', f, f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}'], check=True)
    d = pd.read_csv(f)
    d.columns = ['d', 'v']
    d['v'] = pd.to_numeric(d.v, errors='coerce')
    return pd.Series(d.v.values, index=pd.to_datetime(d.d).dt.to_period('M')).dropna()


pct = lambda s: (s / s.shift(1) - 1) * 100
cpi, core, food = pct(fred('CPIAUCSL')), pct(fred('CPILFESL')), pct(fred('CPIUFDSL'))
pcec = pct(fred('PCEPILFE'))
nfp = fred('PAYEMS').diff()
adp = (fred('ADPMNUSNERSA') / 1000).diff()
ur = fred('UNRATE')
rs, rsx = pct(fred('RSAFS')), pct(fred('RSXFS'))
gas = pct(gas_m)
icm = (ic.groupby(ic.index.to_period('M')).mean())
ccm = cc.groupby(cc.index.to_period('M')).mean()
avg = lambda s, n: s.shift(1).rolling(n).mean()

M = {  # target, regressors (engine definitions), naive
    'cpi': (cpi, [avg(core, 12), avg(food, 12), gas]),
    'corecpi': (core, [avg(core, 12), avg(core, 3)]),
    'corepce': (pcec, [core, avg(pcec, 12)]),
    'nfp': (nfp, [avg(nfp, 3), icm.diff(), adp]),
    'ur': (ur.diff(), [pct(ccm), pct(icm)]),
    'retail': (rs, [avg(rs, 3), gas]),
    'coreretail': (rsx, [avg(rsx, 3), gas]),
}
out = []
for key, (y, xs) in M.items():
    D = pd.concat([y.rename('y')] + [x.rename(f'x{i}') for i, x in enumerate(xs)], axis=1).dropna()
    D = D[[not SKIP(str(p)) for p in D.index]]
    D = D[D.index >= pd.Period('1999-01', 'M')]
    fc = {}
    for i in range(60, len(D)):
        tr, p = D.iloc[:i], D.index[i]
        if p < pd.Period('2012-01', 'M'):
            continue
        X = np.c_[np.ones(len(tr)), tr.iloc[:, 1:].values]
        b = np.linalg.lstsq(X, tr.y.values, rcond=None)[0]
        f = b[0] + np.dot(b[1:], D.iloc[i, 1:].values)
        if key == 'ur':
            f += ur.get(p - 1, np.nan)
        fc[str(p)] = f
    g = F[key]
    rows = [(r, g.at[r, 'actual'], g.at[r, 'cons'], fc[r]) for r in g.index if r in fc]
    R = pd.DataFrame(rows, columns=['ref', 'first', 'cons', 'sok'])
    for per, a, z in [('2012-17', '2012-01', '2018-01'), ('2018-23', '2018-01', '2024-01')]:
        x = R[(R.ref >= a) & (R.ref < z)]
        es, ec = (x['first'] - x.sok).values, (x['first'] - x.cons).values
        s, pv = dm(es, ec, 0)
        out.append(dict(rel=key, per=per, n=len(x), rmse_cons=np.sqrt((ec ** 2).mean()), rmse_engine=np.sqrt((es ** 2).mean()),
                        ratio=np.sqrt((es ** 2).mean() / (ec ** 2).mean()), dm=s, p=pv))
T = pd.DataFrame(out)
pd.set_option('display.width', 200)
print(T.round(3).to_string(index=False))
