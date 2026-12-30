"""What moves the US 10-year yield. Weekly changes (Wednesday to Wednesday, so European and US closes line up better),
2004-2026. Drivers chosen by theory: Fed path (2y), inflation (WTI), growth and risk (S&P 500, copper), global rates
(euro-area AAA 10y), the dollar (broad index), fear (VIX). R² shares by LMG (average over all orderings, exact over subsets).
Also: expectations vs term premium (Kim-Wright THREEFYTP10), the last 52 weeks, and a fair-value residual."""
import itertools, numpy as np, pandas as pd, statsmodels.api as sm
H = '/mnt/project-files/research-hist/'
def fred(f, sid):
    d = pd.read_parquet(H + f + '.parquet'); d = d[d.sid == sid]
    return pd.Series(d.v.values, index=pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize()).sort_index().astype(float)
y = pd.read_parquet(H + 'yahoo_daily.parquet'); y['d'] = pd.to_datetime(y.ts).dt.tz_localize(None).dt.normalize()
spx = y[y.sym == '^GSPC'].set_index('d').c.sort_index()
hg = pd.read_csv(H + 'hg_yahoo.csv', index_col=0, parse_dates=True).hg; hg.index = hg.index.tz_localize(None).normalize()
vix = pd.read_csv(H + 'vixcls.csv', index_col=0, parse_dates=True).iloc[:, 0]
tp = pd.read_csv(H + 'threefytp10.csv', index_col=0, parse_dates=True).iloc[:, 0]
D = pd.concat({'y10': fred('fred_cmt_yields', 'DGS10'), 'y2': fred('fred_cmt_yields', 'DGS2'), 'wti': fred('fred_extra', 'DCOILWTICO'),
               'bund': fred('ecb_aaa_yields', 'EA_AAA_PY_10Y'), 'usd': fred('fred_daily', 'DTWEXBGS'), 'spx': spx, 'cu': hg,
               'vix': pd.to_numeric(vix, errors='coerce'), 'tp': pd.to_numeric(tp, errors='coerce')}, axis=1)
D = D[~D.index.duplicated()].sort_index().ffill(limit=3).loc['2004-09-01':]
W = D.resample('W-WED').last()
X = pd.DataFrame({'Fed path (2y)': W.y2.diff() * 100, 'Oil (WTI)': np.log(W.wti.where(W.wti > 0)).diff() * 100,
                  'S&P 500': np.log(W.spx).diff() * 100, 'Copper': np.log(W.cu).diff() * 100, 'Bund 10y': W.bund.diff() * 100,
                  'Dollar': np.log(W.usd).diff() * 100, 'VIX': W.vix.diff()})
Y = (W.y10.diff() * 100).rename('d10')                         # bp per week
def r2(yv, Xv): return sm.OLS(yv, sm.add_constant(Xv)).fit().rsquared if Xv.shape[1] else 0.0
def lmg(yv, Xv):
    k = Xv.columns.tolist(); n = len(k); cache = {}
    def R(S):
        S = tuple(sorted(S))
        if S not in cache: cache[S] = r2(yv, Xv[list(S)])
        return cache[S]
    from math import factorial
    out = {}
    for j in k:
        rest = [c for c in k if c != j]; tot = 0.0
        for m in range(n):
            for S in itertools.combinations(rest, m):
                w = factorial(m) * factorial(n - m - 1) / factorial(n)
                tot += w * (R(S + (j,)) - R(S))
        out[j] = tot
    return out, R(tuple(k))
eras = [('2004-09', '2004', '2009'), ('2010-15', '2010', '2015'), ('2016-21', '2016', '2021'), ('2022-26', '2022', '2026'), ('last 52w', None, None)]
rows, signs = [], []
for nm, a, b in eras:
    dd = pd.concat([Y, X], axis=1).dropna()
    dd = dd.iloc[-52:] if a is None else dd.loc[a:b]
    sh, tot = lmg(dd.d10, dd[X.columns])
    beta = sm.OLS(dd.d10, sm.add_constant(dd[X.columns])).fit()
    rows.append(dict(era=nm, n=len(dd), R2=round(tot, 2), **{k: round(v, 3) for k, v in sh.items()}))
    signs.append(dict(era=nm, **{k: f"{beta.params[k]:+.2f} (t {beta.tvalues[k]:.1f})" for k in X.columns}))
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 20)
print('R² share by driver (LMG), weekly change of the 10y'); print(pd.DataFrame(rows).to_string(index=False))
print('\nMultivariate betas (bp of 10y per unit: bp, %, VIX point)'); print(pd.DataFrame(signs).to_string(index=False))
# expectations vs term premium: share of 10y weekly variance from each piece
E = (W.y10 - W.tp).diff() * 100; T = W.tp.diff() * 100
for nm, a, b in eras:
    z = pd.concat([Y, E, T], axis=1, keys=['d10', 'exp', 'tp']).dropna(); z = z.iloc[-52:] if a is None else z.loc[a:b]
    c = z.cov(); print(f"{nm}: variance share expectations {c.loc['exp','d10']/c.loc['d10','d10']:.2f} · term premium {c.loc['tp','d10']/c.loc['d10','d10']:.2f}")
W.to_pickle('/tmp/opt/drivers_W.pkl')
