import numpy as np, pandas as pd, os
exec(open('robust.py').read().split("ct = 0.01")[0])     # loads P, G, R, PX, F, nw_t
ct = 0.01 + 2 * 0.0035
tgt = 'XLE'; Y = R[tgt]; nd = len(days); beta = np.full((nd, 5), np.nan); sde = np.full(nd, np.nan)
for i in range(20, nd):
    y, X = Y[i - 20:i, 1:].ravel(), F[i - 20:i, 1:, :].reshape(-1, 5); m = ~np.isnan(y) & ~np.isnan(X).any(1)
    if m.sum() < 800: continue
    b = np.linalg.lstsq(X[m], y[m], rcond=None)[0]; beta[i] = b; sde[i] = np.std(y[m] - X[m] @ b)
E = Y - np.einsum('dbk,dk->db', F, beta); ec = ct / PX[tgt] * 1e4
L, H, k = 12, 6, 3.0
Z = pd.DataFrame(E).T.rolling(L, min_periods=L).sum().T.values / (sde[:, None] * np.sqrt(L))
pos = np.where(Z > k, -1.0, np.where(Z < -k, 1.0, np.nan))
for s in (1, 2, 3):
    Fu = pd.DataFrame(Y).T.rolling(H, min_periods=H).sum().T.shift(-(H + s), axis=1).values
    Fw = pd.DataFrame(E).T.rolling(H, min_periods=H).sum().T.shift(-(H + s), axis=1).values
    Ff = Fu - Fw                                             # factor part of the ETF move
    nu = pos * Fu * 1e4 - np.abs(pos) * ec[:, None]
    d = pd.DataFrame(nu, index=days)
    yr = d.groupby(d.index.year).apply(lambda x: np.nanmean(x.values)).round(1)
    print('skip', s, 'unhedged net bp/trade', round(np.nanmean(nu), 2), '| residual part', round(np.nanmean(pos * Fw) * 1e4, 2),
          '| factor part', round(np.nanmean(pos * Ff) * 1e4, 2), '| sd/trade', round(np.nanstd(pos * Fu) * 1e4, 1))
    if s == 1: print('by year:', dict(yr)); ex = d.loc[~((d.index >= '2020-03-01') & (d.index < '2020-07-01'))]; print('ex Mar-Jun 2020:', round(np.nanmean(ex.values), 2))
