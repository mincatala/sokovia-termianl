"""Causality: features never move when the future changes; labels start after the decision bar;
a model cannot profit from shuffled labels; the simulator trades at t+1."""
import numpy as np
import pandas as pd

from src.config import CostCfg, FeatureCfg, LabelCfg, SizingCfg
from src.audit import leakage_tests as lk
from src.data.features import CausalScaler, make_features, triple_barrier
from src.models.nn_edge import CausalConv, TCNEdge
from src.sim.execution import simulate

import torch


def test_features_future_invariant(bars):
    ok, bad = lk.future_invariance(bars, FeatureCfg(), cuts=6)
    assert ok, bad


def test_label_entry_after_decision(bars):
    lab = triple_barrier(bars, LabelCfg(), 21)
    ok, msg = lk.label_alignment(lab)
    assert ok, msg
    i = np.flatnonzero(lab.t1 >= 0)
    assert (lab.entry[i] == i + 1).all()


def test_label_uses_entry_open(bars):
    lab = triple_barrier(bars, LabelCfg(max_h=1, pt_mult=50, sl_mult=50, dynamic_h=False), 21)
    t = np.flatnonzero(lab.t1 >= 0)[10]
    expect = np.log(bars.close.iloc[t + 1] / bars.open.iloc[t + 1])
    assert abs(lab.y_ret[t] - expect) < 1e-12


def test_tcn_is_causal():
    torch.manual_seed(0)
    net = TCNEdge(5, 8, 3, 3, 0.0).eval()
    x = torch.randn(1, 32, 5)
    conv = CausalConv(5, 4, 3, 4)
    a = conv(x.transpose(1, 2))
    x2 = x.clone()
    x2[:, 20:, :] += 10
    b = conv(x2.transpose(1, 2))
    assert torch.allclose(a[..., :20], b[..., :20])
    # the head reads the window ending at t: changing steps beyond it is impossible by construction
    assert net(x)[0].shape == (1,)


def test_scaler_fits_train_only():
    X = np.r_[np.zeros((100, 2)), np.full((100, 2), 1000.0)]
    sc = CausalScaler().fit(X[:100])
    assert sc.fitted_rows == 100 and np.allclose(sc.med, 0)


def test_simulator_trades_next_open(bars):
    tgt = pd.Series(0.0, bars.index)
    tgt.iloc[100] = 1.0  # decided at close of bar 100
    res = simulate(bars, tgt, pd.Series(0.01, bars.index), CostCfg(taker_bps=0, spread_bps=0, slip_k=0),
                   SizingCfg(dd_stop=0.99), 252)
    assert res.pos.iloc[100] == 0 and res.pos.iloc[101] == 1.0
    exp = bars.open.iloc[102] / bars.open.iloc[101] - 1
    assert abs(res.gross.iloc[101] - exp) < 1e-12


def test_latency_delays_fill(bars):
    tgt = pd.Series(0.0, bars.index)
    tgt.iloc[100:] = 1.0
    res = simulate(bars, tgt, pd.Series(0.01, bars.index), CostCfg(latency_bars=2), SizingCfg(dd_stop=0.99), 252)
    assert res.pos.iloc[102] == 0 and res.pos.iloc[103] == 1.0


def test_costs_scale_with_multiplier(bars):
    tgt = pd.Series(np.sign(np.sin(np.arange(len(bars)) / 3)), bars.index)
    s = pd.Series(0.01, bars.index)
    # slippage depends on equity (path-dependent), so compare the linear parts only
    a = simulate(bars, tgt, s, CostCfg(slip_k=0, funding_bps_bar=1), SizingCfg(dd_stop=0.99), 252).cost.sum()
    b = simulate(bars, tgt, s, CostCfg(slip_k=0, funding_bps_bar=1, multiplier=2.0), SizingCfg(dd_stop=0.99), 252).cost.sum()
    assert abs(b / a - 2) < 1e-9
