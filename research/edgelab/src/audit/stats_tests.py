"""Statistical evidence and the Gatekeeper.

* Sharpe, Probabilistic Sharpe (Bailey & López de Prado 2012) with skew/kurtosis, Deflated Sharpe over the number of
  trials and their variance (2014), using every trial of the family in the ledger.
* Stationary bootstrap (Politis & Romano 1994) p-value of mean ≤ 0, block permutation of position vs return.
* White's Reality Check (2000) and Hansen's SPA (2005) over all model variants of the run (stationary bootstrap).
* PBO via CSCV (Bailey et al. 2017) on the matrix of per-period returns of every variant.
* Subperiod stability, cost sensitivity, and the PASS / QUARANTINE / REJECT decision."""
from __future__ import annotations

import itertools as it
from math import comb

import numpy as np
from scipy import stats

from ..config import GateCfg

EULER = 0.5772156649


def sharpe(r: np.ndarray, ppy: float) -> float:
    r = np.asarray(r, float)
    sd = r.std(ddof=1)
    return float(r.mean() / sd * np.sqrt(ppy)) if sd > 0 and len(r) > 2 else 0.0


def psr(r: np.ndarray, sr_star: float = 0.0) -> float:
    """P(true per-period Sharpe > sr_star) given skew and kurtosis of r (per-period units)."""
    r = np.asarray(r, float)
    n = len(r)
    if n < 10 or r.std(ddof=1) == 0:
        return 0.0
    sr = r.mean() / r.std(ddof=1)
    g3, g4 = stats.skew(r), stats.kurtosis(r, fisher=False)
    den = np.sqrt(max(1e-12, 1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))
    return float(stats.norm.cdf((sr - sr_star) * np.sqrt(n - 1) / den))


def dsr(r: np.ndarray, trial_srs: list[float], ppy: float) -> tuple[float, float]:
    """(DSR, SR*) where SR* is the expected max Sharpe of N unskilled trials with the observed trial variance.
    trial_srs are annualised; converted to per-period."""
    N = max(1, len(trial_srs))
    v = np.var(np.asarray(trial_srs) / np.sqrt(ppy), ddof=1) if N > 1 else 0.0
    v = max(v, 1e-8)
    z = (1 - EULER) * stats.norm.ppf(1 - 1 / max(N, 2)) + EULER * stats.norm.ppf(1 - 1 / (max(N, 2) * np.e))
    sr_star = np.sqrt(v) * z if N > 1 else 0.0
    return psr(r, sr_star), float(sr_star * np.sqrt(ppy))


def stationary_idx(n: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    idx = np.empty(n, int)
    idx[0] = rng.integers(n)
    p = 1 / mean_block
    for i in range(1, n):
        idx[i] = rng.integers(n) if rng.random() < p else (idx[i - 1] + 1) % n
    return idx


def boot_p(r: np.ndarray, B: int = 2000, block: float = 20, seed: int = 0) -> float:
    """One-sided p of mean ≤ 0: share of centred bootstrap means at or above the observed mean."""
    r = np.asarray(r, float)
    rng = np.random.default_rng(seed)
    m, rc = r.mean(), r - r.mean()
    hits = sum(rc[stationary_idx(len(r), block, rng)].mean() >= m for _ in range(B))
    return float((hits + 1) / (B + 1))


def block_perm_p(pos: np.ndarray, ret: np.ndarray, B: int = 1000, block: int = 20, seed: int = 0) -> float:
    """Shuffle blocks of positions against fixed returns: does the timing matter beyond the exposure profile?"""
    pos, ret = np.asarray(pos, float), np.asarray(ret, float)
    obs = np.mean(pos * ret)
    nb = int(np.ceil(len(pos) / block))
    blocks = [pos[i * block:(i + 1) * block] for i in range(nb)]
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(B):
        perm = np.concatenate([blocks[j] for j in rng.permutation(nb)])[: len(ret)]
        hits += np.mean(perm * ret) >= obs
    return float((hits + 1) / (B + 1))


def reality_check(R: np.ndarray, B: int = 1000, block: float = 20, seed: int = 0) -> dict:
    """R: (T, K) excess returns of K variants over the benchmark (flat = 0). White RC and Hansen SPA (consistent)."""
    T, K = R.shape
    rng = np.random.default_rng(seed)
    m = R.mean(0)
    sd = R.std(0, ddof=1) + 1e-12
    v_rc = np.sqrt(T) * m.max()
    v_spa = max(0.0, (np.sqrt(T) * m / sd).max())
    thr = -sd * np.sqrt(2 * np.log(np.log(T)) / T)  # SPA recentring: drop clearly bad models
    mu_c = np.where(m >= thr, m, 0.0)
    rc = spa = 0
    for _ in range(B):
        Rb = R[stationary_idx(T, block, rng)]
        mb = Rb.mean(0)
        rc += np.sqrt(T) * (mb - m).max() >= v_rc
        spa += max(0.0, (np.sqrt(T) * (mb - mu_c) / sd).max()) >= v_spa
    return {"rc_p": (rc + 1) / (B + 1), "spa_p": (spa + 1) / (B + 1), "best": int(np.argmax(m))}


def pbo(M: np.ndarray, S: int = 10) -> float:
    """CSCV: split the (T, K) variant-return matrix into S blocks, choose the IS-best on half, rank it OOS."""
    T, K = M.shape
    if K < 2 or T < 2 * S:
        return float("nan")
    blocks = np.array_split(np.arange(T), S)
    logits = []
    for combo in it.combinations(range(S), S // 2):
        IS = np.concatenate([blocks[i] for i in combo])
        OS = np.concatenate([blocks[i] for i in range(S) if i not in combo])
        sis = M[IS].mean(0) / (M[IS].std(0) + 1e-12)
        sos = M[OS].mean(0) / (M[OS].std(0) + 1e-12)
        best = int(np.argmax(sis))
        w = (stats.rankdata(sos)[best]) / (K + 1)
        logits.append(np.log(w / (1 - w)))
    return float(np.mean(np.asarray(logits) <= 0))


def subperiods(r: np.ndarray, n: int = 3) -> list[float]:
    return [float(np.mean(x)) for x in np.array_split(np.asarray(r, float), n)]


def gatekeeper(ev: dict, g: GateCfg) -> tuple[str, list[str]]:
    """Return (verdict, reasons). Hard failures → REJECT; positive OOS edge with a soft failure → QUARANTINE."""
    hard, soft = [], []
    if ev["sharpe"] < g.min_oos_sharpe:
        hard.append(f"OOS Sharpe {ev['sharpe']:.2f} < {g.min_oos_sharpe}")
    if ev["trades"] < g.min_trades:
        hard.append(f"{ev['trades']} trades < {g.min_trades}")
    if ev["shuffle_sharpe"] > g.max_shuffle_sharpe:
        hard.append(f"shuffled-label control still earns Sharpe {ev['shuffle_sharpe']:.2f}: leakage or data artefact")
    if not ev.get("future_invariant", True):
        hard.append("features change when future bars change: look-ahead")
    if ev["sharpe_cost2"] < g.min_sharpe_cost2:
        hard.append(f"Sharpe at 2× costs {ev['sharpe_cost2']:.2f} < {g.min_sharpe_cost2}")
    if ev["dsr"] < g.min_dsr:
        soft.append(f"DSR {ev['dsr']:.2f} < {g.min_dsr} over {ev['n_trials']} trials")
    if np.isfinite(ev.get("pbo", np.nan)) and ev["pbo"] > g.max_pbo:
        soft.append(f"PBO {ev['pbo']:.2f} > {g.max_pbo}")
    if ev["boot_p"] > g.max_boot_p:
        soft.append(f"bootstrap p {ev['boot_p']:.3f} > {g.max_boot_p}")
    if ev["perm_p"] > g.max_perm_p:
        soft.append(f"block-permutation p {ev['perm_p']:.3f} > {g.max_perm_p}")
    if ev["spa_p"] > 0.05:
        soft.append(f"SPA p {ev['spa_p']:.3f} > 0.05 against all variants tried")
    if ev["pos_sub"] < g.min_positive_subperiods:
        soft.append(f"positive in {ev['pos_sub']:.0%} of subperiods")
    if hard:
        return "REJECT", hard + soft
    if soft:
        return "QUARANTINE", soft
    return "PASS", []


__all__ = ["sharpe", "psr", "dsr", "boot_p", "block_perm_p", "reality_check", "pbo", "subperiods", "gatekeeper", "comb"]
