"""FX2 · FX brain: one composite G10 currency score traded as crosses with stop, target and time limit.

    python -m sokoresearch test FX2_fx_brain     → the gate
    python -m sokoresearch fx2 trades [cfg]      → findings/FX2_trades.csv (every simulated trade, with its thesis)

Point in time: features on day t use data known by t (REER 75 days after its month starts, CFTC at its release
time `tk`), the trade enters at the H.10 noon fix of t+1, stops and targets are checked at each later fix.
"""
import itertools

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats
from .fx1 import CCYS, load

COST = 3.0
REER = {"USD": "US", "EUR": "XM", "GBP": "GB", "JPY": "JP", "CHF": "CH", "CAD": "CA", "AUD": "AU", "NOK": "NO", "SEK": "SE"}
COT = {"EUR": "EUR", "JPY": "JPY", "CHF": "CHF", "CAD": "CAD", "AUD": "AUD", "GBP": "GBP"}
COMPOS = {"ALL5": ["carry", "repr", "trend", "value", "pos"], "RATES": ["carry", "repr"],
          "MACRO": ["carry", "repr", "value"], "NOCOT": ["carry", "repr", "trend", "value"]}
EXITS = {"s1t15": (1.0, 1.5), "s1t2": (1.0, 2.0), "time": (None, None)}
EVERY, HOLD, SLOTS, VOL = 5, 20, 4, 0.10


def _reer(idx):
    out = {}
    for c, k in REER.items():
        d = pd.read_csv(paths.HIST / f"RB{k}BIS.csv")
        d.columns = ["date", "v"]
        d["date"] = pd.to_datetime(d["date"]) + pd.Timedelta(days=75)  # BIS publishes mid next month
        s = np.log(pd.to_numeric(d.set_index("date").v, errors="coerce"))
        dev = s - s.rolling(120, min_periods=60).mean()
        out[c] = -dev.reindex(dev.index.union(idx)).ffill().reindex(idx)
    return pd.DataFrame(out)


def _cot(idx):
    c = pd.read_parquet(paths.HIST / "cftc_legacy.parquet")
    out = {}
    for ccy, m in COT.items():
        d = c[c.mkt == m].copy()
        d["x"] = d.nc_net / d.oi
        d["z"] = (d.x - d.x.rolling(156, min_periods=52).mean()) / d.x.rolling(156, min_periods=52).std()
        t = pd.to_datetime(d.tk).dt.tz_convert(None).dt.normalize() + pd.Timedelta(days=1)  # known after Friday 15:30 ET
        s = pd.Series(-d.z.values, index=t).groupby(level=0).last()
        out[ccy] = s.reindex(s.index.union(idx)).ffill().reindex(idx)
    return pd.DataFrame(out).reindex(columns=CCYS)


def features():
    usd, y2, pol = load()
    lu = np.log(usd)
    ix = lu.sub(lu.mean(axis=1), axis=0)  # equal-weighted currency index
    dix = ix.diff()
    trend = (ix - ix.shift(126)) / (dix.rolling(126, min_periods=60).std() * np.sqrt(126))
    raw = {"carry": pol, "repr": (y2 - y2.shift(20)) * 100, "trend": trend, "value": _reer(usd.index), "pos": _cot(usd.index)}
    rk = {}
    for k, v in raw.items():
        r = v.rank(axis=1, pct=True)
        n = v.notna().sum(axis=1)
        rk[k] = r.sub(r.mean(axis=1), axis=0).where(n >= 4)  # centred cross-sectional rank, needs ≥ 4 currencies
    return usd, pol, rk


def score(rk, comp):
    S = sum(rk[k].fillna(0.0) for k in comp)
    N = sum(rk[k].notna().astype(float) for k in comp)
    return (S / N.replace(0, np.nan)).where(N >= max(1, len(comp) - 1))


def simulate(usd, pol, S, stop, target, log=False, rk=None, comp=None):
    """Weekly entries, up to SLOTS trades open, each sized to VOL / sqrt(SLOTS) annual risk."""
    lp = np.log(usd)
    dl = lp.diff()
    vol = dl.rolling(63, min_periods=40)
    idx = usd.index
    T = len(idx)
    pnl, gross, cst, car, held = (np.zeros(T) for _ in range(5))
    open_, trades = [], []
    Sv = S.values
    cols = list(S.columns)
    sig_d = {}
    for t in range(T - 1):
        # 1) mark open trades from fix t to fix t+1 (positions entered at fix t earn from t+1)
        still = []
        for tr in open_:
            a, b = tr["a"], tr["b"]
            r = dl[a].iat[t + 1] - dl[b].iat[t + 1]
            if not np.isfinite(r):
                r = 0.0
            c = (pol[a].iat[t] - pol[b].iat[t]) / 100 / 252 if np.isfinite(pol[a].iat[t] - pol[b].iat[t]) else 0.0
            gross[t + 1] += tr["w"] * r
            car[t + 1] += tr["w"] * c
            held[t + 1] += tr["w"]
            tr["cum"] += r
            tr["n"] += 1
            u = tr["cum"] / tr["s20"]
            why = "stop" if stop is not None and u <= -stop else "target" if target is not None and u >= target else "time" if tr["n"] >= HOLD else None
            if why:
                cst[t + 1] += tr["w"] * COST / 1e4
                if log:
                    trades.append({**{k: tr[k] for k in ("entry", "a", "b", "thesis", "s20", "px0")}, "exit": idx[t + 1], "why": why,
                                   "days": tr["n"], "ret_bp": tr["cum"] * 1e4, "R": u / (stop or 1.0)})
            else:
                still.append(tr)
        open_ = still
        # 2) new decision at fix t, entry at fix t+1
        if t % EVERY or len(open_) >= SLOTS:
            continue
        row = Sv[t]
        ok = np.isfinite(row)
        if ok.sum() < 4:
            continue
        hi, lo = cols[int(np.nanargmax(np.where(ok, row, -np.inf)))], cols[int(np.nanargmin(np.where(ok, row, np.inf)))]
        if any(o["a"] == hi and o["b"] == lo for o in open_):
            continue
        sd = (dl[hi] - dl[lo]).iloc[max(0, t - 62):t + 1].std()
        if not np.isfinite(sd) or sd <= 0:
            continue
        w = VOL / np.sqrt(SLOTS) / (sd * np.sqrt(252))
        cst[t + 1] += w * COST / 1e4
        th = ""
        if log and rk is not None:
            th = "; ".join(f"{k} {rk[k][hi].iat[t]:+.2f}/{rk[k][lo].iat[t]:+.2f}" for k in comp if np.isfinite(rk[k][hi].iat[t]) or np.isfinite(rk[k][lo].iat[t]))
        open_.append({"a": hi, "b": lo, "w": w, "cum": 0.0, "n": 0, "s20": sd * np.sqrt(20), "entry": idx[t + 1],
                      "thesis": th, "px0": float(usd[hi].iat[t + 1] / usd[lo].iat[t + 1])})
        sig_d[idx[t]] = (hi, lo)
    s = lambda x: pd.Series(x, index=idx)
    net = s(gross - cst + car)
    first = S.dropna(how="all").index.min()
    k = idx >= first
    res = bt.Result(net[k], s(gross)[k], s(cst)[k], s(car)[k], s(held)[k], 252, pd.Series(sig_d))
    return (res, pd.DataFrame(trades)) if log else res


def experiment():
    usd, pol, rk = features()
    results, cfg = {}, {}
    for (cn, comp), (en, (st, tg)) in itertools.product(COMPOS.items(), EXITS.items()):
        k = f"{cn}_{en}"
        cfg[k] = (comp, st, tg)
        results[k] = simulate(usd, pol, score(rk, comp), st, tg)

    def placebo(name):
        comp, st, tg = cfg[name]
        S = score(rk, comp)
        rows = pd.Series(np.arange(len(S)), index=S.index)

        def stat(p):
            P = pd.DataFrame(S.values[p.to_numpy()], index=S.index, columns=S.columns)
            return stats.sharpe(simulate(usd, pol, P, st, tg).pnl)
        return stat, rows
    return gate.evaluate("FX2_fx_brain", results, ppy=252, placebo_fn=placebo, horizon=HOLD, holdout_days=365,
                         notes=f"{len(CCYS)} currencies; weekly top-vs-bottom cross, ≤ {SLOTS} open, {VOL:.0%} annual risk overall, "
                               f"stop/target in 20-session σ of the cross, {HOLD}-session limit, {COST} bp a side, policy-rate carry. "
                               "Features: policy rate, Δ20 2y, 126d index trend/σ, −BIS REER vs 10y mean (+75 d), −CFTC NC net/OI z 3y (release time).")


def main(argv):
    usd, pol, rk = features()
    name = argv[1] if len(argv) > 1 else "ALL5_s1t2"
    cn, en = name.split("_", 1)
    st, tg = EXITS[en]
    res, tr = simulate(usd, pol, score(rk, COMPOS[cn]), st, tg, log=True, rk=rk, comp=COMPOS[cn])
    out = paths.FINDINGS / "FX2_trades.csv"
    tr.to_csv(out, index=False)
    print(name, res.metrics())
    print(tr.groupby("why").agg(n=("R", "size"), avgR=("R", "mean"), bp=("ret_bp", "mean")))
    print("hit", (tr.ret_bp > 0).mean(), "trades", len(tr))
    return tr
