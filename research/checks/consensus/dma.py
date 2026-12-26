"""Dynamic Model Averaging (Raftery et al. 2010; Koop and Korobilis 2012), following the eDMA package
(Catania and Nonejad 2018): every subset of the candidate regressors, each with a drifting intercept, times a grid of
state forgetting factors delta; each model is a discount DLM with unknown observation variance (West and Harrison;
Dangl and Halling 2012); model weights are updated by the Student-t predictive likelihood with forgetting alpha.

python3 dma.py   runs the self-checks (recursive OLS limit, a synthetic break). No market data.
"""
from itertools import combinations
import numpy as np
from scipy.special import gammaln


def _tlogpdf(e, q, n):
    return gammaln((n + 1) / 2) - gammaln(n / 2) - 0.5 * np.log(n * np.pi * q) - (n + 1) / 2 * np.log1p(e * e / (n * q))


def dma(y, X, deltas=(0.90, 0.95, 0.99), alpha=0.99, beta=0.96, g=100.0, burn=36, ok=None, subsets=None):
    """y (T,), X (T, k). Rows with ok False or any NaN get no forecast and no update.
    Returns dict f (forecast of y_t made before seeing it; NaN for the first `burn` usable rows and unusable rows),
    w0 (weight on the intercept-only models), dbar (average delta), incl (T, k) inclusion probabilities."""
    y = np.asarray(y, float)
    X = np.asarray(X, float).reshape(len(y), -1)
    T, k = X.shape
    use = np.isfinite(y) & np.isfinite(X).all(1) & (np.ones(T, bool) if ok is None else np.asarray(ok, bool))
    idx = np.flatnonzero(use)
    out = dict(f=np.full(T, np.nan), w0=np.full(T, np.nan), dbar=np.full(T, np.nan), incl=np.full((T, k), np.nan))
    if len(idx) <= burn:
        return out
    b0 = idx[:burn]
    mu, sd = X[b0].mean(0), X[b0].std(0)
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    S0 = max(float(np.var(y[b0])), 1e-12)
    subs = subsets if subsets is not None else [s for r in range(k + 1) for s in combinations(range(k), r)]
    models = [(s, d) for s in subs for d in deltas]
    M = len(models)
    st = [dict(m=np.zeros(len(s) + 1), C=g * S0 * np.eye(len(s) + 1), S=S0, n=1.0) for s, d in models]
    lp = np.full(M, -np.log(M))
    dl = np.array([d for s, d in models])
    empty = np.array([len(s) == 0 for s, d in models])
    inc = np.array([[j in s for j in range(k)] for s, d in models], float).reshape(M, k)
    for j, t in enumerate(idx):
        lpp = alpha * lp
        lpp -= np.logaddexp.reduce(lpp)
        w = np.exp(lpp)
        f, q, ns, Fs, Rs = np.empty(M), np.empty(M), np.empty(M), [], []
        for i, ((s, d), z) in enumerate(zip(models, st)):
            F = np.r_[1.0, Z[t, list(s)]]
            R = z['C'] / d
            f[i] = F @ z['m']
            q[i] = F @ R @ F + z['S']
            ns[i] = z['n']
            Fs.append(F)
            Rs.append(R)
        if j >= burn:
            out['f'][t] = w @ f
            out['w0'][t] = w[empty].sum()
            out['dbar'][t] = w @ dl
            out['incl'][t] = w @ inc
        e = y[t] - f
        lp = lpp + _tlogpdf(e, q, ns)
        lp -= np.logaddexp.reduce(lp)
        for i, z in enumerate(st):
            A = Rs[i] @ Fs[i] / q[i]
            n1 = beta * z['n'] + 1
            S1 = z['S'] + z['S'] / n1 * (e[i] ** 2 / q[i] - 1)
            z['m'] = z['m'] + A * e[i]
            z['C'] = (S1 / z['S']) * (Rs[i] - np.outer(A, A) * q[i])
            z['S'], z['n'] = S1, n1
    return out


def _selftest():
    rng = np.random.default_rng(0)
    T = 400
    X = rng.normal(size=(T, 2))
    y = 0.3 + X @ np.array([1.0, -0.5]) + rng.normal(scale=0.5, size=T)
    # 1. no forgetting, one model with both regressors, huge prior: the forecasts must equal recursive OLS
    o = dma(y, X, deltas=(1.0,), alpha=1.0, beta=1.0, g=1e8, burn=36, subsets=[(0, 1)])
    Z = (X - X[:36].mean(0)) / X[:36].std(0)
    ols = np.full(T, np.nan)
    for t in range(36, T):
        b = np.linalg.lstsq(np.c_[np.ones(t), Z[:t]], y[:t], rcond=None)[0]
        ols[t] = b[0] + Z[t] @ b[1:]
    gap = np.nanmax(np.abs(o['f'][36:] - ols[36:]))
    assert gap < 1e-4, gap
    # 2. a break: the slope flips from +1 to -1 halfway; forgetting must track it, full-sample OLS must not
    x = rng.normal(size=(T, 1))
    b = np.where(np.arange(T) < T // 2, 1.0, -1.0)
    y2 = b * x[:, 0] + rng.normal(scale=0.3, size=T)
    od = dma(y2, x, burn=36)
    late = np.arange(T // 2 + 40, T)
    ols2 = np.array([np.nan if t < 36 else (lambda bb: bb[0] + x[t, 0] * bb[1])(np.linalg.lstsq(np.c_[np.ones(t), x[:t, 0]], y2[:t], rcond=None)[0]) for t in range(T)])
    e_dma, e_ols = np.sqrt(np.mean((y2[late] - od['f'][late]) ** 2)), np.sqrt(np.mean((y2[late] - ols2[late]) ** 2))
    assert e_dma < 0.5 * e_ols, (e_dma, e_ols)
    # 3. two regressors of pure noise: the intercept-only model must gain weight above its prior (1/4) and the
    #    forecasts must stay close to the best possible (the true mean)
    y3 = 0.1 + rng.normal(scale=0.5, size=T)
    o3 = dma(y3, rng.normal(size=(T, 2)), burn=36)
    w0 = np.nanmean(o3['w0'][-100:])
    loss = np.sqrt(np.nanmean((y3[36:] - o3['f'][36:]) ** 2)) / np.sqrt(np.mean((y3[36:] - 0.1) ** 2))
    assert w0 > 0.25 and loss < 1.05, (w0, loss)
    print('dma self-checks passed: OLS limit gap %.2e; after a break RMSE %.3f vs OLS %.3f; noise only: intercept weight %.2f,'
          ' RMSE %.3f x the true mean' % (gap, e_dma, e_ols, w0, loss))


if __name__ == '__main__':
    _selftest()
