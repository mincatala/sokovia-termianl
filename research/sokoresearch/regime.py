"""Two-state Gaussian hidden Markov model on the daily VIX (H34). Calm / high-volatility states, Baum-Welch with
diagonal covariances, re-estimated every January on data up to the previous December only, then run forward day
by day with frozen parameters. Output: the probability that tomorrow is in the high-volatility state, known at
today's close. Not investment advice."""
import numpy as np
import pandas as pd


def _logpdf(X, mu, var):
    return -0.5 * (np.log(2 * np.pi * var) + (X - mu) ** 2 / var).sum(-1)


def fit(X, n_iter=200, tol=1e-6, seed=0):
    """Baum-Welch for 2 states, diagonal Gaussians. Returns pi, A, mu (2xd), var (2xd), with state 1 = high VIX."""
    T, d = X.shape
    q = np.quantile(X[:, 0], [0.3, 0.8])
    mu = np.array([X[X[:, 0] <= q[0]].mean(0), X[X[:, 0] >= q[1]].mean(0)])
    var = np.array([X.var(0), X.var(0)])
    A = np.array([[0.98, 0.02], [0.05, 0.95]])
    pi = np.array([0.8, 0.2])
    prev = -np.inf
    for _ in range(n_iter):
        logb = np.column_stack([_logpdf(X, mu[k], var[k]) for k in range(2)])
        b = np.exp(logb - logb.max(1, keepdims=True))
        scale_b = logb.max(1)
        al = np.zeros((T, 2)); c = np.zeros(T)
        al[0] = pi * b[0]; c[0] = al[0].sum(); al[0] /= c[0]
        for t in range(1, T):
            al[t] = (al[t - 1] @ A) * b[t]; c[t] = al[t].sum(); al[t] /= c[t]
        be = np.ones((T, 2))
        for t in range(T - 2, -1, -1):
            be[t] = (A @ (b[t + 1] * be[t + 1])) / c[t + 1]
        g = al * be
        g /= g.sum(1, keepdims=True)
        xi = (al[:-1, :, None] * A[None] * (b[1:] * be[1:])[:, None, :]) / c[1:, None, None]
        A = xi.sum(0) / g[:-1].sum(0)[:, None]
        A /= A.sum(1, keepdims=True)
        pi = g[0]
        for k in range(2):
            w = g[:, k]
            mu[k] = (w[:, None] * X).sum(0) / w.sum()
            var[k] = np.maximum((w[:, None] * (X - mu[k]) ** 2).sum(0) / w.sum(), 1e-6)
        ll = np.log(c).sum() + scale_b.sum()
        if ll - prev < tol:
            break
        prev = ll
    if mu[0, 0] > mu[1, 0]:                      # state 1 = high VIX
        mu, var, A, pi = mu[::-1], var[::-1], A[::-1, ::-1], pi[::-1]
    return pi, A, mu, var


def features(vix):
    lv = np.log(vix)
    return pd.DataFrame({"lv": lv, "dlv": lv.diff()}).dropna()


def p_high_tomorrow(vix, first_year=2000):
    """Daily P(high state tomorrow | data to today). Parameters refit each January on all data before that year."""
    F = features(vix)
    out = pd.Series(np.nan, index=F.index)
    params = {}
    for y in range(first_year, F.index.max().year + 1):
        tr = F[F.index < pd.Timestamp(f"{y}-01-01", tz=F.index.tz)]
        te = F[(F.index >= pd.Timestamp(f"{y}-01-01", tz=F.index.tz)) & (F.index < pd.Timestamp(f"{y + 1}-01-01", tz=F.index.tz))]
        if len(tr) < 1000 or te.empty:
            continue
        pi, A, mu, var = fit(tr.to_numpy())
        params[y] = {"A": A.round(4).tolist(), "mu_vix": np.exp(mu[:, 0]).round(1).tolist()}
        # forward filter from the start of the training data so the state at Jan 1 is known
        X = pd.concat([tr, te]).to_numpy()
        a = pi.copy()
        probs = []
        for t in range(len(X)):
            a = (a @ A) if t else a
            lb = np.array([_logpdf(X[t], mu[k], var[k]) for k in range(2)])
            a = a * np.exp(lb - lb.max())
            a /= a.sum()
            probs.append((a @ A)[1])                 # tomorrow
        out.loc[te.index] = probs[len(tr):]
    return out, params
