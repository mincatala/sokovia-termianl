"""Driver model per ETF and the reversion of its deviation (owner's idea: model -> wait for the deviation -> close it).
Each ETF's daily return on theory-chosen drivers, betas on a rolling 252-day window known at the close of t:
  SVXY (scaled to -0.5x before Mar 2018): SPY, SPY^2 (convexity), yesterday's VIX curve log(VIX3M/VIX) (carry)
  KWEB: FXI (China large caps, US hours), QQQ (US tech)
  sectors and themes: SPY, IWM-SPY (size), IEF (rates), USO (oil), UUP (dollar), GLD (gold)
The hedged return h_t = r_t - b'f_t is what a long-ETF/short-drivers book earns. Reversion tests, 2026 left out:
  cc1  residual e_t vs h_{t+1} close-to-close (needs the close of t before it is known: not tradable, reference only)
  ses1 e_t vs the hedged session return open t+1 -> close t+1 (tradable at the opening auction)
  skip5 the 5-day residual sum E5_t vs the hedged return from close t+1 to close t+6 (tradable, one day late)
  m3_1m the 60-day residual sum vs the next 20 days' hedged return from close t+1 (slow deviation from the model)
Discovery to 2015, confirmation 2016-2025. Newey-West t."""
import json, glob, os, numpy as np, pandas as pd, statsmodels.api as sm
END, MID = '2025-12-23', '2015-12-31'
H = '/mnt/project-files/research-hist/'
def from_parquet(f):
    d = pd.read_parquet(H + f); d['d'] = pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize()
    d = d.drop_duplicates(['sym', 'd'], keep='last')
    return {s: g.set_index('d').sort_index()[['o', 'c', 'ac']] for s, g in d.groupby('sym')}
P = from_parquet('yahoo_daily.parquet'); P.update({k: v for k, v in from_parquet('yahoo_vol.parquet').items() if k not in P})
for f in glob.glob('/tmp/opt/etf/*.json'):
    r = json.load(open(f))['chart']['result'][0]
    q = pd.DataFrame({'o': r['indicators']['quote'][0]['open'], 'c': r['indicators']['quote'][0]['close'],
                      'ac': r['indicators']['adjclose'][0]['adjclose']}, index=pd.to_datetime(r['timestamp'], unit='s').normalize())
    P[os.path.basename(f)[:-5]] = q[~q.index.duplicated(keep='last')].dropna()
cal = P['SPY'].loc[:END].index
AC = pd.DataFrame({s: q.ac.reindex(cal) for s, q in P.items()})
OA = pd.DataFrame({s: (q.o * q.ac / q.c).reindex(cal) for s, q in P.items()})
R = np.log(AC / AC.shift())
SES = np.log(AC / OA)
R['SVXY'] = R['SVXY'] * np.where(cal < pd.Timestamp('2018-02-28'), 0.5, 1.0); SES['SVXY'] = SES['SVXY'] * np.where(cal < pd.Timestamp('2018-02-28'), 0.5, 1.0)
macro = pd.DataFrame({'SPY': R.SPY, 'SIZE': R.IWM - R.SPY, 'IEF': R.IEF, 'USO': R.USO, 'UUP': R.UUP, 'GLD': R.GLD})
macro_s = pd.DataFrame({'SPY': SES.SPY, 'SIZE': SES.IWM - SES.SPY, 'IEF': SES.IEF, 'USO': SES.USO, 'UUP': SES.UUP, 'GLD': SES.GLD})
curve = np.log(AC['^VIX3M'] / AC['^VIX']).shift(1)
SPEC = {'SVXY': (pd.DataFrame({'SPY': R.SPY, 'SPY2': R.SPY ** 2 * 100, 'carry': curve}), pd.DataFrame({'SPY': SES.SPY, 'SPY2': SES.SPY ** 2 * 100, 'carry': curve})),
        'KWEB': (pd.DataFrame({'FXI': R.FXI, 'QQQ': R.QQQ}), pd.DataFrame({'FXI': SES.FXI, 'QQQ': SES.QQQ}))}
for s in ['XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLB', 'XLU', 'IYR', 'SMH', 'IBB', 'XBI', 'GDX', 'XOP', 'ITB', 'KRE', 'KBE', 'XRT', 'XME', 'TAN', 'URA', 'ARKK', 'FXI']:
    SPEC[s] = (macro, macro_s)
def roll_beta(y, X, w=252):
    B = np.full((len(y), X.shape[1] + 1), np.nan); A = np.c_[np.ones(len(y)), X.values]; yv = y.values
    for i in range(w, len(y)):
        a, b = A[i - w + 1:i + 1], yv[i - w + 1:i + 1]; m = ~np.isnan(a).any(1) & ~np.isnan(b)
        if m.sum() > 180: B[i] = np.linalg.lstsq(a[m], b[m], rcond=None)[0]
    return pd.DataFrame(B, index=y.index, columns=['a'] + list(X.columns))
def nw(y, x, lags):
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 150: return np.nan, np.nan, 0
    m = sm.OLS(d.iloc[:, 0], sm.add_constant(d.iloc[:, 1])).fit(cov_type='HAC', cov_kwds={'maxlags': lags})
    return m.params.iloc[1], m.tvalues.iloc[1], len(d)
rows = []
for s, (X, Xs) in SPEC.items():
    y = R[s]; B = roll_beta(y, X)
    bt = B[X.columns]
    e = y - B.a - (bt * X).sum(1, min_count=X.shape[1])                         # residual at t with betas known at t
    h_next = y.shift(-1) - (bt * X.shift(-1)).sum(1, min_count=X.shape[1])       # hedged next-day return, today's betas
    ses_next = SES[s].shift(-1) - (bt * Xs.shift(-1)).sum(1, min_count=X.shape[1])
    hh = y - (bt.shift(1) * X).sum(1, min_count=X.shape[1])                      # hedged return each day with yesterday's betas
    E5 = e.rolling(5).sum(); f5 = hh.shift(-2).rolling(5).sum().shift(-4)       # close t+1 -> close t+6
    E60 = e.rolling(60).sum(); f20 = hh.shift(-2).rolling(20).sum().shift(-19)  # 3-month deviation -> next month, a day late
    for per, sl in [('to 2015', slice(None, MID)), ('2016-25', slice(MID, None))]:
        yy = pd.concat([y, X], axis=1).loc[sl].dropna()
        if len(yy) < 300: continue
        r2 = sm.OLS(yy.iloc[:, 0], sm.add_constant(yy.iloc[:, 1:])).fit().rsquared
        o = dict(etf=s, per=per, n=len(yy), R2=round(r2, 2), res_sd_bp=round(e.loc[sl].std() * 1e4, 1))
        for nm, Y, x, L in [('cc1', h_next, e, 2), ('ses1', ses_next, e, 2), ('skip5', f5, E5, 8), ('m3_1m', f20, E60, 25)]:
            b, t, n = nw(Y.loc[sl], x.loc[sl], L); o[nm + '_b'] = round(b, 3); o[nm + '_t'] = round(t, 1)
        rows.append(o)
T = pd.DataFrame(rows); pd.set_option('display.width', 250); pd.set_option('display.max_rows', 100)
print(T.to_string(index=False)); T.to_csv('/tmp/opt/etf_resid_scan.csv', index=False)
