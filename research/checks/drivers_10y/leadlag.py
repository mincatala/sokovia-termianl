"""Do the drivers move first? Weekly: driver change in week t vs the 10y in week t+1 (and the 10y's own lag).
Daily: same-day close times differ (euro AAA at the European close, FRED CMT at ~15:30 New York), so a daily lead from
the US to Europe is mechanical; reported to show it, not to trade it. Research sample to 2025."""
import numpy as np, pandas as pd, statsmodels.api as sm
W = pd.read_pickle('/tmp/opt/drivers_W.pkl').loc[:'2025-12-24']
dX = pd.DataFrame({'Fed path (2y)': W.y2.diff() * 100, 'Oil': np.log(W.wti.where(W.wti > 0)).diff() * 100, 'S&P 500': np.log(W.spx).diff() * 100,
                   'Copper': np.log(W.cu).diff() * 100, 'Bund 10y': W.bund.diff() * 100, 'Dollar': np.log(W.usd).diff() * 100, 'VIX': W.vix.diff(),
                   '10y itself': W.y10.diff() * 100})
d10 = W.y10.diff() * 100
rows = []
for c in dX:
    for per, sl in [('2004-14', slice('2004', '2014')), ('2015-25', slice('2015', '2025'))]:
        dd = pd.concat([d10.shift(-1).rename('f'), dX[c].rename('x')], axis=1).loc[sl].dropna()
        m = sm.OLS(dd.f, sm.add_constant(dd.x)).fit(cov_type='HAC', cov_kwds={'maxlags': 2})
        rows.append(dict(driver=c, per=per, slope=round(m.params['x'], 3), t=round(m.tvalues['x'], 2)))
print(pd.DataFrame(rows).pivot(index='driver', columns='per', values=['slope', 't']).to_string())
