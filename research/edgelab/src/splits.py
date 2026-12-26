"""Walk-forward (expanding / rolling) and Combinatorial Purged Cross-Validation, with exact index traces.

Every fold carries the train and test positions after purging and embargo, and a `trace` dict that the ledger keeps
(first/last index of each block, how many samples were purged and embargoed), so any result can be re-derived."""
from __future__ import annotations

import dataclasses as dc
import itertools as it
from math import comb

import numpy as np

from .config import SplitCfg
from .data.features import purge_mask


@dc.dataclass
class Fold:
    k: int
    train: np.ndarray
    test: np.ndarray
    groups: tuple[int, ...]
    trace: dict


def _trace(train0: np.ndarray, train: np.ndarray, test: np.ndarray) -> dict:
    return {"train_n": int(len(train)), "test_n": int(len(test)), "purged_or_embargoed": int(len(train0) - len(train)),
            "test_first": int(test.min()) if len(test) else -1, "test_last": int(test.max()) if len(test) else -1,
            "train_first": int(train.min()) if len(train) else -1, "train_last": int(train.max()) if len(train) else -1}


def walk_forward(valid: np.ndarray, t1: np.ndarray, cfg: SplitCfg) -> list[Fold]:
    """valid: positions with a known label, ascending. Test blocks of `test_size` follow a training block that is
    expanding (all past) or rolling (last `train_min`)."""
    n_all = len(t1)
    emb = int(np.ceil(cfg.embargo_frac * n_all))
    folds, k, start = [], 0, cfg.train_min
    while start < len(valid):
        test = valid[start:start + cfg.test_size]
        lo = 0 if cfg.scheme == "wf_expanding" else max(0, start - cfg.train_min)
        train0 = valid[lo:start]
        train = purge_mask(train0, test, t1, n_all, emb)
        train = train[train < test.min()]  # walk-forward never trains on the future
        folds.append(Fold(k, train, test, (k,), _trace(train0, train, test)))
        k += 1
        start += cfg.test_size
    return folds


def cpcv(valid: np.ndarray, t1: np.ndarray, cfg: SplitCfg) -> list[Fold]:
    """C(N, k) splits; each test set is k of N contiguous groups, training = the other groups purged + embargoed.
    Training data may come after the test block (that is the point of CPCV); purging and embargo stop the leak."""
    n_all = len(t1)
    emb = int(np.ceil(cfg.embargo_frac * n_all))
    groups = np.array_split(valid, cfg.n_groups)
    folds = []
    for k, combo in enumerate(it.combinations(range(cfg.n_groups), cfg.k_test)):
        test = np.concatenate([groups[g] for g in combo])
        train0 = np.concatenate([groups[g] for g in range(cfg.n_groups) if g not in combo])
        train = purge_mask(train0, test, t1, n_all, emb)
        folds.append(Fold(k, train, test, combo, _trace(train0, train, test)))
    return folds


def cpcv_paths(cfg: SplitCfg) -> list[list[tuple[int, int]]]:
    """Backtest paths: each path is a list of (group, fold k) covering every group once. φ = C(N−1, k−1) paths."""
    combos = list(it.combinations(range(cfg.n_groups), cfg.k_test))
    n_paths = comb(cfg.n_groups - 1, cfg.k_test - 1)
    used = {g: 0 for g in range(cfg.n_groups)}
    paths = [[] for _ in range(n_paths)]
    for k, combo in enumerate(combos):
        for g in combo:
            paths[used[g]].append((g, k))
            used[g] += 1
    return paths


def make(valid: np.ndarray, t1: np.ndarray, cfg: SplitCfg) -> list[Fold]:
    return cpcv(valid, t1, cfg) if cfg.scheme == "cpcv" else walk_forward(valid, t1, cfg)
