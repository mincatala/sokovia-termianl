"""Leakage and causality checks run on every audit.

1. future_invariance: change every bar after t (random noise) and check that features at ≤ t are bit-identical.
2. label_alignment: the label of row t uses prices from entry ≥ t+1 only, and t1 ≥ entry.
3. split_overlap: no training label interval overlaps a test label interval; embargo respected.
4. shuffled_labels: refit with labels permuted in blocks → the OOS Sharpe must collapse (≈ 0).
5. feature_shift: shift features one bar into the FUTURE (a deliberate leak) → the metric must jump; if it does not,
   the pipeline is not sensitive to timing and the other tests prove little. Shift into the past should degrade it
   gently (a real edge decays; a leak collapses)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import FeatureCfg
from ..data.features import Labels, make_features
from ..splits import Fold


def future_invariance(df: pd.DataFrame, cfg: FeatureCfg, cuts: int = 5, seed: int = 0) -> tuple[bool, list[str]]:
    rng = np.random.default_rng(seed)
    X0, _ = make_features(df, cfg)
    bad = []
    n = len(df)
    for t in rng.integers(cfg.z_window, n - 2, size=cuts):
        d = df.copy()
        k = d.index[t + 1:]
        noise = np.exp(rng.normal(0, 0.05, len(k)))
        for col in ("open", "high", "low", "close"):
            d.loc[k, col] = d.loc[k, col] * noise
        if "volume" in d:
            d.loc[k, "volume"] = d.loc[k, "volume"] * rng.uniform(0.2, 5, len(k))
        X1, _ = make_features(d, cfg)
        a, b = X0.iloc[: t + 1].to_numpy(), X1.iloc[: t + 1].to_numpy()
        diff = ~((a == b) | (np.isnan(a) & np.isnan(b)))
        if diff.any():
            cols = X0.columns[diff.any(0)].tolist()
            bad.append(f"t={t}: {cols}")
    return not bad, bad


def label_alignment(lab: Labels) -> tuple[bool, str]:
    ok = lab.t1 >= 0
    idx = np.flatnonzero(ok)
    if not len(idx):
        return False, "no labels"
    if (lab.entry[idx] <= idx).any():
        return False, "entry at or before the decision bar"
    if (lab.t1[idx] < lab.entry[idx]).any():
        return False, "exit before entry"
    return True, "ok"


def split_overlap(folds: list[Fold], t1: np.ndarray, embargo: int) -> tuple[bool, list[str]]:
    end = np.where(t1 >= 0, t1, np.arange(len(t1)))
    bad = []
    for f in folds:
        te = np.sort(f.test)
        blocks = np.split(te, np.flatnonzero(np.diff(te) > 1) + 1)
        for b in blocks:
            a0, a1 = b[0], max(end[b].max(), b[-1])
            tr = f.train
            over = (tr <= a1) & (end[tr] >= a0)
            emb = (tr > b[-1]) & (tr <= a1 + embargo)
            if over.any():
                bad.append(f"fold {f.k}: {int(over.sum())} overlapping train labels")
            if emb.any():
                bad.append(f"fold {f.k}: {int(emb.sum())} train rows inside embargo")
        if np.intersect1d(f.train, f.test).size:
            bad.append(f"fold {f.k}: train and test share rows")
    return not bad, bad


def block_shuffle(y: np.ndarray, block: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = len(y)
    nb = int(np.ceil(n / block))
    order = rng.permutation(nb)
    return np.concatenate([y[i * block:(i + 1) * block] for i in order])[:n]
