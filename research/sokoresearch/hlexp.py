"""HLW hypotheses: Hyperliquid wallets (docs/RESEARCH.md; data in SOKO_DB/hist/hl_wallets)."""
import glob
import itertools
import os

import numpy as np
import pandas as pd

from . import bt, gate, hlcopy as H, paths, stats

ROOT = paths.HIST / "hl_wallets"


def _universe(sub):
    C = H.load_candles(str(ROOT / "candles_1h"))
    P_, T0 = {}, {}
    for f in glob.glob(str(ROOT / sub / "*.json.gz")):
        a = os.path.basename(f)[:-8]
        P_[a], T0[a] = H.positions(H._load(f))
    P, A = H.load_portfolio(str(ROOT / "portfolio"), set(P_))
    fd = pd.read_parquet(paths.HIST / "hl_funding_all.parquet")
    fd["h"] = (fd.ts.astype("int64") // 10**6 // H.HOUR) * H.HOUR
    fund = {c: g.groupby("h").funding.last() for c, g in fd.groupby("coin")}
    return C, P_, T0, P, A, fund


def _result(y, gross):
    gross = gross.reindex(y.index).fillna(0.0)
    return bt.Result(y, y, y * 0, y * 0, gross, 365)


def hlw1_copy_wallets(sub="fills_rnd", hid="HLW1_copy_wallets"):
    C, P_, T0, P, A, fund = _universe(sub)
    btc = H.btc_daily(C)
    grid = list(itertools.product(("usd", "roi", "sharpe"), (4, 12), (5, 10, 20), ("top", "bottom"), (1, 6, 24)))
    results, spec = {}, {}

    def run(cfg, week_map=None):
        how, lb, n, side, k = cfg
        E = H.copy_exposure(P_, T0, P, A, C, how=how, lookback=lb, n=n, k=k, side=side, week_map=week_map,
                            min_av=1e4)
        r = H.exposure_returns(E, C, fund)
        if r.empty:
            return None, None
        y, _ = H.beta_hedge(H.daily(r), btc)
        g = E.abs().sum(axis=1)
        g = g.groupby(pd.to_datetime(g.index, unit="ms", utc=True).floor("D")).mean()
        return y, g

    for cfg in grid:
        y, g = run(cfg)
        if y is None:
            continue
        name = "{}_{}w_n{}_{}_k{}".format(*cfg)
        results[name], spec[name] = _result(y, g), cfg
    idx = pd.DatetimeIndex(sorted(set().union(*[r.pnl.index for r in results.values()])))
    for k in results:   # common calendar: no position = 0 return
        r = results[k]
        results[k] = _result(r.pnl.reindex(idx).fillna(0.0), r.held)

    weeks = P.index

    def placebo(name):
        cfg = spec[name]
        sig = pd.Series(np.arange(len(weeks)), index=weeks)

        def stat(s):
            wm = {weeks[i]: weeks[int(j)] for i, j in enumerate(s.to_numpy())}
            y, _ = run(cfg, wm)
            return stats.sharpe(y) if y is not None else 0.0
        return stat, sig

    notes = ("Universe: 500 random active wallets (not chosen on PnL). Positions rebuilt from each wallet's last "
             "10,000 fills; a wallet is eligible only for weeks its fill window covers. Prices = hourly opens; "
             "returns hedged with a trailing 30-day BTC beta. Placebo = rankings taken from other weeks.")
    return gate.evaluate(hid, results, ppy=365, placebo_fn=placebo, horizon=7, holdout_days=60, n_folds=4, notes=notes)


EXPERIMENTS = {"HLW1_copy_wallets": hlw1_copy_wallets}


def crowd_table(P_, T0, C, k=1, min_w=5):
    """Hourly net/gross notional of the sample per coin, from wallets whose fill window covers that hour."""
    t_all = np.unique(np.concatenate([ts for ts, _ in C.values()]))
    t_all = t_all[t_all >= min(v for v in T0.values() if v)]
    net = pd.DataFrame(0.0, index=t_all, columns=sorted(C))
    gross, cnt = net.copy(), net.copy()
    for a, paths_a in P_.items():
        if T0[a] is None:
            continue
        for c, path in paths_a.items():
            if c not in C:
                continue
            t = t_all[t_all - k * H.HOUR >= T0[a]]
            if not len(t):
                continue
            ts, px = C[c]
            pp = px[np.clip(np.searchsorted(ts, t, side="right") - 1, 0, None)]
            x = H.pos_at(path, t - k * H.HOUR) * pp
            net.loc[t, c] += x
            gross.loc[t, c] += np.abs(x)
            cnt.loc[t, c] += (x != 0)
    return (net / gross.where(cnt >= min_w)).dropna(how="all", axis=1)


def hlw2_crowd_contrarian(sub="fills_rnd", hid="HLW2_crowd_contrarian"):
    C, P_, T0, P, A, fund = _universe(sub)
    btc = None
    results, sig = {}, {}

    def book(X, q, sign):
        r = X.rank(axis=1, pct=True)
        long_ = (r <= q).astype(float)
        short = (r > 1 - q).astype(float)
        w = sign * (long_.div(long_.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
                    - short.div(short.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)) * 0.5
        hold = w.iloc[::24].reindex(w.index).ffill()       # rebalance every 24 h
        return hold

    for k in (1, 6):
        X = crowd_table(P_, T0, C, k=k)
        X = X[X.notna().sum(axis=1) >= 10]
        for q, qn in ((1 / 3, "tercile"), (0.2, "quintile")):
            for sign, sn in ((1.0, "fade"), (-1.0, "follow")):
                E = book(X, q, sign)
                r = H.exposure_returns(E, C, fund)
                y = H.daily(r)
                g = E.abs().sum(axis=1)
                g = g.groupby(pd.to_datetime(g.index, unit="ms", utc=True).floor("D")).mean()
                name = f"{qn}_k{k}_{sn}"
                results[name], sig[name] = _result(y, g), (X, q, sign)

    def placebo(name):
        X, q, sign = sig[name]
        rows = pd.Series(np.arange(len(X)), index=X.index)

        def stat(s):
            Xs = pd.DataFrame(X.to_numpy()[s.to_numpy().astype(int)], index=X.index, columns=X.columns)
            return stats.sharpe(H.daily(H.exposure_returns(book(Xs, q, sign), C, fund)))
        return stat, rows

    notes = ("Crowd = 500 random active wallets; a wallet's positions count only inside its fill window. Dollar neutral, "
             "rebalanced every 24 h at hourly opens; costs and funding included.")
    return gate.evaluate(hid, results, ppy=365, placebo_fn=placebo, horizon=1, holdout_days=60, n_folds=4, notes=notes)


EXPERIMENTS["HLW2_crowd_contrarian"] = hlw2_crowd_contrarian
