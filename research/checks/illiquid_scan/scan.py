"""Calendar-pattern scan over less liquid assets (small countries, small caps, minor commodities), 2026 left out.
Each (asset, window): mean daily log return in the window minus other days, Welch t, first vs second half of the
series, Benjamini-Hochberg over all tests. Futures days with |r| > 5 robust sd are dropped (Yahoo roll jumps)."""
import json, glob, numpy as np, pandas as pd
from scipy import stats
END = '2025-12-23'
def yh(path):
    d = json.load(open(path))['chart']['result'][0]
    s = pd.Series(d['indicators']['adjclose'][0]['adjclose'], index=pd.to_datetime(d['timestamp'], unit='s').normalize()).dropna()
    return s[~s.index.duplicated(keep='last')]
S = {f.split('/')[-1][:-5]: yh(f) for f in glob.glob('/tmp/opt/illq/*.json') if 'CC=F' not in f and 'FM.json' not in f}
d = pd.read_parquet('/mnt/project-files/research-hist/yahoo_daily.parquet'); d['d'] = pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize()
for s in ['EWA','EWC','EWD','EWG','EWH','EWI','EWJ','EWL','EWN','EWP','EWQ','EWS','EWT','EWU','EWW','EWY','EWZ','IWM','EEM','SLV','USO','DBC','SPY']:
    x = d[d.sym == s].set_index('d').ac.sort_index(); S[s] = x[~x.index.duplicated(keep='last')]
cal = S['SPY'].loc[:END].index
FUT = [k for k in S if k.endswith('=F')]
def windows(ix):
    ym = ix.to_period('M'); k = pd.Series(np.arange(len(ix)), index=ix)
    fe = k.groupby(ym).transform('count').values - k.groupby(ym).cumcount().values   # 1 = last day
    fs = k.groupby(ym).cumcount().values + 1                                        # 1 = first day
    W = {}
    W['TOM (último día + 3 primeros)'] = (fe == 1) | (fs <= 3)
    W['Últimos 3 días del mes'] = fe <= 3
    W['Primeros 3 días del mes'] = fs <= 3
    nxt = pd.Series(ix).shift(-1); gap = ((nxt - pd.Series(ix)).dt.days.values)
    wd = ix.dayofweek.values
    W['Víspera de festivo EE. UU.'] = ((gap == 2) & (wd < 4)) | ((gap == 4) & (wd == 4)) | ((gap >= 3) & (wd < 4) & (gap != 3))
    W['Lunes'] = wd == 0; W['Viernes'] = wd == 4
    third_fri = pd.Series(ix).apply(lambda t: t + pd.offsets.WeekOfMonth(week=2, weekday=4) - pd.offsets.WeekOfMonth(week=2, weekday=4) if False else None)
    fri3 = pd.DatetimeIndex([pd.Timestamp(t.year, t.month, 1) + pd.offsets.WeekOfMonth(week=2, weekday=4) for t in ix])
    W['Semana de vencimiento (3.er viernes)'] = (fri3 - ix).days.isin(range(0, 5))
    jan = (ix.month == 1); W['Primeros 5 días de enero'] = jan & (fs <= 5)
    W['Últimos 10 días de diciembre'] = (ix.month == 12) & (fe <= 10)
    W['Fin de trimestre (últimos 3)'] = ix.month.isin([3, 6, 9, 12]) & (fe <= 3)
    for m, n in enumerate(['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'], 1): W[f'Mes: {n}'] = ix.month == m
    return {k: pd.Series(np.asarray(v, bool), index=ix) for k, v in W.items()}
WIN = windows(cal)
rows = []
for a, px in S.items():
    if a == 'SPY': continue
    px = px.loc[:END]; px = px[px.index.isin(cal)]
    r = np.log(px).diff().dropna()
    if a in FUT:
        z = r / (r.abs().rolling(60, min_periods=20).median() * 1.4826)
        r = r[(z.abs() <= 5) | z.isna()]
    mid = r.index[len(r) // 2]
    for w, m in WIN.items():
        mm = m.reindex(r.index).fillna(False)
        def tt(x, mk):
            i, o = x[mk], x[~mk]
            if len(i) < 20: return np.nan, np.nan
            t, p = stats.ttest_ind(i, o, equal_var=False); return (i.mean() - o.mean()) * 1e4, t
        dall, tall = tt(r, mm); d1, t1 = tt(r.loc[:mid], mm.loc[:mid]); d2, t2 = tt(r.loc[mid:], mm.loc[mid:])
        p = 2 * stats.t.sf(abs(tall), df=200) if tall == tall else np.nan
        rows.append(dict(activo=a, ventana=w, desde=r.index[0].year, mitad=mid.year, bp=dall, t=tall, p=p, bp1=d1, t1=t1, bp2=d2, t2=t2))
R = pd.DataFrame(rows).dropna(subset=['p'])
R = R.sort_values('p'); n = len(R); R['q'] = (R.p * n / np.arange(1, n + 1))[::-1].cummin()[::-1].clip(upper=1)
R['sobrevive'] = (R.q < 0.10) & (np.sign(R.bp1) == np.sign(R.bp2)) & (R.t1.abs() > 1.5) & (R.t2.abs() > 1.5)
R.to_csv('/tmp/opt/illq/scan.csv', index=False)
print('tests', n, 'assets', R.activo.nunique(), 'q<0.10:', int((R.q < .10).sum()), 'survive:', int(R.sobrevive.sum()))
pd.set_option('display.width', 220)
print(R[R.sobrevive].round(2).to_string(index=False))
print('\nTop 25 by p (all):'); print(R.head(25).round(2).to_string(index=False))
