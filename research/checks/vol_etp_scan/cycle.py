"""Expiry cycles and the turn of the month in VIX ETPs (VIXY long 1x; SVXY short, scaled to -1x before Mar 2018
by halving its return so both eras are -0.5x) and, for the long view, the VIX index itself since 1990 (not tradable).
Theory: dealers' option hedges dampen volatility into the monthly SPX expiry and release it after (pinning, vanna/charm);
the short-term VIX futures index rolls between VIX expiries; monthly money enters equities at the turn of the month.
Days relative to the event; mean daily log return in the window minus the rest; Welch t; 2011-18 vs 2019-25."""
import numpy as np, pandas as pd
from scipy import stats
END, MID = '2025-12-23', '2018-12-31'
H = '/mnt/project-files/research-hist/'
d = pd.concat([pd.read_parquet(H + 'yahoo_vix_etp.parquet'), pd.read_parquet(H + 'yahoo_vol.parquet')])
d['d'] = pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize(); d = d.drop_duplicates(['sym', 'd'], keep='last')
C = d.pivot(index='d', columns='sym', values='ac').loc[:END]
cal = C['SPY'].dropna().index
r = np.log(C / C.shift()).reindex(cal)
r['SVXYh'] = np.where(cal < pd.Timestamp('2018-02-28'), 0.5, 1.0) * r['SVXY']
r['VIXidx'] = np.log(C['^VIX']).diff().reindex(cal)
pos = pd.Series(np.arange(len(cal)), index=cal)
def third_fri(y, m):
    t = pd.Timestamp(y, m, 1) + pd.offsets.WeekOfMonth(week=2, weekday=4)
    while t not in pos.index and t > pd.Timestamp(y, m, 1): t -= pd.Timedelta(days=1)
    return t
months = pd.period_range(cal[0], cal[-1], freq='M')
opex = [third_fri(p.year, p.month) for p in months]
vixexp = []
for p in months:
    n = p + 1; t = third_fri(n.year, n.month) - pd.Timedelta(days=30)     # Wednesday 30 days before next month's SPX expiry
    while t not in pos.index and t > pd.Timestamp(p.year, p.month, 1): t -= pd.Timedelta(days=1)
    vixexp.append(t)
def rel(events):
    ev = pos.reindex([e for e in events if e in pos.index]).dropna().astype(int).values
    k = np.full(len(cal), 99)
    for i in range(len(cal)):
        j = ev - i; j = j[np.abs(j) <= 10]
        if len(j): k[i] = -j[np.argmin(np.abs(j))]       # 0 = event day, -1 = day before, +1 = day after
    return pd.Series(k, index=cal)
RO, RV = rel(opex), rel(vixexp)
ym = cal.to_period('M'); cnt = pos.groupby(ym).transform('count'); cum = pos.groupby(ym).cumcount()
fe = (cnt - cum).values; fs = cum.values + 1
W = {'SPX OpEx week before (days -4..0)': RO.between(-4, 0), 'SPX OpEx week after (+1..+5)': RO.between(1, 5),
     'VIX expiry: 3 days before (-3..-1)': RV.between(-3, -1), 'VIX expiry: day and 2 after (0..+2)': RV.between(0, 2),
     'Turn of month (last + first 3)': pd.Series((fe == 1) | (fs <= 3), index=cal), 'Last 3 days of month': pd.Series(fe <= 3, index=cal)}
rows = []
for w, m in W.items():
    for s in ['VIXY', 'SVXYh', 'VIXidx']:
        for per, sl in [('1990-2010', slice(None, '2010-12-31')), ('2011-18', slice('2011-01-01', MID)), ('2019-25', slice(MID, None))]:
            if s != 'VIXidx' and per == '1990-2010': continue
            x, mm = r[s].loc[sl].dropna(), m.reindex(r[s].loc[sl].dropna().index).astype(bool)
            i, o = x[mm], x[~mm]
            rows.append(dict(window=w, s=s, per=per, bp=(i.mean() - o.mean()) * 1e4, t=stats.ttest_ind(i, o, equal_var=False)[0], n=len(i)))
R = pd.DataFrame(rows)
print(R.pivot_table(index=['window', 's'], columns='per', values=['bp', 't'], aggfunc='first').round(1).to_string())
