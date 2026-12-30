"""SVXY driver map (scaled to -0.5x before Mar 2018): SPY, SPY^2 (convexity), the change in VIX3M (the vol level at the
futures' horizon; closes 16:15, SVXY 16:00), and yesterday's curve log(VIX3M/VIX) (carry). LMG R² shares by era;
5-6 Feb 2018 (Volmageddon) reported with and without."""
import itertools, numpy as np, pandas as pd, statsmodels.api as sm
from math import factorial
exec(open('research/checks/etf_resid/scan.py').read().split('def roll_beta')[0])
D = pd.DataFrame({'y': R.SVXY, 'S&P 500': R.SPY * 100, 'Convexity (SPY^2)': (R.SPY * 100) ** 2, 'Vol level (dVIX3M)': np.log(AC['^VIX3M']).diff() * 100,
                  'Carry (curve t-1)': curve * 100}).dropna()
D['y'] *= 100
def r2(cols, d): return sm.OLS(d.y, sm.add_constant(d[list(cols)])).fit().rsquared if cols else 0.0
def lmg(d, k):
    n = len(k); out = {}
    for j in k:
        rest = [c for c in k if c != j]
        out[j] = sum(factorial(m) * factorial(n - m - 1) / factorial(n) * (r2(S + (j,), d) - r2(S, d)) for m in range(n) for S in itertools.combinations(rest, m))
    return out
k = [c for c in D.columns if c != 'y']
for nm, a, b, drop in [('2012-17', '2012', '2017', False), ('2018-21', '2018', '2021', False), ('2018-21 ex 5-6 Feb 2018', '2018', '2021', True), ('2022-26', '2022', '2026', False), ('last 252d', None, None, False)]:
    d = D.iloc[-252:] if a is None else D.loc[a:b]
    if drop: d = d.drop(pd.to_datetime(['2018-02-05', '2018-02-06']), errors='ignore')
    sh = lmg(d, k); m = sm.OLS(d.y, sm.add_constant(d[k])).fit()
    print(f"{nm}: R² {sum(sh.values()):.2f} | " + ' | '.join(f"{c} {v:.2f} (b {m.params[c]:+.2f})" for c, v in sh.items()))
