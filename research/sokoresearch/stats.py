"""Statistics that decide whether a result is an edge or noise.

References: Bailey & López de Prado (2014) «The Deflated Sharpe Ratio»; Bailey, Borwein, López de Prado and
Zhu (2017) «The Probability of Backtest Overfitting» (CSCV); Benjamini & Hochberg (1995); Politis & Romano
(1994) stationary bootstrap. All Sharpe ratios here are per period unless the name says `ann`."""
import itertools
import math

import numpy as np
import pandas as pd
from scipy import stats as st

EULER = 0.5772156649015329


def sharpe(r):
    r = pd.Series(r).dropna()
    s = r.std(ddof=1)
    return float(r.mean() / s) if len(r) > 2 and s > 0 else 0.0


def sharpe_ann(r, ppy):
    return sharpe(r) * math.sqrt(ppy)


def newey_west_t(x, lags=None):
    """t-stat of the mean with HAC (Bartlett) standard errors, for overlapping or autocorrelated series."""
    x = np.asarray(pd.Series(x).dropna(), float)
    n = len(x)
    if n < 10:
        return 0.0
    lags = int(lags if lags is not None else math.floor(4 * (n / 100) ** (2 / 9)))
    e = x - x.mean()
    v = e @ e / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean() / math.sqrt(v / n)) if v > 0 else 0.0


def psr(sr, T, skew=0.0, kurt=3.0, sr0=0.0):
    """Probabilistic Sharpe ratio: P(true SR > sr0) given the observed per-period SR over T periods."""
    den = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    if T < 3 or den <= 0:
        return 0.0
    return float(st.norm.cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(den)))


def expected_max_sr(n_trials, var_sr):
    """Expected maximum of n_trials Sharpe ratios drawn with variance var_sr when the true SR is zero."""
    if n_trials <= 1:
        return 0.0
    a = st.norm.ppf(1 - 1 / n_trials)
    b = st.norm.ppf(1 - 1 / (n_trials * math.e))
    return math.sqrt(var_sr) * ((1 - EULER) * a + EULER * b)


def deflated_sharpe(r, trial_srs=None, n_trials=None):
    """DSR of the per-period returns r, deflated for every trial run on this hypothesis (trial_srs: their
    per-period SRs). With fewer than 2 recorded trials the variance falls back to the estimator's own."""
    r = pd.Series(r).dropna()
    T, sr = len(r), sharpe(r)
    sk, ku = float(st.skew(r)), float(st.kurtosis(r, fisher=False))
    srs = [s for s in (trial_srs or []) if np.isfinite(s)]
    n = max(int(n_trials or len(srs) or 1), 1)
    var = float(np.var(srs, ddof=1)) if len(srs) >= 2 else 0.0
    var = max(var, (1 + 0.5 * sr ** 2) / max(T, 2))
    sr0 = expected_max_sr(n, var)
    return {"dsr": psr(sr, T, sk, ku, sr0), "sr": sr, "sr0": sr0, "n_trials": n, "T": T, "skew": sk, "kurt": ku}


def pbo_cscv(M, S=16):
    """Probability of backtest overfitting. M: T×N per-period returns, one column per configuration tried.
    Splits time into S blocks; for each half/half combination picks the best in-sample config and records its
    out-of-sample rank. PBO = share of combinations where that config lands below the OOS median."""
    M = pd.DataFrame(M).dropna(how="all").fillna(0.0)
    T, N = M.shape
    if N < 2 or T < 2 * S:
        return {"pbo": float("nan"), "n_comb": 0}
    blocks = np.array_split(np.arange(T), S)
    logits = []
    combos = list(itertools.combinations(range(S), S // 2))
    if len(combos) > 2000:  # S=16 gives 12 870: a fixed random subset keeps it quick and reproducible
        rng = np.random.default_rng(0)
        combos = [combos[i] for i in rng.choice(len(combos), 2000, replace=False)]
    X = M.to_numpy()
    for c in combos:
        ins = np.concatenate([blocks[i] for i in c])
        oos = np.concatenate([blocks[i] for i in range(S) if i not in c])
        def srs(idx):
            m, s = X[idx].mean(0), X[idx].std(0, ddof=1)
            return np.where(s > 0, m / np.where(s > 0, s, 1), 0)
        best = int(np.argmax(srs(ins)))
        oos_sr = srs(oos)
        w = (st.rankdata(oos_sr)[best]) / (N + 1)
        logits.append(math.log(w / (1 - w)))
    logits = np.array(logits)
    return {"pbo": float((logits <= 0).mean()), "n_comb": len(logits), "logit_median": float(np.median(logits))}


def bh(pvals, q=0.10):
    """Benjamini-Hochberg: which p-values survive at false discovery rate q, and their adjusted values."""
    p = np.asarray(pvals, float)
    n = len(p)
    if n == 0:
        return np.array([], bool), np.array([])
    order = np.argsort(p)
    adj = np.empty(n)
    adj[order] = np.minimum.accumulate((p[order] * n / np.arange(1, n + 1))[::-1])[::-1]
    adj = np.minimum(adj, 1)
    return adj <= q, adj


def stationary_bootstrap_p(r, mean_block=20, n=2000, seed=0):
    """One-sided p-value that the mean of r is > 0, by stationary bootstrap of the demeaned series."""
    x = np.asarray(pd.Series(r).dropna(), float)
    T = len(x)
    if T < 30:
        return 1.0
    obs, z = x.mean(), x - x.mean()
    rng = np.random.default_rng(seed)
    p_new = 1 / mean_block
    cnt = 0
    for _ in range(n):
        idx = np.empty(T, int)
        idx[0] = rng.integers(T)
        jumps = rng.random(T) < p_new
        starts = rng.integers(T, size=T)
        for t in range(1, T):
            idx[t] = starts[t] if jumps[t] else (idx[t - 1] + 1) % T
        cnt += z[idx].mean() >= obs
    return (cnt + 1) / (n + 1)


def placebo_p(stat_fn, signal, n=300, min_shift=None, seed=0):
    """p-value of stat_fn(signal) against the same signal circularly shifted by random offsets: keeps the
    signal's own autocorrelation but breaks its timing with returns. stat_fn takes a Series indexed like signal."""
    s = pd.Series(signal)
    T = len(s)
    min_shift = min_shift or max(T // 10, 30)
    obs = stat_fn(s)
    rng = np.random.default_rng(seed)
    null = []
    for _ in range(n):
        k = int(rng.integers(min_shift, T - min_shift))
        null.append(stat_fn(pd.Series(np.roll(s.to_numpy(), k), index=s.index)))
    null = np.array(null)
    return {"obs": obs, "p": float((1 + (null >= obs).sum()) / (n + 1)), "null_mean": float(np.nanmean(null)), "null_p95": float(np.nanpercentile(null, 95))}
