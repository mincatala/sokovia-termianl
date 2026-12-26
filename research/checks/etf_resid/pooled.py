"""Pooled view of the slow deviation: each day, across the ETFs, the 60-day residual sum (in units of its own daily
residual sd x sqrt(60)) against the next 20 days' hedged return from close t+1 (in the same units). Fama-MacBeth: one
cross-sectional slope per day, averaged; Newey-West t over the overlapping days (lag 25). 2026 left out."""
import numpy as np, pandas as pd, statsmodels.api as sm
exec(open('research/checks/etf_resid/scan.py').read().split('rows = []')[0])
Z, F = {}, {}
for s, (X, Xs) in SPEC.items():
    if s in ('SVXY',): continue                     # a volatility product, not an equity sector: kept out of the pooled book
    y = R[s]; B = roll_beta(y, X); bt = B[X.columns]
    e = y - B.a - (bt * X).sum(1, min_count=X.shape[1]); sd = e.rolling(252, min_periods=120).std()
    hh = y - (bt.shift(1) * X).sum(1, min_count=X.shape[1])
    Z[s] = e.rolling(60).sum() / (sd * np.sqrt(60)); F[s] = hh.shift(-2).rolling(20).sum().shift(-19) / (sd * np.sqrt(20))
Z, F = pd.DataFrame(Z), pd.DataFrame(F)
sl = []
for t in Z.index:
    z, f = Z.loc[t], F.loc[t]; m = z.notna() & f.notna()
    if m.sum() >= 10:
        zz = z[m] - z[m].mean(); sl.append((t, (zz * (f[m] - f[m].mean())).sum() / (zz ** 2).sum(), m.sum()))
S = pd.DataFrame(sl, columns=['d', 'b', 'n']).set_index('d')
for per, a, b in [('2007-15', '2007', '2015'), ('2016-25', '2016', '2025'), ('2007-25', '2007', '2025')]:
    x = S.b.loc[a:b]; m = sm.OLS(x.values, np.ones(len(x))).fit(cov_type='HAC', cov_kwds={'maxlags': 25})
    print(f"{per}: mean cross-sectional slope {m.params[0]:+.3f} (t {m.tvalues[0]:.2f}), days {len(x)}, ETFs per day {S.n.loc[a:b].median():.0f}")
for yr, g in S.b.loc['2007':'2025'].groupby(S.loc['2007':'2025'].index.year): print(yr, f"{g.mean():+.3f}", end=' | ')
