"""The statistics behave on known cases and the Gatekeeper refuses what it should."""
import numpy as np

from src.audit import stats_tests as st
from src.config import GateCfg
from src import ledger


def test_noise_is_not_significant():
    r = np.random.default_rng(1).normal(0, 0.01, 1500)
    assert st.boot_p(r, B=500) > 0.05
    d, _ = st.dsr(r, list(np.random.default_rng(2).normal(0, 0.5, 50)), 252)
    assert d < 0.95


def test_strong_signal_is_significant():
    r = np.random.default_rng(1).normal(0.002, 0.01, 1500)
    assert st.boot_p(r, B=500) < 0.01
    assert st.psr(r) > 0.99


def test_pbo_high_for_noise_variants():
    vals = [st.pbo(np.random.default_rng(s).normal(0, 1, (400, 20)), S=8) for s in range(16)]
    assert 0.35 < np.mean(vals) < 0.65  # pure noise: the IS winner is a coin flip OOS


def test_pbo_low_for_real_skill():
    rng = np.random.default_rng(0)
    M = rng.normal(0, 1, (400, 20))
    M[:, 3] += 0.4  # one variant truly better
    assert st.pbo(M, S=8) < 0.1


def test_gatekeeper_rejects_leaky_control():
    ev = dict(sharpe=2.0, trades=500, shuffle_sharpe=1.5, sharpe_cost2=1.5, dsr=0.99, pbo=0.1, boot_p=0.001,
              perm_p=0.001, spa_p=0.01, pos_sub=1.0, n_trials=3)
    v, why = st.gatekeeper(ev, GateCfg())
    assert v == "REJECT" and any("shuffled" in w for w in why)


def test_gatekeeper_quarantines_soft_fail():
    ev = dict(sharpe=1.0, trades=500, shuffle_sharpe=0.0, sharpe_cost2=0.8, dsr=0.80, pbo=0.1, boot_p=0.01,
              perm_p=0.01, spa_p=0.01, pos_sub=1.0, n_trials=30)
    assert st.gatekeeper(ev, GateCfg())[0] == "QUARANTINE"


def test_ledger_chain(tmp_path):
    p = tmp_path / "l.jsonl"
    ledger.append({"kind": "trial", "family": "f", "metrics": {"sharpe": 0.1}}, p)
    ledger.append({"kind": "trial", "family": "f", "metrics": {"sharpe": 0.2}}, p)
    assert ledger.verify(p) == (True, 2)
    txt = p.read_text().replace('"sharpe": 0.2', '"sharpe": 0.9')
    p.write_text(txt)
    assert ledger.verify(p)[0] is False
