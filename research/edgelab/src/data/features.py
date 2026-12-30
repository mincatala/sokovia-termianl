"""Causal features, triple-barrier labels and purge/embargo masks.

Timing contract (enforced by `audit.leakage_tests`):
* features at row t use bars ≤ t only (the decision is taken at the close of bar t);
* the trade enters at the OPEN of bar t+1 (+ latency) and the label is measured from that price;
* `t1[t]` is the index of the bar where the label is settled; any training sample whose [t, t1] overlaps a test
  sample's [t, t1] is purged, and the samples right after a test block are embargoed.
Scaling: `CausalScaler` fits on training rows only; rolling z-scores use statistics up to t−1."""
from __future__ import annotations

import dataclasses as dc

import numpy as np
import pandas as pd

from ..config import FeatureCfg, LabelCfg


def _z(s: pd.Series, w: int) -> pd.Series:
    """Rolling z-score with mean/std of the previous w bars (excludes t, so a jump at t is fully visible)."""
    m = s.rolling(w, min_periods=w // 4).mean().shift(1)
    sd = s.rolling(w, min_periods=w // 4).std().shift(1)
    return (s - m) / sd.replace(0, np.nan)


def make_features(df: pd.DataFrame, cfg: FeatureCfg) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    """Return (X, groups). Every column is a function of bars ≤ t. NaNs where history is short."""
    c, h, l, o, v = df.close, df.high, df.low, df.open, df.volume
    r = np.log(c).diff()
    X, G = {}, {g: [] for g in cfg.groups}

    def add(g: str, name: str, s: pd.Series) -> None:
        if g in G:
            X[name] = s
            G[g].append(name)

    vol = r.rolling(cfg.vol_window, min_periods=cfg.vol_window // 2).std()
    for w in cfg.windows:  # momentum / reversal, scaled by vol so regimes are comparable
        add("momentum", f"ret_{w}", np.log(c / c.shift(w)) / (vol * np.sqrt(w)))
    add("momentum", "dist_ma", (c / c.rolling(cfg.z_window // 4).mean() - 1) / vol)
    add("momentum", "close_loc", ((c - l) / (h - l).replace(0, np.nan)) - 0.5)  # where the bar closed in its range
    add("volatility", "vol", np.log(vol))
    add("volatility", "vol_ratio", np.log(r.rolling(5).std() / vol))
    add("volatility", "range", np.log((h / l)).rolling(5).mean() / vol)
    add("volatility", "vol_of_vol", np.log(vol).diff(5).rolling(cfg.vol_window).std())
    if v.notna().mean() > 0.5:
        lv = np.log(v.replace(0, np.nan))
        add("volume", "vol_z", _z(lv, cfg.z_window))
        add("volume", "vol_trend", lv.rolling(5).mean() - lv.rolling(cfg.vol_window).mean())
        add("volume", "signed_vol", (np.sign(r) * _z(lv, cfg.z_window)).rolling(5).mean())
        amihud = (r.abs() / (v * c).replace(0, np.nan)).rolling(cfg.vol_window).mean()
        add("liquidity", "amihud_z", _z(np.log(amihud.replace(0, np.nan)), cfg.z_window))
    # Corwin-Schultz high-low spread estimate (two-bar), a liquidity proxy that needs no quotes
    b = np.log(h / l) ** 2 + np.log(h.shift(1) / l.shift(1)) ** 2
    gm = np.log(np.maximum(h, h.shift(1)) / np.minimum(l, l.shift(1))) ** 2
    a = (np.sqrt(2 * b) - np.sqrt(b)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gm / (3 - 2 * np.sqrt(2)))
    cs = (2 * (np.exp(a) - 1) / (1 + np.exp(a))).clip(lower=0)
    add("liquidity", "cs_spread", cs.rolling(cfg.vol_window).mean() / vol)
    if "spread" in df.columns:
        add("liquidity", "spread_z", _z(df.spread, cfg.z_window))
    if "funding" in df.columns:
        add("liquidity", "funding_z", _z(df.funding.fillna(0).rolling(8).sum(), cfg.z_window))
    # regime descriptors (used to condition exposure, also fed to the meta filter)
    vp = np.log(vol).expanding(cfg.z_window // 2).rank(pct=True)
    add("regime", "vol_pct", vp)
    add("regime", "trend_strength", (np.log(c / c.shift(63)).abs() / (vol * np.sqrt(63))))
    add("regime", "gap", np.log(o / c.shift(1)) / vol)
    Xf = pd.DataFrame(X, index=df.index).replace([np.inf, -np.inf], np.nan)
    return Xf, {g: cols for g, cols in G.items() if cols}


@dc.dataclass
class Labels:
    y_ret: np.ndarray      # log return from entry (open t+1+lat) to the barrier exit
    y_bin: np.ndarray      # +1 profit barrier / −1 stop / sign of return at the vertical barrier (0 if flat)
    t1: np.ndarray         # index (position) of the exit bar; −1 when the label is not yet known
    sigma: np.ndarray      # σ_t used for barriers (per-bar log-return std at t)
    entry: np.ndarray      # entry index


def triple_barrier(df: pd.DataFrame, cfg: LabelCfg, vol_window: int, latency: int = 0) -> Labels:
    """Symmetric triple barrier, long-side convention (a short just flips the sign of y_ret).

    Entry at open[t+1+latency]; upper = entry·exp(pt·σ_t), lower = entry·exp(−sl·σ_t·…); exit at the first bar whose
    high/low touches a barrier (stop wins if both are touched in the same bar: conservative), else at the close of
    the vertical barrier. σ_t is scaled by √h so barriers match the horizon."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n = len(df)
    r = np.diff(np.log(c), prepend=np.nan)
    sig = pd.Series(r).rolling(vol_window, min_periods=vol_window // 2).std().to_numpy()
    sbar = pd.Series(sig).expanding(vol_window).median().to_numpy()
    y_ret = np.full(n, np.nan)
    y_bin = np.zeros(n)
    t1 = np.full(n, -1, int)
    entry = np.full(n, -1, int)
    for t in range(n):
        e = t + 1 + latency
        if e >= n or not np.isfinite(sig[t]) or sig[t] <= 0:
            continue
        H = cfg.max_h
        if cfg.dynamic_h and np.isfinite(sbar[t]):
            H = max(1, int(round(cfg.max_h * float(np.clip(sbar[t] / sig[t], 0.5, 1.0)))))
        end = e + H - 1
        if end >= n:
            continue
        p0 = o[e]
        up, dn = p0 * np.exp(cfg.pt_mult * sig[t] * np.sqrt(H)), p0 * np.exp(-cfg.sl_mult * sig[t] * np.sqrt(H))
        out, xi = None, end
        for j in range(e, end + 1):
            hit_dn, hit_up = l[j] <= dn, h[j] >= up
            if hit_dn:
                out, xi = np.log(dn / p0), j
                y_bin[t] = -1
                break
            if hit_up:
                out, xi = np.log(up / p0), j
                y_bin[t] = 1
                break
        if out is None:
            out = np.log(c[end] / p0)
            y_bin[t] = np.sign(out)
        y_ret[t], t1[t], entry[t] = out, xi, e
    return Labels(y_ret, y_bin, t1, sig, entry)


def uniqueness_weights(t1: np.ndarray) -> np.ndarray:
    """Average uniqueness of each label (López de Prado ch. 4): overlapping labels share their information."""
    n = len(t1)
    conc = np.zeros(n + 1)
    ok = t1 >= 0
    for i in np.flatnonzero(ok):
        conc[i:t1[i] + 1] += 1
    w = np.zeros(n)
    for i in np.flatnonzero(ok):
        seg = conc[i:t1[i] + 1]
        w[i] = np.mean(1.0 / seg[seg > 0])
    return w


def purge_mask(train_idx: np.ndarray, test_idx: np.ndarray, t1: np.ndarray, n: int, embargo: int) -> np.ndarray:
    """Training indices that survive purging and embargo for this test set.

    Purge: drop a training sample i if its label interval [i, t1[i]] overlaps any test interval [j, t1[j]].
    Embargo: drop training samples that start within `embargo` bars after the end of each contiguous test block."""
    test_idx = np.sort(test_idx)
    end1 = np.where(t1 >= 0, t1, np.arange(len(t1)))
    blocks = np.split(test_idx, np.flatnonzero(np.diff(test_idx) > 1) + 1)
    keep = np.ones(len(train_idx), bool)
    for b in blocks:
        if not len(b):
            continue
        a0, a1 = b[0], max(end1[b].max(), b[-1])
        tr_end = end1[train_idx]
        keep &= ~((train_idx <= a1) & (tr_end >= a0))
        keep &= ~((train_idx > b[-1]) & (train_idx <= min(n - 1, a1 + embargo)))
    return train_idx[keep]


class CausalScaler:
    """Robust (median/IQR) scaler fitted on training rows only; clips at ±5 to bound the influence of tails."""

    def fit(self, X: np.ndarray) -> "CausalScaler":
        self.med = np.nanmedian(X, axis=0)
        q75, q25 = np.nanpercentile(X, 75, axis=0), np.nanpercentile(X, 25, axis=0)
        self.iqr = np.where((q75 - q25) > 1e-12, q75 - q25, 1.0)
        self.fitted_rows = len(X)
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        Z = (X - self.med) / self.iqr
        return np.nan_to_num(np.clip(Z, -5, 5), nan=0.0)
