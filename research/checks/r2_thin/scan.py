"""Factor (R²) scan of thin futures where size keeps institutions out: oats, rough rice, feeder cattle,
Class III milk, orange juice (lean hogs and KC wheat as medium-liquidity controls). 2026 left out (holdout).

For each asset, factors are fixed by theory before looking (substitutes, input costs, the same complex):
  T1 contemporaneous R² of the daily return on the factors (how much of the asset is explained at all);
  T2 slow diffusion: does today's factor-implied move b'f_t predict the asset's next return (Hou-Moskowitz delay)?
  T3 price pressure: does today's residual e_t = r_t - b'f_t reverse (Grossman-Miller liquidity provision)?
  T4 anchor: does the 250-day z of the level residual (log asset on log factors) predict the next 20 days?
Horizon h1 = next day (contaminated by stale closes), h2 = the day after (tradable at closes), h5 = days 2-6.
b is a rolling 250-day OLS known at t. Discovery 2001-2012, confirmation 2013-2025. Newey-West t-stats."""
import json, numpy as np, pandas as pd, statsmodels.api as sm
END, MID = '2025-12-23', '2012-12-31'
D = '/tmp/opt/r2/'
def yh(sym):
    r = json.load(open(f'{D}{sym}.json'))['chart']['result'][0]
    s = pd.Series(r['indicators']['quote'][0]['close'], index=pd.to_datetime(r['timestamp'], unit='s').normalize())
    s = s[s.index.dayofweek < 5].dropna(); s = s[s > 0]
    return s[~s.index.duplicated(keep='last')].loc[:END]
SPEC = {  # asset: (factors, theory)
    'ZO=F': (['ZC=F', 'ZW=F', 'ZS=F'], 'oats: feed substitute for corn, food grain like wheat'),
    'ZR=F': (['ZC=F', 'ZW=F', 'ZS=F'], 'rough rice: grain complex'),
    'GF=F': (['LE=F', 'ZC=F'], 'feeder cattle = fed cattle value - feed cost'),
    'DC=F': (['ZC=F', 'ZM=F', 'LE=F'], 'Class III milk: feed costs, cull-cow beef'),
    'OJ=F': (['SB=F', 'KC=F', 'BRL=X'], 'orange juice: Brazil softs complex'),
    'HE=F': (['ZC=F', 'ZM=F', 'LE=F'], 'lean hogs (control, medium liquidity)'),
    'KE=F': (['ZW=F', 'ZC=F'], 'KC wheat (control, medium liquidity)'),
}
def rets(px):
    r = np.log(px).diff()
    z = r / (r.abs().rolling(60, min_periods=20).median() * 1.4826)
    return r.where((z.abs() <= 5) | z.isna())          # Yahoo roll jumps and bad prints out
def roll_beta(y, X, w=250):
    B = pd.DataFrame(index=y.index, columns=X.columns, dtype=float)
    yv, Xv = y.values, X.values
    for i in range(w, len(y)):
        a, b = Xv[i - w + 1:i + 1], yv[i - w + 1:i + 1]
        m = ~np.isnan(a).any(1) & ~np.isnan(b)
        if m.sum() > 150: B.iloc[i] = np.linalg.lstsq(np.c_[np.ones(m.sum()), a[m]], b[m], rcond=None)[0][1:]
    return B
def nw(y, X, lags):
    d = pd.concat([y, X], axis=1).dropna()
    if len(d) < 200: return None
    return sm.OLS(d.iloc[:, 0], sm.add_constant(d.iloc[:, 1:])).fit(cov_type='HAC', cov_kwds={'maxlags': lags})
def oos_r2(y, X, split):
    d = pd.concat([y, X], axis=1).dropna(); tr, te = d.loc[:split], d.loc[split:]
    m = sm.OLS(tr.iloc[:, 0], sm.add_constant(tr.iloc[:, 1:])).fit()
    p = m.predict(sm.add_constant(te.iloc[:, 1:], has_constant='add'))
    return 1 - ((te.iloc[:, 0] - p) ** 2).sum() / ((te.iloc[:, 0] - tr.iloc[:, 0].mean()) ** 2).sum()
rows = []
for a, (fs, th) in SPEC.items():
    P = pd.concat({k: yh(k) for k in [a] + fs}, axis=1).dropna()
    R = P.apply(rets)
    y, X = R[a], R[fs]
    B = roll_beta(y, X).shift(0)                       # beta from data up to t (inclusive): known at the close of t
    fit = (B * X).sum(1, min_count=len(fs)); e = y - fit
    E5 = e.rolling(5).sum()
    L = np.log(P); Bl = roll_beta(L[a], L[fs]); lev = L[a] - (Bl * L[fs]).sum(1, min_count=len(fs))
    zl = (lev - lev.rolling(250).mean()) / lev.rolling(250).std()
    fwd = {'h1': y.shift(-1), 'h2': y.shift(-2), 'h5': y.shift(-2).rolling(5).sum().shift(-4), 'h20': y.shift(-2).rolling(20).sum().shift(-19)}
    for per, sl in [('disc', slice(None, MID)), ('conf', slice(MID, None))]:
        d = pd.concat([y, X], axis=1).loc[sl].dropna()
        r2c = sm.OLS(d.iloc[:, 0], sm.add_constant(d.iloc[:, 1:])).fit().rsquared
        out = dict(asset=a, per=per, n=len(d), R2_contemp=r2c, theory=th)
        for h, Y in fwd.items():
            if h == 'h20': continue
            sig = pd.DataFrame({'e': e if h != 'h5' else E5, 'fit': fit if h != 'h5' else fit.rolling(5).sum()})
            m = nw(Y.loc[sl], sig.loc[sl], 1 if h != 'h5' else 6)
            if m is None: continue
            for k in ['e', 'fit']:
                out[f'{h}_{k}_b'] = m.params[k]; out[f'{h}_{k}_t'] = m.tvalues[k]
        m = nw(fwd['h20'].loc[sl], zl.loc[sl].rename('z'), 25)
        if m is not None: out['h20_z_b'] = m.params['z'] * 1e4; out['h20_z_t'] = m.tvalues['z']
        rows.append(out)
    for h in ['h1', 'h2']:
        sig = pd.DataFrame({'e': e, 'fit': fit})
        rows[-1][f'{h}_oosR2'] = oos_r2(fwd[h], sig, MID)
    rows[-1]['vol_ann'] = y.std() * np.sqrt(252); rows[-1]['res_sd_bp'] = e.std() * 1e4
T = pd.DataFrame(rows)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
cols = ['asset', 'per', 'n', 'R2_contemp', 'h1_fit_t', 'h1_e_t', 'h2_fit_t', 'h2_e_t', 'h5_fit_t', 'h5_e_t', 'h20_z_b', 'h20_z_t', 'h1_oosR2', 'h2_oosR2', 'res_sd_bp']
print(T[cols].round(3).to_string(index=False))
T.to_csv('/tmp/opt/r2/scan.csv', index=False)

# T5 where does the next-day move happen: overnight gap (close t -> open t+1, not tradable after the signal)
# or the session (open t+1 -> close t+1, tradable at the open)? Days with high == low (no real trading) left out.
def yq(sym):
    r = json.load(open(f'{D}{sym}.json'))['chart']['result'][0]
    q = pd.DataFrame(r['indicators']['quote'][0], index=pd.to_datetime(r['timestamp'], unit='s').normalize())
    q = q[q.index.dayofweek < 5].dropna(subset=['close', 'open']); q = q[(q.close > 0) & (q.open > 0)]
    return q[~q.index.duplicated(keep='last')].loc[:END]
rows5 = []
for a, (fs, th) in SPEC.items():
    P = pd.concat({k: yh(k) for k in [a] + fs}, axis=1).dropna(); R = P.apply(rets)
    y, X = R[a], R[fs]; B = roll_beta(y, X); fit = (B * X).sum(1, min_count=len(fs)); e = y - fit
    q = yq(a).reindex(P.index)
    gap = np.log(q.open / q.close.shift()); intra = np.log(q.close / q.open)
    ok = (q.high > q.low)
    gap = gap.where(ok & (gap.abs() < 0.05)); intra = intra.where(ok & (intra.abs() < 0.08))
    for per, sl in [('disc', slice(None, MID)), ('conf', slice(MID, None))]:
        o = dict(asset=a, per=per)
        for nm, Y in [('gap', gap.shift(-1)), ('intra', intra.shift(-1)), ('cc', y.shift(-1))]:
            m = nw(Y.loc[sl], pd.DataFrame({'e': e, 'fit': fit}).loc[sl], 1)
            if m is None: continue
            o[f'{nm}_e_b'] = m.params['e']; o[f'{nm}_e_t'] = m.tvalues['e']; o[f'{nm}_fit_t'] = m.tvalues['fit']
        rows5.append(o)
print(pd.DataFrame(rows5).round(3).to_string(index=False))
