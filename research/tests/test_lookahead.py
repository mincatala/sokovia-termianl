"""Guards against the classic backtest bugs. Run: python -m pytest research/tests  (or python research/tests/test_lookahead.py)."""
import gzip
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokoresearch import bt, gate, paths, stats, store  # noqa: E402


def _walk(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n, freq="D", tz="UTC")
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.02, n))), index=idx)


def test_asof_never_sees_the_future():
    bars = pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC")
    sig = pd.DataFrame({"tk": bars + pd.Timedelta(hours=1), "v": [1, 2, 3, 4, 5]})
    got = bt.asof(bars, sig, ["v"])["v"]
    assert np.isnan(got.iloc[0]) and list(got.iloc[1:]) == [1, 2, 3, 4]


def test_same_bar_signal_has_no_edge_after_delay():
    close = _walk()
    ret = close.pct_change()
    pos = np.sign(ret).fillna(0.0)            # known at t: today's move
    r1 = bt.backtest(pos, close, delay=1)       # traded from t to t+1: no edge on a random walk
    assert abs(r1.metrics()["sharpe_ann"]) < 1.0
    r0 = bt.backtest(pos, close, delay=0)       # the bug the convention prevents: huge fake Sharpe
    assert r0.metrics()["sharpe_ann"] > 10


def test_costs_are_charged_on_turnover():
    close = _walk()
    flip = pd.Series(np.where(np.arange(len(close)) % 2, 1.0, -1.0), index=close.index)
    r = bt.backtest(flip, close, cost_bps=10)
    assert abs(r.cost.mean() - 2 * 10 / 1e4) < 1e-9  # a 1 → -1 flip trades 2 units


def test_walk_forward_purges_and_embargoes():
    idx = pd.date_range("2020-01-01", periods=1000, freq="D")
    for tr, te in bt.walk_forward(idx, n_folds=4, horizon=10, embargo=5):
        assert tr.max() < te.min() - 10


def test_gate_rejects_pure_noise():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        old = paths.HYP, paths.FINDINGS, paths.TRIALS
        paths.HYP, paths.FINDINGS, paths.TRIALS = d, d / "f", d / "trials.ndjson"
        try:
            (d / "NOISE.toml").write_text('title = "noise"\nhypothesis = "x"\nrationale = "none"\n', encoding="utf-8")
            close = _walk(2500, 1)
            rng = np.random.default_rng(2)
            res = {f"c{i}": bt.backtest(pd.Series(np.sign(rng.normal(size=len(close))), index=close.index), close, 5) for i in range(12)}
            r = gate.evaluate("NOISE", res, ppy=365)
            assert r["status"] == "rejected", r["why"]
            assert len(paths.TRIALS.read_text().splitlines()) == 12
        finally:
            paths.HYP, paths.FINDINGS, paths.TRIALS = old


def test_deflated_sharpe_penalises_many_trials():
    r = np.random.default_rng(3).normal(0.0005, 0.01, 1500)
    assert stats.deflated_sharpe(r, n_trials=1)["dsr"] > stats.deflated_sharpe(r, list(np.random.default_rng(4).normal(0, 0.03, 200)), 200)["dsr"]


def test_compact_round_trip():
    with tempfile.TemporaryDirectory() as d:
        old = paths.RAW, paths.PQ, paths.HIST
        paths.RAW, paths.PQ, paths.HIST = Path(d) / "raw", Path(d) / "pq", Path(d) / "hist"
        try:
            (paths.RAW / "ctx").mkdir(parents=True)
            f = paths.RAW / "ctx" / "2026-12-20.ndjson.gz"
            with open(f, "ab") as fh:  # two gzip members, as the engine appends them, and a cut last line
                fh.write(gzip.compress(b'{"tk":1,"k":"BTC","mark":1,"funding":0.1,"oi":2,"vol":3,"prev":1}\n'))
                fh.write(gzip.compress(b'{"tk":2,"k":"BTC","mark":2,"funding":0.2,"oi":2,"vol":3,"prev":1}\n{"tk":3,"k"'))
            assert store.compact(verbose=False) == 1
            df = pd.read_parquet(paths.PQ / "ctx" / "2026-12-20.parquet")
            assert list(df.tk) == [1, 2] and list(df.mark) == [1, 2]
        finally:
            paths.RAW, paths.PQ, paths.HIST = old


def test_signal_register_is_tamper_evident_and_scores_once():
    from sokoresearch import signals
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "signals.ndjson"
        signals._append({"kind": "decision", "hid": "HX", "cfg": "c", "bar": "2026-01-02", "pos": {"_": 1.0}, "horizon": 2}, f)
        signals._append({"kind": "decision", "hid": "HX", "cfg": "c", "bar": "2026-01-03", "pos": {"_": -1.0}, "horizon": 2}, f)
        assert signals.verify(f)
        outs = signals.score_rows(signals._rows(f), lambda x: (0.01, 2, True) if x["bar"] == "2026-01-02" else None)
        assert len(outs) == 1 and outs[0]["net"] == 0.01
        for o in outs:
            signals._append(o, f)
        assert signals.score_rows(signals._rows(f), lambda x: (0.01, 2, True)) and \
            all(o["bar"] == "2026-01-03" for o in signals.score_rows(signals._rows(f), lambda x: (0.01, 2, True)))
        lines = f.read_text().splitlines()
        f.write_text("\n".join([lines[0].replace("1.0", "2.0")] + lines[1:]) + "\n")  # edit an old decision
        assert not signals.verify(f)


def test_void_run_frees_only_its_holdout():
    rows = [{"hid": "H", "run": "r1", "holdout_opened": True}, {"hid": "H", "void_run": "r1", "reason": "bug"},
            {"hid": "H", "run": "r2", "cfg": "a", "sr": 0.1, "T": 10}]
    void = {t["void_run"] for t in rows if "void_run" in t}
    assert not any(t.get("holdout_opened") and t.get("run") not in void for t in rows)
    assert [t["sr"] for t in rows if "sr" in t] == [0.1]


def test_hl_copy_no_peek():
    """A wallet's fill at exactly bar time t is not visible to the copier at t (only strictly earlier fills)."""
    import numpy as np
    from sokoresearch import hlcopy as H
    path = (np.array([1000, 2000], dtype=np.int64), np.array([1.0, -2.0]), 0.0)
    assert list(H.pos_at(path, np.array([999, 1000, 1001, 2000, 2001]))) == [0.0, 0.0, 1.0, 1.0, -2.0]


if __name__ == "__main__":
    fails = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            try:
                f(); print("ok  ", k)
            except AssertionError as e:
                fails += 1; print("FAIL", k, e)
    sys.exit(1 if fails else 0)
