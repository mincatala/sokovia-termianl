"""Does the 10y come back when it strays from its drivers? Research sample to 23 Dec 2025 (2026 is the holdout).
FV1 level model: rolling 156-week OLS of the 10y on 2y, euro AAA 10y, log dollar, log WTI (parameters known at t);
    residual z vs the next 4 / 8 / 13 weeks' change in the 10y.
FV2 change model: rolling 156-week OLS of weekly changes on the 7 drivers; the 4-week sum of residuals (the part of the
    10y's move its drivers did not explain) vs the next 4 / 8 weeks.
Halves 2008-2016 and 2017-2025; Newey-West t; half-life of the level residual."""
import numpy as np, pandas as pd, statsmodels.api as sm
W = pd.read_pickle('/tmp/opt/drivers_W.pkl').loc[:'2025-12-24']
def roll_fit(y, X, w=156):
    out = pd.Series(np.nan, index=y.index); Xv, yv = sm.add_constant(X).values, y.values
    for i in range(w, len(y)):
        a, b = Xv[i - w + 1:i + 1], yv[i - w + 1:i + 1]; m = ~np.isnan(a).any(1) & ~np.isnan(b)
        if m.sum() > 100:
            beta = np.linalg.lstsq(a[m], b[m], rcond=None)[0]
            if not np.isnan(Xv[i]).any(): out.iloc[i] = yv[i] - Xv[i] @ beta
    return out
L = pd.DataFrame({'y2': W.y2, 'bund': W.bund, 'usd': np.log(W.usd), 'wti': np.log(W.wti.where(W.wti > 0))})
res1 = roll_fit(W.y10, L) * 100                                   # bp
z1 = (res1 - res1.rolling(52).mean()) / res1.rolling(52).std()
dX = pd.DataFrame({'y2': W.y2.diff() * 100, 'oil': np.log(W.wti.where(W.wti > 0)).diff() * 100, 'spx': np.log(W.spx).diff() * 100,
                   'cu': np.log(W.cu).diff() * 100, 'bund': W.bund.diff() * 100, 'usd': np.log(W.usd).diff() * 100, 'vix': W.vix.diff()})
d10 = W.y10.diff() * 100
res2 = roll_fit(d10, dX); c4 = res2.rolling(4).sum()
rows = []
for nm, s in [('FV1 level residual (bp)', res1), ('FV1 level residual z', z1), ('FV2 4-week unexplained move (bp)', c4)]:
    for h in (4, 8, 13):
        fwd = (W.y10.shift(-h) - W.y10) * 100
        for per, sl in [('2008-16', slice('2008', '2016')), ('2017-25', slice('2017', '2025'))]:
            dd = pd.concat([fwd.rename('f'), s.rename('x')], axis=1).loc[sl].dropna()
            m = sm.OLS(dd.f, sm.add_constant(dd.x)).fit(cov_type='HAC', cov_kwds={'maxlags': h + 2})
            rows.append(dict(signal=nm, h=h, per=per, n=len(dd), slope=round(m.params['x'], 3), t=round(m.tvalues['x'], 2), R2=round(m.rsquared, 3)))
print(pd.DataFrame(rows).pivot_table(index=['signal', 'h'], columns='per', values=['slope', 't', 'R2'], aggfunc='first').to_string())
r = res1.dropna(); ar = sm.OLS(r.iloc[1:].values, sm.add_constant(r.iloc[:-1].values)).fit().params[1]
print(f"\nlevel residual: sd {r.std():.1f} bp, AR(1) weekly {ar:.3f}, half-life {np.log(0.5)/np.log(ar):.1f} weeks")
print(f"change-model residual: weekly sd {res2.std():.1f} bp vs 10y weekly sd {d10.std():.1f} bp")
pd.to_pickle({'res1': res1, 'z1': z1, 'res2': res2}, '/tmp/opt/drivers_fv.pkl')
