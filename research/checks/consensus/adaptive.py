"""Round 3: models that adapt (SPEC3_adaptive.md, fixed before this run).

python3 adaptive.py
  Dynamic Model Averaging of the surprise (first print - consensus) for the 8 round-1 releases; core CPI adds the gap
  between an adaptive bottom-up forecast and the consensus. Scored on development (2012-17, 2018-Mar 2023) and on
  confirmation (Apr 2023-Mar 2025). Inputs: research-hist ff_consensus*.parquet, fred_weekly, fred_totalsa,
  manheim_muvvi and the FRED csv in /tmp/fredwork (see bottomup.py).
"""
import numpy as np, pandas as pd
import surprise as S
import bottomup as B
from dma import dma

KEYS = ['cpi', 'corecpi', 'corepce', 'nfp', 'ur', 'retail', 'coreretail', 'claims']
PER = [('2012-17', '2012-01-01', '2018-01-01'), ('2018-Mar23', '2018-01-01', '2023-04-01'),
       ('dev pooled', '2012-01-01', '2023-04-01'), ('confirm 23-25', '2023-04-01', '2025-04-01')]

dev = pd.read_parquet(S.H + 'ff_consensus.parquet')
cf = pd.read_parquet(S.H + 'ff_consensus_2325.parquet')
ff = pd.concat([dev, cf]).drop_duplicates(['key', 'ref'], keep='first')
S.F = {k: g.set_index('ref').sort_values('ts') for k, g in ff.groupby('key')}
for g in S.F.values():
    g['sur'] = g.actual - g.cons


def bottomup_adaptive():
    """SPEC2 components and aggregation, each component's OLS replaced by DMA over its SPEC2 regressors."""
    fc = {}
    for k, D in B.FR.items():
        D = D[D.index >= pd.Period('1999-01', 'M')]
        ok = [not B.SKIP(p) for p in D.index]
        o = dma(D.y.values, D.drop(columns='y').values, ok=ok)
        fc[k] = pd.Series(o['f'], index=D.index)
    FC = pd.DataFrame(fc)
    wtr_all = pd.concat([B.core.rename('core'), B.CM], axis=1)
    bu = {}
    for T in FC.index:
        x = FC.loc[T]
        if x.isna().any():
            continue
        wtr = wtr_all[wtr_all.index < T].dropna().iloc[-60:]
        w = np.linalg.lstsq(wtr[list(B.C)].values, wtr.core.values, rcond=None)[0]
        bu[T] = float(np.dot(w, x[list(B.C)].values))
    return pd.Series(bu)


def one_sided(e, ec, lags):
    s, p = S.dm(e, ec, lags)
    return s, (p / 2 if s < 0 else 1 - p / 2)


def main():
    bu = bottomup_adaptive()
    res, diag, paths = [], [], {}
    for key in KEYS:
        R = [r for r in S.rows_for(key) if not S.SKIP(r['ref'])]
        if key == 'corecpi':
            for r in R:
                b = bu.get(pd.Period(r['ref'], 'M'), np.nan)
                r['x'] = list(r['x']) + [b - r['cons']]
                r['bu'] = b
        R = [r for r in R if np.all(np.isfinite(r['x'])) and np.isfinite(r['y'])]
        R.sort(key=lambda r: r['ts'])
        y = np.array([r['y'] for r in R])
        o = dma(y, np.array([r['x'] for r in R]))
        P = pd.DataFrame(dict(ref=[r['ref'] for r in R], ts=[r['ts'] for r in R], sur=y, ph=o['f'], w0=o['w0'], dbar=o['dbar'],
                              actual=[r['actual'] for r in R], cons=[r['cons'] for r in R]))
        if key == 'corecpi':
            P['bu'] = [r['bu'] for r in R]
        for j in range(o['incl'].shape[1]):
            P[f'incl{j}'] = o['incl'][:, j]
        paths[key] = P
        lags = 4 if key == 'claims' else 0
        for per, a, z in PER:
            x = P[(P.ts >= a) & (P.ts < z)].dropna(subset=['ph'])
            e, ec = (x.sur - x.ph).values, x.sur.values
            s, p1 = one_sided(e, ec, lags)
            nz = (x.sur != 0) & (x.ph.abs() > 1e-9)
            res.append(dict(rel=key, per=per, n=len(x), rmse=np.sqrt((e ** 2).mean()), rmse_cons=np.sqrt((ec ** 2).mean()),
                            skill=1 - np.sqrt((e ** 2).mean() / (ec ** 2).mean()), dm=s, p1=p1, p1_bonf=min(1, 8 * p1),
                            sign=(np.sign(x.ph[nz]) == np.sign(x.sur[nz])).mean()))
        P['yr'] = pd.to_datetime(P.ts).dt.year
        d = P[P.yr >= 2012].groupby('yr')[['w0', 'dbar']].mean()
        d['rel'] = key
        diag.append(d.reset_index())
    T = pd.DataFrame(res)
    pd.set_option('display.width', 220)
    print(T.round(3).to_string(index=False))
    ok = {}
    for key in KEYS:
        t = T[T.rel == key].set_index('per')
        ok[key] = bool((t.loc[['2012-17', '2018-Mar23', 'confirm 23-25'], 'skill'] > 0).all() and t.loc['dev pooled', 'p1_bonf'] < 0.05)
    print('pass (better in both development halves and in confirmation, pooled development p < 0.05 after x8):', ok)
    D = pd.concat(diag)
    print('\nweight on the intercept-only models (= the consensus plus a drifting bias) and average delta, by year')
    print(D.pivot(index='yr', columns='rel', values='w0').round(2).to_string())
    print(D.pivot(index='yr', columns='rel', values='dbar').round(3).to_string())
    for key in KEYS:
        P = paths[key]
        c = [c for c in P.columns if c.startswith('incl')]
        print(key, 'inclusion probabilities, development average:', P[(P.ts >= '2012-01-01') & (P.ts < '2023-04-01')][c].mean().round(2).tolist())
    P = paths['corecpi'].dropna(subset=['bu'])
    print('\ndiagnostic, adaptive bottom-up alone vs the consensus (core CPI m/m):')
    for per, a, z in PER:
        x = P[(P.ts >= a) & (P.ts < z)]
        e, ec = (x.actual - x.bu).values, (x.actual - x.cons).values
        print(f'  {per:14s} n {len(x):3d}  RMSE {np.sqrt((e ** 2).mean()):.3f} vs {np.sqrt((ec ** 2).mean()):.3f}')
    T.to_csv('/tmp/adaptive_result.csv', index=False)
    pd.concat(paths).to_csv('/tmp/adaptive_paths.csv')


if __name__ == '__main__':
    main()
