"""Robustness of the intraday residual reversion: entry skip s bars (1,2,3), per-year, and net of costs.
Costs per round trip (taker, IBKR tiered): ETF leg 1 cent spread + 2 x 0.0035 $/share commission over its price; hedge legs the same
per |beta| dollar (unhedged variant pays the ETF leg only). Config fixed before looking: L=30 min, H=30 min, k in {2,3}."""
import numpy as np, pandas as pd, os, sys
B = os.path.expanduser('~/bars/')
syms = ['SPY', 'IWM', 'TLT', 'USO', 'GLD', 'XLE', 'XLF', 'XLK', 'ARKK', 'VIXY']
P = pd.concat([pd.read_pickle(B + s + '.pkl') for s in syms], axis=1).loc[:'2025-12-31']
P['d'] = P.index.normalize(); P['bar'] = P.index.strftime('%H:%M')
bars = [t.strftime('%H:%M') for t in pd.date_range('2010-01-01 09:35', '2010-01-01 16:00', freq='5min')]
G = {s: P.pivot_table(index='d', columns='bar', values=s, aggfunc='last').reindex(columns=bars) for s in syms}
days = G['SPY'].index
R = {s: np.log(G[s].reindex(days)).diff(axis=1).values for s in syms}
PX = {s: G[s].reindex(days).mean(1).values for s in syms}          # day's average price, for cost in bp
F = np.stack([R['SPY'], R['IWM'] - R['SPY'], R['TLT'], R['USO'], R['GLD']], -1)
fac_px = [PX['SPY'], None, PX['TLT'], PX['USO'], PX['GLD']]
def nw_t(x, lags=5):
    x = pd.Series(x).dropna(); n = len(x); m = x.mean(); u = (x - m).values
    v = (u ** 2).sum() / n + 2 * sum((1 - l / (lags + 1)) * (u[l:] * u[:-l]).sum() / n for l in range(1, lags + 1))
    return m / np.sqrt(v / n)
ct = 0.01 + 2 * 0.0035
rows, yrs = [], []
for tgt in sys.argv[1:]:
    Y = R[tgt]; nd = len(days); beta = np.full((nd, 5), np.nan); sde = np.full(nd, np.nan)
    for i in range(20, nd):
        y, X = Y[i - 20:i, 1:].ravel(), F[i - 20:i, 1:, :].reshape(-1, 5); m = ~np.isnan(y) & ~np.isnan(X).any(1)
        if m.sum() < 800: continue
        b = np.linalg.lstsq(X[m], y[m], rcond=None)[0]; beta[i] = b; sde[i] = np.std(y[m] - X[m] @ b)
    E = Y - np.einsum('dbk,dk->db', F, beta)
    # hedge cost: SPY leg pays |b_spy - b_size| (size factor = IWM - SPY), IWM leg |b_size|, others |b|
    hc = (np.abs(beta[:, 0] - beta[:, 1]) * ct / PX['SPY'] + np.abs(beta[:, 1]) * ct / PX['IWM'] + np.abs(beta[:, 2]) * ct / PX['TLT']
          + np.abs(beta[:, 3]) * ct / PX['USO'] + np.abs(beta[:, 4]) * ct / PX['GLD']) * 1e4
    ec = ct / PX[tgt] * 1e4
    L = H = 6
    Z = pd.DataFrame(E).T.rolling(L, min_periods=L).sum().T.values / (sde[:, None] * np.sqrt(L))
    for s in (1, 2, 3):
        Fw = pd.DataFrame(E).T.rolling(H, min_periods=H).sum().T.shift(-(H + s), axis=1).values
        Fu = pd.DataFrame(Y).T.rolling(H, min_periods=H).sum().T.shift(-(H + s), axis=1).values   # unhedged ETF return
        for k in (2.0, 3.0):
            pos = np.where(Z > k, -1.0, np.where(Z < -k, 1.0, np.nan))
            g = pd.DataFrame(pos * Fw * 1e4, index=days); gu = pd.DataFrame(pos * Fu * 1e4, index=days)
            n = pd.DataFrame(pos * Fw * 1e4 - np.abs(pos) * (ec[:, None] + hc[:, None]), index=days)
            nu = pd.DataFrame(pos * Fu * 1e4 - np.abs(pos) * ec[:, None], index=days)
            for per, a, b in [('2010-17', '2010', '2017'), ('2018-25', '2018', '2025')]:
                rows.append(dict(etf=tgt, skip=s, k=k, per=per, trades=int(np.isfinite(g.loc[a:b].values).sum()),
                                 gross=round(np.nanmean(g.loc[a:b].values), 2), t=round(nw_t(g.loc[a:b].mean(1)), 1),
                                 cost=round(np.nanmean((np.abs(pos) * (ec[:, None] + hc[:, None]))[(days >= a) & (days <= b + '-12-31')]), 2),
                                 net=round(np.nanmean(n.loc[a:b].values), 2), t_net=round(nw_t(n.loc[a:b].mean(1)), 1),
                                 net_unh=round(np.nanmean(nu.loc[a:b].values), 2), t_unh=round(nw_t(nu.loc[a:b].mean(1)), 1)))
            if s == 2 and k == 2.0:
                for y in range(2010, 2026):
                    x = g.loc[str(y)].values; yrs.append(dict(etf=tgt, y=y, bp=round(np.nanmean(x), 2), n=int(np.isfinite(x).sum())))
    print(tgt, 'done', flush=True)
pd.set_option('display.width', 220); pd.set_option('display.max_rows', 300)
T = pd.DataFrame(rows); print(T.to_string(index=False))
Yr = pd.DataFrame(yrs); print(Yr.pivot(index='y', columns='etf', values='bp').to_string())
