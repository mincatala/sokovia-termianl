"""HB1: BTC intraday reversal on Binance 1 h bars, with taker or maker execution (docs/RESEARCH.md)."""
import numpy as np
import pandas as pd

from . import bt, gate, paths, stats


def bars():
    d = pd.read_parquet(paths.HIST / "binance_btc_1h.parquet").set_index("ts").sort_index()
    return d[~d.index.duplicated()]


def target(d, L):
    """Decision at the close of each bar: -clip(z, -2, 2)/2 with z = L-hour log return / (168 h vol x sqrt L)."""
    lr = np.log(d.c).diff()
    z = np.log(d.c / d.c.shift(L)) / (lr.rolling(168, min_periods=100).std() * np.sqrt(L))
    return (-z.clip(-2, 2) / 2).fillna(0.0)


def simulate(d, tgt, mode, band=0.25, taker_bps=bt.COSTS_BPS["binance_perp"], maker_bps=2.0, offset_bps=2.0):
    """Hourly net returns. tgt[t] is known at the close of bar t and acted on during bar t+1.
    Return of bar t = pos held over bar t x (open t+1 / open t - 1) + fills during bar t, minus fees and funding."""
    o, h, l = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy()
    fund = d.funding.fillna(0.0).to_numpy()
    want = tgt.to_numpy()
    n = len(d)
    pnl, held, cost = np.zeros(n), np.zeros(n), np.zeros(n)
    pos = 0.0
    for t in range(1, n - 1):
        nxt = o[t + 1] / o[t] - 1.0
        goal = want[t - 1]
        dlt = goal - pos if abs(goal - pos) > band else 0.0
        r = pos * nxt
        c = 0.0
        if dlt != 0.0:
            if mode == "taker":
                r += dlt * nxt
                c = abs(dlt) * taker_bps / 1e4
                pos += dlt
            else:
                px = o[t] * (1 - offset_bps / 1e4) if dlt > 0 else o[t] * (1 + offset_bps / 1e4)
                filled = l[t] < px if dlt > 0 else h[t] > px
                if filled:
                    r += dlt * (o[t + 1] / px - 1.0)
                    c = abs(dlt) * maker_bps / 1e4
                    pos += dlt
        r -= pos * fund[t + 1] if fund[t + 1] else 0.0   # settlement at the open of the next bar
        pnl[t], held[t], cost[t] = r - c, pos, c
    idx = d.index
    s = lambda x: pd.Series(x, index=idx)
    return bt.Result(s(pnl), s(pnl + cost), s(cost), s(np.zeros(n)), s(held), 8760)


def excess(res, d):
    """Remove drift: strategy minus its signed average net exposure (known before each bar) x BTC."""
    bh = (d.o.shift(-1) / d.o - 1.0).fillna(0.0)
    e = res.held.expanding().mean().shift(1).fillna(0.0)
    ex = res.pnl - e * bh
    return bt.Result(ex, res.gross, res.cost, res.carry, res.held, res.ppy)


def hb1_btc_intraday_reversal(hid="HB1_btc_intraday_reversal"):
    d = bars()
    results, sig = {}, {}
    for L in (4, 24):
        tg = target(d, L)
        for mode in ("taker", "maker"):
            k = f"L{L}_{mode}"
            results[k], sig[k] = excess(simulate(d, tg, mode), d), (tg, mode)

    def placebo(name):
        tg, mode = sig[name]
        return (lambda s: stats.sharpe(excess(simulate(d, s, mode), d).pnl)), tg

    notes = ("Binance BTCUSDT perp 1 h, 2020-2026. Maker fills need the bar to trade strictly through the quote, so "
             "unfilled orders and adverse selection are in the result. Funding paid at each settlement.")
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=24, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS = {"HB1_btc_intraday_reversal": hb1_btc_intraday_reversal}


def features(d):
    lr = np.log(d.c).diff()
    f = pd.DataFrame(index=d.index)
    for L in (1, 2, 4, 8, 24, 72, 168):
        f[f"ret_{L}h"] = np.log(d.c / d.c.shift(L))
    f["imb_1h"] = d.tbqv / d.qv - 0.5
    f["imb_4h"] = d.tbqv.rolling(4).sum() / d.qv.rolling(4).sum() - 0.5
    f["imb_24h"] = d.tbqv.rolling(24).sum() / d.qv.rolling(24).sum() - 0.5
    f["vol_shock"] = np.log(d.qv / d.qv.rolling(168).median())
    f["rv_24h"] = lr.rolling(24).std()
    f["rv_ratio"] = lr.rolling(24).std() / lr.rolling(168).std()
    f["funding"] = d.funding.replace(0, np.nan).ffill()
    if "oi_btc" in d:
        f["oi_4h"] = np.log(d.oi_btc / d.oi_btc.shift(4))
        f["oi_24h"] = np.log(d.oi_btc / d.oi_btc.shift(24))
    f["range_pos"] = (d.c - d.l.rolling(24).min()) / (d.h.rolling(24).max() - d.l.rolling(24).min())
    f["dist_ma24"] = np.log(d.c / d.c.rolling(24).mean())
    f["ret_today"] = np.log(d.c / d.o.groupby(d.index.floor("D")).transform("first"))
    hr = (d.index.hour + 1) % 24  # the hour being traded next
    f["h_sin"], f["h_cos"] = np.sin(2 * np.pi * hr / 24), np.cos(2 * np.pi * hr / 24)
    f["wd"] = d.index.dayofweek
    return f.replace([np.inf, -np.inf], np.nan)


def wf_forecast(d, f, H, model, first_days=365):
    """Monthly refits on an expanding window. Label = log(open t+1+H / open t+1); a training row is used only if its
    label window ended before the refit time (purge). Returns the out-of-sample forecast per bar (NaN before first fit)."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    y = np.log(d.o.shift(-1 - H) / d.o.shift(-1))
    label_end = d.index + pd.Timedelta(hours=1 + H)
    pred = pd.Series(np.nan, index=d.index)
    starts = pd.date_range(d.index[0] + pd.Timedelta(days=first_days), d.index[-1], freq="MS", tz="UTC")
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else d.index[-1] + pd.Timedelta(hours=1)
        tr = (label_end < s) & y.notna() & f.notna().all(axis=1)
        te = (d.index >= s) & (d.index < e)
        if tr.sum() < 2000 or not te.any():
            continue
        if model == "ridge":
            m = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        else:
            m = HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, min_samples_leaf=200, random_state=0)
        m.fit(f[tr].to_numpy(), y[tr].to_numpy())
        X = f[te]
        ok = X.notna().all(axis=1)
        pred[X.index[ok]] = m.predict(X[ok].to_numpy())
    return pred


def hb2_btc_intraday_model(hid="HB2_btc_intraday_model"):
    d = bars()
    oi = pd.read_parquet(paths.HIST / "binance_btc_oi.parquet").set_index("ts").oi_btc
    d = d.join(oi[~oi.index.duplicated()])
    f = features(d)
    thr = 2 * bt.COSTS_BPS["binance_perp"] / 1e4
    results, sig = {}, {}
    for model in ("ridge", "gbm"):
        for H in (4, 24):
            p = wf_forecast(d, f, H, model)
            tg = (np.sign(p) * (p.abs() > thr)).fillna(0.0)
            k = f"{model}_H{H}"
            results[k], sig[k] = excess(simulate(d, tg, "taker", band=0.5), d), tg
            results[k].pred = p
    first = min(r.pred.first_valid_index() for r in results.values())
    for k in results:   # score only from the first out-of-sample forecast on
        r = results[k]
        results[k] = bt.Result(r.pnl[first:], r.gross[first:], r.cost[first:], r.carry[first:], r.held[first:], r.ppy)

    def placebo(name):
        tg = sig[name]
        return (lambda s: stats.sharpe(excess(simulate(d, s, "taker", band=0.5), d).pnl[first:])), tg

    notes = ("Forecasts are out of sample by construction (monthly refits, purged labels); the gate's walk-forward then "
             "picks among the 4 model x horizon configs. Taker execution at the next open; flat when |forecast| < 14 bp.")
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=24, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB2_btc_intraday_model"] = hb2_btc_intraday_model
