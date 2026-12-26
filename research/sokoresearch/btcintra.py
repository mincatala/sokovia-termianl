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


def indicators(d):
    c, h, l = d.c, d.h, d.l
    ema = lambda x, n: x.ewm(span=n, adjust=False).mean()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    dl = c.diff()
    up, dn = dl.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-dl.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn)
    m = ema(c, 12) - ema(c, 26)
    hist = m - ema(m, 9)
    vb, tp = d.qv / c, (h + l + c) / 3
    day = d.index.floor("D")
    svwap = (tp * vb).groupby(day).cumsum() / vb.groupby(day).cumsum()
    bz = (c - c.rolling(20).mean()) / c.rolling(20).std()
    hu, ld = h.diff(), -l.diff()
    pdm, ndm = hu.where((hu > ld) & (hu > 0), 0.0), ld.where((ld > hu) & (ld > 0), 0.0)
    pdi = 100 * pdm.ewm(alpha=1 / 14, adjust=False).mean() / atr
    ndi = 100 * ndm.ewm(alpha=1 / 14, adjust=False).mean() / atr
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=1 / 14, adjust=False).mean()
    return pd.DataFrame({"rsi": rsi, "hist": hist, "vw": c - svwap, "bz": bz, "adx": adx})


def ta_positions(I, logic, H):
    """Position decided at each close (acted on next open)."""
    n = len(I)
    rsi, hist, vw, bz, adx = (I[k].to_numpy() for k in ("rsi", "hist", "vw", "bz", "adx"))
    pos = np.zeros(n)
    cur, left, kind = 0.0, 0, None
    for t in range(n):
        if not np.isfinite(adx[t]) or not np.isfinite(bz[t]):
            continue
        mom_ok = logic == "M" or (logic == "MR" and adx[t] > 25)
        rev_ok = (logic == "R" and adx[t] < 20) or (logic == "MR" and adx[t] < 20)
        sig = 0.0
        if mom_ok:
            if rsi[t] > 70 and vw[t] > 0 and hist[t] > 0:
                sig = 1.0
            elif rsi[t] < 30 and vw[t] < 0 and hist[t] < 0:
                sig = -1.0
            if sig:
                cur, left, kind = sig, H, "M"
        if not sig and rev_ok:
            if bz[t] > 2:
                sig = -1.0
            elif bz[t] < -2:
                sig = 1.0
            if sig:
                cur, left, kind = sig, H, "R"
        if not sig and cur:
            left -= 1
            if left <= 0 or (kind == "R" and np.sign(bz[t]) == cur):   # reversion exits when z crosses 0
                cur, kind = 0.0, None
        pos[t] = cur
    return pd.Series(pos, index=I.index)


def hb3_btc_ta_logic(hid="HB3_btc_ta_logic"):
    d = bars()
    I = indicators(d)
    results, sig = {}, {}
    for logic, H in (("M", 8), ("R", 8), ("MR", 8), ("MR", 4)):
        tg = ta_positions(I, logic, H)
        k = f"{logic}_H{H}"
        results[k], sig[k] = excess(simulate(d, tg, "taker", band=0.5), d), tg

    def placebo(name):
        tg = sig[name]
        return (lambda s: stats.sharpe(excess(simulate(d, s, "taker", band=0.5), d).pnl)), tg

    notes = "Rules fixed before the test; taker execution at the next open; funding at each settlement."
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=8, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB3_btc_ta_logic"] = hb3_btc_ta_logic


def drift_exposure(d, cfg):
    lr = np.log(d.c).diff()
    if cfg in ("VT24", "VT168"):
        hl = 24 if cfg == "VT24" else 168
        vol = np.sqrt((lr ** 2).ewm(halflife=hl, min_periods=48).mean() * 8760)
        return (0.5 / vol).clip(upper=2.0).fillna(0.0)
    rv = lr.rolling(24).std()
    high = rv > rv.rolling(8760, min_periods=2000).quantile(0.8)
    if cfg == "REG":
        return (~high).astype(float).where(rv.rolling(8760, min_periods=2000).count() >= 2000, 0.0)
    # BAND
    tp, vb = (d.h + d.l + d.c) / 3, d.qv / d.c
    day = d.index.floor("D")
    vw = (tp * vb).groupby(day).cumsum() / vb.groupby(day).cumsum()
    dev = d.c - vw
    sd = dev.groupby(day).transform(lambda s: s.expanding(4).std())
    c, v, s, hi = d.c.to_numpy(), vw.to_numpy(), sd.to_numpy(), high.to_numpy()
    pos, cur, age = np.zeros(len(d)), 0.0, 0
    for t in range(len(d)):
        if cur:
            age += 1
            if c[t] > v[t] or age >= 24:
                cur = 0.0
        elif np.isfinite(s[t]) and s[t] > 0 and not hi[t] and c[t] < v[t] - 1.5 * s[t]:
            cur, age = 1.0, 0
        pos[t] = cur
    return pd.Series(pos, index=d.index)


def excess_abs(res, d):
    """House timing benchmark for long-only: minus average exposure before each bar x BTC."""
    bh = (d.o.shift(-1) / d.o - 1.0).fillna(0.0)
    e = res.held.abs().expanding().mean().shift(1).fillna(0.0)
    return bt.Result(res.pnl - e * bh, res.gross, res.cost, res.carry, res.held, res.ppy)


def hb4_btc_drift_vol_regime(hid="HB4_btc_drift_vol_regime"):
    d = bars()
    results, sig = {}, {}
    for cfg in ("VT24", "VT168", "REG", "BAND"):
        tg = drift_exposure(d, cfg)
        results[cfg], sig[cfg] = excess_abs(simulate(d, tg, "taker", band=0.25), d), tg
    start = pd.Timestamp("2021-01-01", tz="UTC")   # REG needs a year of history; same window for all
    results = {k: bt.Result(r.pnl[start:], r.gross[start:], r.cost[start:], r.carry[start:], r.held[start:], r.ppy) for k, r in results.items()}

    def placebo(name):
        tg = sig[name]
        return (lambda s: stats.sharpe(excess_abs(simulate(d, s, "taker", band=0.25), d).pnl[start:])), tg

    notes = "Long-only, scored against BTC at the strategy's own past average exposure, so the drift itself earns nothing."
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=24, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB4_btc_drift_vol_regime"] = hb4_btc_drift_vol_regime


def ny_positions(d, theta, sym):
    lr = np.log(d.c).diff()
    sig = lr.rolling(168, min_periods=100).std().to_numpy()
    et = d.index.tz_convert("America/New_York")
    hr, day, wd = et.hour.to_numpy(), et.date, et.dayofweek.to_numpy()
    o, c = d.o.to_numpy(), d.c.to_numpy()
    pos = np.zeros(len(d))
    t = 0
    n = len(d)
    while t < n:
        if hr[t] == 9 and wd[t] < 5:
            o9, dd = o[t], day[t]
            side = 0.0
            j = t + 1
            while j < n and day[j] == dd and hr[j] < 16:
                if side == 0.0 and 10 <= hr[j] <= 13 and np.isfinite(sig[j]):
                    D = np.log(c[j] / o9) / (sig[j] * np.sqrt(hr[j] + 1 - 9))
                    if D <= -theta:
                        side = -1.0
                    elif sym and D >= theta:
                        side = 1.0
                pos[j] = side          # decided at close j, held over bar j+1 (via simulate's delay)
                j += 1
            # the 15:00 ET bar's decision must already be flat so the position is closed at the 16:00 open
            k = j - 1
            if k >= 0 and day[k] == dd and hr[k] == 15:
                pos[k] = 0.0
            t = j
        else:
            t += 1
    return pd.Series(pos, index=d.index)


def hb5_btc_ny_downside_continuation(hid="HB5_btc_ny_downside_continuation"):
    d = bars()
    results, sig = {}, {}
    for theta in (1.5, 2.0):
        for sym in (False, True):
            tg = ny_positions(d, theta, sym)
            k = f"th{theta}_{'sym' if sym else 'down'}"
            results[k], sig[k] = excess(simulate(d, tg, "taker", band=0.5), d), tg

    def placebo(name):
        tg = sig[name]
        return (lambda s: stats.sharpe(excess(simulate(d, s, "taker", band=0.5), d).pnl)), tg

    notes = "Event rule fixed from the 25 Dec NY-session study; entry next open after the trigger, exit at the 16:00 ET open."
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=5, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB5_btc_ny_downside_continuation"] = hb5_btc_ny_downside_continuation


def alt_bars(sym, root=None):
    root = root or paths.HIST
    k = pd.read_parquet(root / "binance_alt_1h.parquet")
    f = pd.read_parquet(root / "binance_alt_funding.parquet")
    k = k[k.sym == sym].set_index("ts").sort_index()
    k = k[~k.index.duplicated()][["o", "h", "l", "c", "qv", "tbqv"]]
    fr = f[f.sym == sym].groupby("ts").f.last()
    k["funding"] = fr.reindex(k.index).fillna(0.0)
    return k


ALTS = ("ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT")


def hb6_alt_continuation(hid="HB6_alt_continuation"):
    D = {s: alt_bars(s) for s in ALTS}
    idx = sorted(set().union(*[d.index for d in D.values()]))
    idx = pd.DatetimeIndex(idx)
    rules = {"M_H8": lambda d: ta_positions(indicators(d), "M", 8), "NYD": lambda d: ny_positions(d, 2.0, False)}
    cost = 8.0
    results, sig = {}, {}

    def port(pos_by_coin):
        parts = []
        for s, d in D.items():
            r = excess(simulate(d, pos_by_coin[s], "taker", band=0.5, taker_bps=cost), d)
            parts.append(r.pnl.reindex(idx).fillna(0.0) / len(D))
        return sum(parts)

    for name, fn in rules.items():
        P = {s: fn(d) for s, d in D.items()}
        pnl = port(P)
        held = sum(P[s].abs().reindex(idx).fillna(0.0) for s in D) / len(D)
        results[name], sig[name] = bt.Result(pnl, pnl, pnl * 0, pnl * 0, held, 8760), P

    def placebo(name):
        P = sig[name]
        n = len(idx)
        key = pd.Series(np.arange(n), index=idx)

        def stat(s):
            k = int(s.iloc[0])   # the shift applied by placebo_p
            Q = {c: pd.Series(np.roll(P[c].reindex(idx).fillna(0.0).to_numpy(), k), index=idx).reindex(D[c].index) for c in D}
            return stats.sharpe(port(Q))
        return stat, key

    notes = "Rules and parameters frozen exactly as on BTC (HB3 M_H8, HB5 down-only 2 sigma); five coins equal weight."
    return gate.evaluate(hid, results, ppy=8760, placebo_fn=placebo, horizon=8, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB6_alt_continuation"] = hb6_alt_continuation


def hb7_exchange_supply_swing(hid="HB7_exchange_supply_swing"):
    cm = pd.read_parquet(paths.HIST / "cm_onchain.parquet")
    fb = pd.read_parquet(paths.HIST / "binance_btc_1h.parquet").set_index("ts").funding
    fa = pd.read_parquet(paths.HIST / "binance_alt_funding.parquet")
    fund = {"btc": fb.fillna(0.0).groupby(fb.index.floor("D")).sum(),
            "eth": fa[fa.sym == "ETHUSDT"].groupby(fa[fa.sym == "ETHUSDT"].ts.dt.floor("D")).f.sum()}
    data = {}
    for a, g in cm.groupby("asset"):
        g = g.set_index("ts").sort_index()
        g = g[g.index >= "2015-08-01"]
        data[a] = g
    idx = data["btc"].index.intersection(data["eth"].index)
    results, sig = {}, {}

    def run(L, R, lo, shift=None):
        parts, helds = [], []
        for a, g in data.items():
            g = g.reindex(idx)
            px = g.PriceUSD
            ch = np.log(g.SplyExNtv / g.SplyExNtv.shift(L))
            z = -ch / ch.rolling(365, min_periods=180).std()
            if shift is not None:
                z = pd.Series(np.roll(z.to_numpy(), shift), index=z.index)
            p = (z / 2).clip(-1, 1)
            if lo:
                p = p.clip(lower=0)
            p = p.iloc[::R].reindex(idx).ffill().fillna(0.0)
            carry = fund[a].reindex(idx).fillna(0.0)   # bt.backtest charges held x carry: longs pay positive funding
            r = bt.backtest(p, px, cost_bps=7.0, carry=carry, delay=2, ppy=365)
            ret = px.pct_change().fillna(0.0)
            e = r.held.abs() if lo else r.held
            ex = r.pnl - e.expanding().mean().shift(1).fillna(0.0) * ret
            parts.append(ex / 2)
            helds.append(r.held.abs() / 2)
        pnl = sum(parts)
        return bt.Result(pnl, pnl, pnl * 0, pnl * 0, sum(helds), 365)

    for L, R in ((7, 5), (30, 20)):
        for lo in (False, True):
            k = f"L{L}_R{R}_{'LO' if lo else 'LS'}"
            results[k], sig[k] = run(L, R, lo), (L, R, lo)

    def placebo(name):
        L, R, lo = sig[name]
        key = pd.Series(np.arange(len(idx)), index=idx)
        return (lambda s: stats.sharpe(run(L, R, lo, shift=int(s.iloc[0])).pnl)), key

    notes = ("Coin Metrics community data; exchange labels are revised retroactively (see caveat), so a pass must be "
             "confirmed on live flash data. Prices = Coin Metrics daily reference rate.")
    return gate.evaluate(hid, results, ppy=365, placebo_fn=placebo, horizon=20, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB7_exchange_supply_swing"] = hb7_exchange_supply_swing


def daily_perps():
    """Daily closes and funding for BTC and the five alts (Binance perps)."""
    out = {}
    b = bars()
    out["BTCUSDT"] = (b.c.groupby(b.index.floor("D")).last(), b.funding.fillna(0.0).groupby(b.index.floor("D")).sum())
    for s in ALTS:
        d = alt_bars(s)
        out[s] = (d.c.groupby(d.index.floor("D")).last(), d.funding.groupby(d.index.floor("D")).sum())
    return out


def hb8_crypto_tsmom_ls(hid="HB8_crypto_tsmom_ls"):
    P = daily_perps()
    idx = pd.DatetimeIndex(sorted(set().union(*[c.index for c, _ in P.values()])))
    results, sig = {}, {}

    def run(L, ls, shift=None):
        parts, helds, n = [], [], len(P)
        for s, (c, fr) in P.items():
            c = c.reindex(idx)
            lr = np.log(c).diff()
            m = np.sign(np.log(c / c.shift(L)))
            if shift is not None:
                m = pd.Series(np.roll(m.to_numpy(), shift), index=idx)
            if not ls:
                m = m.clip(lower=0)
            vol = lr.rolling(60, min_periods=40).std() * np.sqrt(365)
            p = (m * (0.4 / vol).clip(upper=2.0)).where(c.notna().rolling(90).sum() >= 90)
            p = p.iloc[::5].reindex(idx).ffill().fillna(0.0)
            r = bt.backtest(p, c.ffill(), cost_bps=7.0 if s == "BTCUSDT" else 8.0, carry=fr.reindex(idx).fillna(0.0), delay=1, ppy=365)
            ret = c.ffill().pct_change().fillna(0.0)
            ex = r.pnl - r.held.expanding().mean().shift(1).fillna(0.0) * ret
            parts.append(ex.reindex(idx).fillna(0.0) / n)
            helds.append(r.held.abs().reindex(idx).fillna(0.0) / n)
        pnl = sum(parts)
        start = pnl.ne(0).idxmax()
        return bt.Result(pnl[start:], pnl[start:], pnl[start:] * 0, pnl[start:] * 0, sum(helds)[start:], 365)

    for L in (30, 90):
        for ls in (True, False):
            k = f"L{L}_{'LS' if ls else 'LF'}"
            results[k], sig[k] = run(L, ls), (L, ls)
    common = max(r.pnl.index[0] for r in results.values())
    results = {k: bt.Result(r.pnl[common:], r.gross[common:], r.cost[common:], r.carry[common:], r.held[common:], 365) for k, r in results.items()}

    def placebo(name):
        L, ls = sig[name]
        key = pd.Series(np.arange(len(idx)), index=idx)
        return (lambda s: stats.sharpe(run(L, ls, shift=int(s.iloc[0])).pnl[common:])), key

    notes = "Six Binance perps, equal risk; signals at the daily close, traded at the next close; funding included."
    return gate.evaluate(hid, results, ppy=365, placebo_fn=placebo, horizon=20, holdout_days=365, n_folds=5, notes=notes)


EXPERIMENTS["HB8_crypto_tsmom_ls"] = hb8_crypto_tsmom_ls


def hb9_crypto_rates_filter(hid="HB9_crypto_rates_filter"):
    cm = pd.read_parquet(paths.HIST / "cm_onchain.parquet")
    fd = pd.read_parquet(paths.HIST / "fred_daily.parquet")
    days = pd.date_range(pd.Timestamp("2015-08-08", tz="UTC"), cm.ts.max(), freq="D")
    y2 = fd[fd.sid == "DGS2"].set_index("ts").v.sort_index().reindex(days).ffill()
    fb = pd.read_parquet(paths.HIST / "binance_btc_1h.parquet").set_index("ts").funding.fillna(0.0)
    fa = pd.read_parquet(paths.HIST / "binance_alt_funding.parquet")
    fe = fa[fa.sym == "ETHUSDT"]
    fund = {"btc": fb.groupby(fb.index.floor("D")).sum(), "eth": fe.groupby(fe.ts.dt.floor("D")).f.sum()}
    px = {a: g.set_index("ts").PriceUSD.sort_index().reindex(days).ffill() for a, g in cm.groupby("asset")}
    results, sig = {}, {}

    def run(L, shift=None):
        ok = (y2.diff(L) <= 0.10).astype(float).shift(1)   # DGS2 of D known on D+1
        if shift is not None:
            ok = pd.Series(np.roll(ok.to_numpy(), shift), index=days)
        p = ok.iloc[::5].reindex(days).ffill().fillna(0.0)
        parts, helds = [], []
        for a in ("btc", "eth"):
            r = bt.backtest(p, px[a], cost_bps=7.0, carry=fund[a].reindex(days).fillna(0.0), delay=1, ppy=365)
            ret = px[a].pct_change().fillna(0.0)
            parts.append((r.pnl - r.held.abs().expanding().mean().shift(1).fillna(0.0) * ret) / 2)
            helds.append(r.held / 2)
        pnl = sum(parts)
        return bt.Result(pnl, pnl, pnl * 0, pnl * 0, sum(helds), 365)

    for L in (20, 60):
        results[f"L{L}"], sig[f"L{L}"] = run(L), L

    def placebo(name):
        key = pd.Series(np.arange(len(days)), index=days)
        return (lambda s: stats.sharpe(run(sig[name], shift=int(s.iloc[0])).pnl)), key

    return gate.evaluate(hid, results, ppy=365, placebo_fn=placebo, horizon=5, holdout_days=365, n_folds=5,
                         notes="Flat when the 2-year yield rose more than 10 bp over L days; DGS2 used one day late.")


EXPERIMENTS["HB9_crypto_rates_filter"] = hb9_crypto_rates_filter


def swing_panel(P):
    """Daily feature panel for the six perps (row = coin x day), features known at the close of the day."""
    closes = pd.DataFrame({s: c for s, (c, _) in P.items()})
    m30 = np.log(closes / closes.shift(30))
    rank30 = m30.rank(axis=1, pct=True)
    btc30 = m30["BTCUSDT"]
    rows = []
    for s, (c, fr) in P.items():
        c = c.reindex(closes.index)
        lr = np.log(c).diff()
        dl = c.diff()
        up, dn = dl.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-dl.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        f = pd.DataFrame({
            "r1": lr, "r7": np.log(c / c.shift(7)), "r30": m30[s], "r90": np.log(c / c.shift(90)),
            "vol30": lr.rolling(30).std(), "vratio": lr.rolling(7).std() / lr.rolling(90).std(),
            "d50": np.log(c / c.rolling(50).mean()), "d200": np.log(c / c.rolling(200).mean()),
            "rsi": 100 - 100 / (1 + up / dn), "dd90": np.log(c / c.rolling(90).max()),
            "fund7": fr.reindex(closes.index).fillna(0.0).rolling(7).sum(), "btc30": btc30, "rank30": rank30[s],
        })
        f["y"] = np.log(c.shift(-6) / c.shift(-1))   # next 5 days from the next close (trade at the close of D+1)
        f["coin"] = s
        rows.append(f)
    X = pd.concat(rows).replace([np.inf, -np.inf], np.nan)
    return X


GBM_FEATS = ["r1", "r7", "r30", "r90", "vol30", "vratio", "d50", "d200", "rsi", "dd90", "fund7", "btc30", "rank30"]
GBM_SPLIT = pd.Timestamp("2024-01-01", tz="UTC")


def gbm_forecasts(P):
    from sklearn.ensemble import HistGradientBoostingRegressor
    X = swing_panel(P)
    label_end = X.index + pd.Timedelta(days=6)
    tr = (label_end < GBM_SPLIT) & X[GBM_FEATS + ["y"]].notna().all(axis=1)
    m = HistGradientBoostingRegressor(max_depth=3, max_iter=300, learning_rate=0.03, min_samples_leaf=100, random_state=0)
    m.fit(X.loc[tr, GBM_FEATS].to_numpy(), X.loc[tr, "y"].to_numpy())
    ok = X[GBM_FEATS].notna().all(axis=1)
    X["pred"] = np.nan
    X.loc[ok, "pred"] = m.predict(X.loc[ok, GBM_FEATS].to_numpy())
    return X, m


def gbm_book(P, X, ls, shift=None):
    idx = pd.DatetimeIndex(sorted(set().union(*[c.index for c, _ in P.values()])))
    parts, helds, n = [], [], len(P)
    for s, (c, fr) in P.items():
        c = c.reindex(idx)
        pr = X[X.coin == s]["pred"].reindex(idx)
        cost = (7.0 if s == "BTCUSDT" else 8.0) * 2 / 1e4
        sig = np.sign(pr) * (pr.abs() > cost)
        if shift is not None:
            sig = pd.Series(np.roll(sig.to_numpy(), shift), index=idx)
        if not ls:
            sig = sig.clip(lower=0)
        vol = np.log(c).diff().rolling(60, min_periods=40).std() * np.sqrt(365)
        p = (sig * (0.4 / vol).clip(upper=2.0)).iloc[::5].reindex(idx).ffill().fillna(0.0)
        r = bt.backtest(p, c.ffill(), cost_bps=cost / 2 * 1e4, carry=fr.reindex(idx).fillna(0.0), delay=1, ppy=365)
        ret = c.ffill().pct_change().fillna(0.0)
        ex = r.pnl - r.held.expanding().mean().shift(1).fillna(0.0) * ret
        parts.append(ex.reindex(idx).fillna(0.0) / n)
        helds.append(r.held.abs().reindex(idx).fillna(0.0) / n)
    pnl, held = sum(parts), sum(helds)
    return pnl, held


def hb10_crypto_gbm_swing(hid="HB10_crypto_gbm_swing"):
    P = daily_perps()
    X, _ = gbm_forecasts(P)
    results, oos = {}, {}
    for ls in (False, True):
        pnl, held = gbm_book(P, X, ls)
        k = "LS" if ls else "LF"
        o = pnl[GBM_SPLIT:]
        results[k] = bt.Result(o, o, o * 0, o * 0, held[GBM_SPLIT:], 365)
        oos[k] = ls

    def placebo(name):
        n = len(results[name].pnl)
        key = pd.Series(np.arange(5000), index=pd.date_range("2000-01-01", periods=5000, freq="D", tz="UTC"))
        return (lambda s: stats.sharpe(gbm_book(P, X, oos[name], shift=int(s.iloc[0]))[0][GBM_SPLIT:])), key

    notes = "Model trained once on labels ending before 2024-01-01; the gate sees only the 2024-2026 out-of-sample series."
    return gate.evaluate(hid, results, ppy=365, placebo_fn=placebo, horizon=5, holdout_days=365, n_folds=3, notes=notes)


EXPERIMENTS["HB10_crypto_gbm_swing"] = hb10_crypto_gbm_swing
