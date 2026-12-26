"""Consensus + predicted surprise vs consensus, out of sample, for the 8 releases in SPEC.md (fixed before this run).

python3 surprise.py   (reads research-hist/ff_consensus.parquet, fred_weekly.parquet, fred_totalsa.parquet)
"""
import numpy as np, pandas as pd
from math import erf, sqrt

H = '/mnt/project-files/research-hist/'
ff = pd.read_parquet(H + 'ff_consensus.parquet')
fw = pd.read_parquet(H + 'fred_weekly.parquet')
ts = pd.read_parquet(H + 'fred_totalsa.parquet')
SKIP = lambda r: '2020-03' <= r[:7] <= '2021-06'


def wk(sid):
    x = fw[fw.sid == sid].copy()
    x['d'] = pd.to_datetime(x.ts).dt.tz_localize(None)
    return x.set_index('d').v.sort_index()


gas, ic, cc = wk('GASREGW'), wk('ICSA') / 1000, wk('CCSA') / 1000
gas_m = gas.groupby(gas.index.to_period('M')).mean()
gas_mm = (gas_m / gas_m.shift(1) - 1) * 100
veh = ts.set_index(pd.to_datetime(ts.ts).dt.to_period('M')).v
veh_mm = (veh / veh.shift(1) - 1) * 100


def survey(s):  # value for the week ending on the Saturday between the 12th and the 18th (payroll survey week)
    x = s[(s.index.day >= 12) & (s.index.day <= 18)]
    return pd.Series(x.values, index=x.index.to_period('M'))


ic_s, cc_s = survey(ic), survey(cc)
ic_d = ic_s - ic_s.shift(1)
cc_p = (cc_s / cc_s.shift(1) - 1) * 100

F = {k: g.set_index('ref').sort_values('ts') for k, g in ff.groupby('key')}
for k, g in F.items():
    g['sur'] = g.actual - g.cons


def P(r):
    return pd.Period(r, 'M')


def lagref(r, n):
    return str(P(r) - n)


def get(k, r, col):
    g = F[k]
    return g.at[r, col] if r in g.index else np.nan


def rows_for(key):
    g, out = F[key], []
    for r, x in g.iterrows():
        if key == 'claims':
            i = g.index.get_loc(r)
            if i == 0:
                continue
            prv = g.iloc[i - 1]
            feats = [x.cons - x.prev, prv.sur]
        else:
            p = P(r)
            if key == 'cpi':
                feats = [gas_mm.get(p, np.nan), x.cons - x.prev, get(key, lagref(r, 1), 'sur')]
            elif key == 'corecpi':
                feats = [x.cons - np.nanmean([get(key, lagref(r, i), 'actual') for i in (1, 2, 3)]), get(key, lagref(r, 1), 'sur'), float(p.month == 1)]
            elif key == 'corepce':
                feats = [get('corecpi', r, 'sur'), get('coreppi', r, 'sur'), get(key, lagref(r, 1), 'sur')]
            elif key == 'nfp':
                feats = [get('adp', r, 'sur'), ic_d.get(p, np.nan), x.cons - x.prev, get(key, lagref(r, 1), 'sur')]
            elif key == 'ur':
                feats = [cc_p.get(p, np.nan), x.prev - get(key, lagref(r, 1), 'prev'), x.cons - x.prev]
            elif key == 'retail':
                feats = [veh_mm.get(p, np.nan), gas_mm.get(p, np.nan), x.cons - x.prev, get(key, lagref(r, 1), 'sur')]
            elif key == 'coreretail':
                feats = [gas_mm.get(p, np.nan), x.cons - x.prev, get(key, lagref(r, 1), 'sur')]
        out.append(dict(ref=r, ts=x.ts, y=x.sur, x=feats, actual=x.actual, cons=x.cons))
    return out


def ncdf(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


def dm(e1, e2, lags):
    d = e1 ** 2 - e2 ** 2
    n, m = len(d), d.mean()
    u = d - m
    v = (u ** 2).sum() / n + 2 * sum((1 - l / (lags + 1)) * (u[l:] * u[:-l]).sum() / n for l in range(1, lags + 1))
    s = m / np.sqrt(max(v, 1e-18) / n)
    return s, 2 * (1 - ncdf(abs(s)))


def main():
    STEP = dict(cpi=.1, corecpi=.1, corepce=.1, nfp=1, ur=.1, retail=.1, coreretail=.1, claims=1)
    res, paths = [], {}
    for key in ['cpi', 'corecpi', 'corepce', 'nfp', 'ur', 'retail', 'coreretail', 'claims']:
        R = [r for r in rows_for(key) if not SKIP(r['ref']) and np.all(np.isfinite(r['x'])) and np.isfinite(r['y'])]
        R.sort(key=lambda r: r['ts'])
        minT = 260 if key == 'claims' else 60
        o = []
        for i in range(minT, len(R)):
            tr = R[:i]
            X = np.c_[np.ones(len(tr)), np.array([r['x'] for r in tr])]
            b = np.linalg.lstsq(X, np.array([r['y'] for r in tr]), rcond=None)[0]
            ph = b[0] + np.dot(b[1:], R[i]['x'])
            o.append(dict(ref=R[i]['ref'], ts=R[i]['ts'], y=R[i]['y'], ph=ph))
        o = pd.DataFrame(o)
        o = o[o.ts >= '2012-01-01']
        paths[key] = o
        lags = 4 if key == 'claims' else 0
        for per, a, z in [('2012-17', '2012-01-01', '2018-01-01'), ('2018-23', '2018-01-01', '2024-01-01'), ('all', '2012-01-01', '2024-01-01')]:
            x = o[(o.ts >= a) & (o.ts < z)]
            es, ec = (x.y - x.ph).values, x.y.values          # Sokovia error, consensus error
            s, p = dm(es, ec, lags)
            big = np.abs(x.ph) > STEP[key] / 2
            hit = (np.sign(x.ph[big]) == np.sign(x.y[big])).mean() if big.sum() else np.nan
            nz = big & (x.y != 0)
            hit_nz = (np.sign(x.ph[nz]) == np.sign(x.y[nz])).mean() if nz.sum() else np.nan
            res.append(dict(rel=key, per=per, n=len(x), rmse_cons=np.sqrt((ec ** 2).mean()), rmse_sok=np.sqrt((es ** 2).mean()),
                            mae_cons=np.abs(ec).mean(), mae_sok=np.abs(es).mean(), skill=1 - np.sqrt((es ** 2).mean() / (ec ** 2).mean()),
                            dm=s, p=p, p_bonf=min(1, p * 8), n_big=int(big.sum()), hit=hit, hit_nonzero=hit_nz))
        Xa = np.c_[np.ones(len(R)), np.array([r['x'] for r in R])]
        b = np.linalg.lstsq(Xa, np.array([r['y'] for r in R]), rcond=None)[0]
        print(key, 'full-sample coefficients (const, regressors in SPEC order):', np.round(b, 3))
    T = pd.DataFrame(res)
    pd.set_option('display.width', 220)
    print(T.round(3).to_string(index=False))
    T.to_csv('/tmp/surprise_result.csv', index=False)
    pd.concat({k: v for k, v in paths.items()}).to_csv('/tmp/surprise_paths.csv')


if __name__ == '__main__':
    main()
