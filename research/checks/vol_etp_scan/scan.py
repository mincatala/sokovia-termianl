"""Simple structural scan of VIX ETPs (where institutions rarely go: retail-held, mandate-excluded products), 2026 left out.
Q1 overnight gap vs session: retail trades at the open (Barber-Odean attention; Lou-Polk-Skouras tug of war).
Q2 the morning after a scare (VIX up > 1 / 2 sigma): attention buying of long-vol at the open, then the session.
Q3 weekends and holidays: VX futures roll down in calendar time, ETP holders are paid for days the market is shut?
Q4 expensive convexity: VVIX high vs its year predicts poor long-vol returns over the next 5 days?
Discovery 2011-2018, confirmation 2019-2025. Means in bp per day, Welch / Newey-West t."""
import numpy as np, pandas as pd, statsmodels.api as sm
from scipy import stats
END, MID = '2025-12-23', '2018-12-31'
H = '/mnt/project-files/research-hist/'
d = pd.concat([pd.read_parquet(H + 'yahoo_vix_etp.parquet'), pd.read_parquet(H + 'yahoo_vol.parquet')])
d['d'] = pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize()
d = d.drop_duplicates(['sym', 'd'], keep='last')
px = {s: g.set_index('d').sort_index().loc[:END] for s, g in d.groupby('sym')}
vix = np.log(px['^VIX'].c).diff()
sig = vix.rolling(60).std()
vvz = (px['^VVIX'].c - px['^VVIX'].c.rolling(252).mean()) / px['^VVIX'].c.rolling(252).std()
cal = px['SPY'].index
nxt = pd.Series(cal[1:].tolist() + [pd.NaT], index=cal); prv = pd.Series([pd.NaT] + cal[:-1].tolist(), index=cal)
gap_after = (nxt - pd.Series(cal, index=cal)).dt.days; gap_before = (pd.Series(cal, index=cal) - prv).dt.days
pre_hol = ((gap_after > 1) & (cal.dayofweek < 4)) | ((gap_after > 3) & (cal.dayofweek == 4))
post_hol = ((gap_before > 1) & (cal.dayofweek > 0)) | ((gap_before > 3) & (cal.dayofweek == 0))
monday = pd.Series(cal.dayofweek == 0, index=cal)
def legs(s):
    q = px[s]; c, o = q.c, q.o
    return pd.DataFrame({'cc': np.log(c / c.shift()), 'gap': np.log(o / c.shift()), 'ses': np.log(c / o)})
def tt(x, m):
    i, o = x[m].dropna(), x[~m].dropna()
    if len(i) < 15: return (np.nan, np.nan, len(i))
    return ((i.mean() - o.mean()) * 1e4, stats.ttest_ind(i, o, equal_var=False)[0], len(i))
def mean_t(x):
    x = x.dropna(); return (x.mean() * 1e4, x.mean() / x.std() * np.sqrt(len(x)), len(x))
rows = []
for s in ['VIXY', 'SVXY', 'UVXY']:
    L = legs(s)
    for per, sl in [('2011-18', slice(None, MID)), ('2019-25', slice(MID, None))]:
        X = L.loc[sl]
        for leg in ['gap', 'ses']:
            rows.append(dict(q='Q1 mean', etp=s, per=per, leg=leg, what='all days', **dict(zip(['bp', 't', 'n'], mean_t(X[leg])))))
        for k in (1, 2):
            m = (vix > k * sig).shift(1).reindex(X.index).fillna(False).astype(bool)
            for leg in ['gap', 'ses']:
                rows.append(dict(q='Q2 after scare', etp=s, per=per, leg=leg, what=f'VIX up > {k} sd yesterday (diff vs rest)', **dict(zip(['bp', 't', 'n'], tt(X[leg], m)))))
            m = (vix < -k * sig).shift(1).reindex(X.index).fillna(False).astype(bool)
            rows.append(dict(q='Q2 after calm', etp=s, per=per, leg='ses', what=f'VIX down > {k} sd yesterday', **dict(zip(['bp', 't', 'n'], tt(X['ses'], m)))))
        for nm, m in [('Monday (weekend)', monday), ('day after holiday', post_hol), ('day before holiday', pre_hol)]:
            mm = m.reindex(X.index).fillna(False).astype(bool)
            rows.append(dict(q='Q3 calendar', etp=s, per=per, leg='cc', what=nm, **dict(zip(['bp', 't', 'n'], tt(X['cc'], mm)))))
        f5 = L.cc.shift(-1).rolling(5).sum().shift(-4)
        dd = pd.concat([f5.rename('y'), vvz.rename('z')], axis=1).loc[sl].dropna()
        m = sm.OLS(dd.y, sm.add_constant(dd.z)).fit(cov_type='HAC', cov_kwds={'maxlags': 5})
        rows.append(dict(q='Q4 VVIX z', etp=s, per=per, leg='next 5d', what='slope bp per 1 z', bp=m.params['z'] * 1e4, t=m.tvalues['z'], n=len(dd)))
R = pd.DataFrame(rows)
pd.set_option('display.width', 220); pd.set_option('display.max_rows', 200)
W = R.pivot_table(index=['q', 'what', 'etp', 'leg'], columns='per', values=['bp', 't'], aggfunc='first').round(1)
print(W.to_string())
R.to_csv('/tmp/opt/vol_etp_scan.csv', index=False)
