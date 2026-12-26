"""Intraday residual reversion of ETFs against their drivers (5-minute bars, regular hours, New York time).
Drivers: SPY, IWM-SPY (size), TLT, USO, GLD. Betas: OLS on the previous 20 trading days' 5-minute returns (known before
the day). Residual e = r - b'f, no intercept. Signal: residual sum over the last L bars, in units of its own sd
(prior 20 days) x sqrt(L). Trade: against the sign when |z| > k, entered at the close of the NEXT bar (one bar skipped,
so the bid-ask bounce of the signal bar is not captured), held H bars, hedged with the same betas; must end by 16:00.
Mean hedged return per trade in bp; t across days (daily mean P&L, Newey-West lag 5). 2026 left out.
Usage (in ~/bars after build.py): python3 intraday.py XLE XLF XLK ARKK VIXY"""
import numpy as np, pandas as pd, os, sys
B = os.path.expanduser('~/bars/')
syms = ['SPY', 'IWM', 'TLT', 'USO', 'GLD', 'XLE', 'XLF', 'XLK', 'ARKK', 'VIXY']
P = pd.concat([pd.read_pickle(B + s + '.pkl') for s in syms], axis=1).loc[:'2025-12-31']
P['d'] = P.index.normalize(); P['bar'] = P.index.strftime('%H:%M')
bars = [t.strftime('%H:%M') for t in pd.date_range('2010-01-01 09:35', '2010-01-01 16:00', freq='5min')]
def grid(s):
    g = P.pivot_table(index='d', columns='bar', values=s, aggfunc='last').reindex(columns=bars)
    return np.log(g).diff(axis=1)                  # within-day returns; first bar NaN (no overnight)
R = {s: grid(s) for s in syms}
days = R['SPY'].index
F = np.stack([R['SPY'].values, (R['IWM'] - R['SPY']).values, R['TLT'].reindex(days).values, R['USO'].reindex(days).values, R['GLD'].reindex(days).values], -1)  # days x 78 x 5
def nw_t(x, lags=5):
    x = pd.Series(x).dropna(); n = len(x); m = x.mean(); u = x - m
    v = (u ** 2).sum() / n + 2 * sum((1 - l / (lags + 1)) * (u[l:].values * u[:-l].values).sum() / n for l in range(1, lags + 1))
    return m / np.sqrt(v / n), n
out = []
for tgt in sys.argv[1:]:
    Y = R[tgt].reindex(days).values
    nd = len(days); beta = np.full((nd, 5), np.nan); sde = np.full(nd, np.nan)
    for i in range(20, nd):
        y, X = Y[i - 20:i, 1:].ravel(), F[i - 20:i, 1:, :].reshape(-1, 5)
        m = ~np.isnan(y) & ~np.isnan(X).any(1)
        if m.sum() < 800: continue
        b = np.linalg.lstsq(X[m], y[m], rcond=None)[0]; beta[i] = b; sde[i] = np.std(y[m] - X[m] @ b)
    E = Y - np.einsum('dbk,dk->db', F, beta)          # residual per bar
    for L in (6, 12):
        S = pd.DataFrame(E).T.rolling(L, min_periods=L).sum().T.values        # residual sum over the last L bars (within day)
        Z = S / (sde[:, None] * np.sqrt(L))
        for H in (6, 12):
            Fw = pd.DataFrame(E).T.rolling(H, min_periods=H).sum().T.shift(-(H + 1), axis=1).values   # bars k+2 .. k+H+1
            for k in (2.0, 3.0):
                pos = np.where(Z > k, -1.0, np.where(Z < -k, 1.0, np.nan))
                pnl = pos * Fw * 1e4
                dfp = pd.DataFrame(pnl, index=days)
                for per, a, b in [('2010-17', '2010', '2017'), ('2018-25', '2018', '2025')]:
                    x = dfp.loc[a:b]; daily = x.mean(1)        # mean over the day's trades (NaN days = no trade)
                    t, n = nw_t(daily)
                    out.append(dict(etf=tgt, L=L * 5, H=H * 5, k=k, per=per, trades=int(np.isfinite(x.values).sum()), days=n,
                                    bp=round(np.nanmean(x.values), 2), t=round(t, 2)))
    print(tgt, 'done', flush=True)
T = pd.DataFrame(out); pd.set_option('display.width', 200); pd.set_option('display.max_rows', 200)
print(T.pivot_table(index=['etf', 'L', 'H', 'k'], columns='per', values=['bp', 't', 'trades'], aggfunc='first').to_string())
T.to_pickle(os.path.expanduser('~/bars/intraday_' + '_'.join(sys.argv[1:]) + '.pkl'))
