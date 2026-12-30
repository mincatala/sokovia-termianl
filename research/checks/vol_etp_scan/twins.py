"""Twin VIX ETPs on the same S&P VIX short-term futures index: their daily returns differ only by leverage, fees and
closing-price premium. Does the gap e_t = r_A - L_t r_B reverse the next day (ETF mispricing, Petajisto 2017)?
Leverage history: UVXY 2x and SVXY -1x until 27 Feb 2018, then 1.5x and -0.5x; VIXY and VXX 1x; SVIX -1x."""
import numpy as np, pandas as pd, statsmodels.api as sm
END, MID, CH = '2025-12-23', '2018-12-31', pd.Timestamp('2018-02-28')
H = '/mnt/project-files/research-hist/'
d = pd.concat([pd.read_parquet(H + 'yahoo_vix_etp.parquet'), pd.read_parquet(H + 'yahoo_vol.parquet')])
d['d'] = pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize(); d = d.drop_duplicates(['sym', 'd'], keep='last')
C = d.pivot(index='d', columns='sym', values='ac').loc[:END]; O = d.pivot(index='d', columns='sym', values='o').loc[:END]
Cr = d.pivot(index='d', columns='sym', values='c').loc[:END]
r = np.log(C / C.shift())                       # adjusted close to close (splits)
lev = lambda s: pd.Series(np.where(C.index < CH, {'UVXY': 2.0, 'SVXY': -1.0}.get(s, 1.0), {'UVXY': 1.5, 'SVXY': -0.5}.get(s, 1.0)), index=C.index)
L = {'VIXY': lev('VIXY'), 'VXX': lev('VXX'), 'UVXY': lev('UVXY'), 'SVXY': lev('SVXY'), 'SVIX': pd.Series(-1.0, index=C.index)}
simple = np.exp(r) - 1
rows = []
for a, b in [('VIXY', 'VXX'), ('UVXY', 'VIXY'), ('SVXY', 'VIXY'), ('SVIX', 'SVXY'), ('UVXY', 'VXX'), ('SVXY', 'VXX')]:
    k = L[a] / L[b]
    e = (simple[a] - k * simple[b]).where(lambda x: x.abs() < 0.2)     # simple returns: daily-reset leverage is in simple terms
    e = e.where((C.index != CH))                                       # leverage change day out
    for per, sl in [('2011-18', slice(None, MID)), ('2019-25', slice(MID, None))]:
        x = pd.concat([e.shift(-1).rename('y'), e.rename('e')], axis=1).loc[sl].dropna()
        if len(x) < 200: continue
        m = sm.OLS(x.y, sm.add_constant(x.e)).fit(cov_type='HAC', cov_kwds={'maxlags': 2})
        z = x.e / x.e.rolling(60, min_periods=20).std()
        sgn = -np.sign(x.e).where(z.abs() > 1.5)
        g = (sgn * x.y).dropna() * 1e4
        rows.append(dict(pair=f'{a}-{k.iloc[-1]:g}x{b}', per=per, n=len(x), sd_bp=x.e.std() * 1e4, mad_bp=x.e.abs().median() * 1e4,
                         b=m.params['e'], t=m.tvalues['e'], trades=len(g), gross_bp=g.mean(), t_rule=g.mean() / g.std() * np.sqrt(len(g))))
pd.set_option('display.width', 200); print(pd.DataFrame(rows).round(2).to_string(index=False))

# Tradable timing: the signal e_t is known only after the close of t. Where does the reversal happen?
#   gap: close t -> open t+1 (not tradable after the signal) · ses: open t+1 -> close t+1 (opening auction entry)
#   skip: close t+1 -> close t+2 (closing auction entry a day late)
Oa = O * (C / Cr)                                   # opens in the adjusted units of the adjusted close
rows = []
for a, b in [('UVXY', 'VIXY'), ('SVXY', 'VIXY'), ('SVIX', 'SVXY'), ('VIXY', 'VXX'), ('UVXY', 'VXX'), ('SVXY', 'VXX')]:
    k = L[a] / L[b]
    e = (simple[a] - k * simple[b]).where(lambda x: x.abs() < 0.2).where(C.index != CH)
    gA, gB = Oa[a] / C[a].shift() - 1, Oa[b] / C[b].shift() - 1
    sA, sB = C[a] / Oa[a] - 1, C[b] / Oa[b] - 1
    legs = {'gap': (gA - k * gB), 'ses': (sA - k * sB), 'skip': e.shift(-1)}
    for per, sl in [('2011-18', slice(None, MID)), ('2019-25', slice(MID, None))]:
        z = e / e.rolling(60, min_periods=20).std()
        sgn = -np.sign(e).where(z.abs() > 1.5)
        o = dict(pair=f'{a}/{b}', per=per)
        for nm, Y in legs.items():
            Yn = Y.shift(-1) if nm != 'skip' else Y.shift(-1)
            g = (sgn * Yn.where(Yn.abs() < 0.2)).loc[sl].dropna() * 1e4
            if len(g) < 15: continue
            o[nm + '_bp'] = round(g.mean(), 1); o[nm + '_t'] = round(g.mean() / g.std() * np.sqrt(len(g)), 1); o['n'] = len(g)
        rows.append(o)
print(pd.DataFrame(rows).to_string(index=False))
