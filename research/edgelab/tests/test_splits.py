"""Non-overlap: purging removes every training label that overlaps a test label; embargo holds; CPCV paths."""
from math import comb

import numpy as np

from src import splits
from src.audit import leakage_tests as lk
from src.config import LabelCfg, SplitCfg
from src.data.features import purge_mask, triple_barrier, uniqueness_weights


def _t1(bars):
    lab = triple_barrier(bars, LabelCfg(max_h=10), 21)
    return lab, np.flatnonzero(lab.t1 >= 0)


def test_cpcv_no_overlap(bars):
    lab, valid = _t1(bars)
    cfg = SplitCfg(scheme="cpcv", n_groups=6, k_test=2, embargo_frac=0.02)
    folds = splits.make(valid, lab.t1, cfg)
    assert len(folds) == comb(6, 2)
    ok, bad = lk.split_overlap(folds, lab.t1, int(np.ceil(0.02 * len(bars))))
    assert ok, bad


def test_walk_forward_trains_on_past_only(bars):
    lab, valid = _t1(bars)
    folds = splits.make(valid, lab.t1, SplitCfg(scheme="wf_expanding", train_min=300, test_size=100))
    for f in folds:
        assert f.train.max() < f.test.min()
        assert lab.t1[f.train].max() < f.test.min()  # no training label settles inside the test block


def test_cpcv_paths_cover_each_group_once():
    cfg = SplitCfg(n_groups=6, k_test=2)
    paths = splits.cpcv_paths(cfg)
    assert len(paths) == comb(5, 1)
    for p in paths:
        assert sorted(g for g, _ in p) == list(range(6))


def test_purge_drops_overlap():
    t1 = np.array([2, 3, 4, 5, 6, 7, 8, 9, 9, 9])
    kept = purge_mask(np.array([0, 1, 2, 3, 7, 8, 9]), np.array([4, 5]), t1, 10, embargo=1)
    # label 3 ends at 5 (overlaps test); 2 ends at 4 (overlaps); 7..: test ends at t1[5]=7 → 7 overlaps, 8 in embargo
    assert set(kept) == {0, 1, 9}


def test_uniqueness_weights_bounded(bars):
    lab, _ = _t1(bars)
    w = uniqueness_weights(lab.t1)
    ok = lab.t1 >= 0
    assert (w[ok] > 0).all() and (w[ok] <= 1).all()
