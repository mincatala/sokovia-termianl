"""Tests of the registered hypotheses. Each one builds a few fixed-parameter configurations, causally, and hands
them to the gate. Adding a configuration later still counts as a trial: the DSR sees all of them."""
import itertools

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats


def _hist(name):
    f = paths.HIST / f"{name}.parquet"
    if not f.exists():
        raise SystemExit(f"Missing {f}: run `python -m sokoresearch backfill {name.split('_8h')[0].replace('binance_klines', 'binance_klines')}` first.")
    return pd.read_parquet(f)


def _excess(res, bh):
    """Timing skill: strategy minus buy and hold scaled by the exposure the strategy had *before* each bar."""
    e = res.held.abs().expanding().mean().shift(1).fillna(0.0)
    ex = res.pnl - e * bh.reindex(res.pnl.index).fillna(0.0)
    return bt.Result(ex, res.gross, res.cost, res.carry, res.held, res.ppy, res.pos)


def _z(x, win, minp=None):
    m = x.rolling(win, min_periods=minp or win // 2).mean()
    s = x.rolling(win, min_periods=minp or win // 2).std()
    return (x - m) / s


def btc_close():
    cm = _hist("coinmetrics")
    return bt.bars_from(cm[cm.asset == "btc"], price="price")


def h2_stablecoin_liquidity():
    close = btc_close()
    st = _hist("stablecoins")
    sup = bt.asof(close.index, st, ["supply"])["supply"]
    bh = close.pct_change()
    cost = bt.COSTS_BPS["hyperliquid"]
    sigs, results = {}, {}
    for n, thr, mode in itertools.product((7, 14, 30), (-0.5, 0.0, 0.5), ("long_flat", "long_short")):
        z = _z(np.log(sup).diff(n), 365, 180)
        pos = (z > thr).astype(float) if mode == "long_flat" else np.sign(z - thr).fillna(0.0)
        pos[z.isna()] = 0.0
        k = f"n{n}_thr{thr:+.1f}_{mode}"
        sigs[k] = (z, thr, mode)
        results[k] = _excess(bt.backtest(pos, close, cost), bh)
    results = {k: v for k, v in results.items() if v.pnl.notna().sum() > 400}

    def placebo(name):
        z, thr, mode = sigs[name]
        def stat(zz):
            p = (zz > thr).astype(float) if mode == "long_flat" else np.sign(zz - thr).fillna(0.0)
            p[zz.isna()] = 0.0
            return stats.sharpe(_excess(bt.backtest(p, close, cost), bh).pnl)
        return stat, z
    ic = bt.ic_by_horizon(_z(np.log(sup).diff(14), 365, 180), close, (1, 5, 10, 20))
    notes = "Rank IC of the 14-day issuance z with forward BTC log returns (h: ic, t, n): " + \
        "; ".join(f"{h}d: {v[0]:.3f}, {v[1]:.2f}, {v[2]}" for h, v in ic.items())
    return gate.evaluate("H2_stablecoin_liquidity", results, ppy=365, placebo_fn=placebo, horizon=10, notes=notes)


def h2b_etf_flows():
    close = btc_close()
    et = _hist("etf_flows")
    et = et[et.asset == "btc"].sort_values("ts")
    bh = close.pct_change()
    cost = bt.COSTS_BPS["hyperliquid"]
    results, sigs = {}, {}
    for n, thr in itertools.product((1, 3, 5), (0.0, 0.5, 1.0)):
        f = et.set_index("tk")["flow_musd"].rolling(n).sum()
        z = _z(f, 120, 60).rename("z").reset_index()
        zz = bt.asof(close.index, z, ["z"])["z"]
        pos = (zz > thr).astype(float)
        pos[zz.isna()] = 0.0
        k = f"sum{n}_thr{thr:+.1f}"
        sigs[k] = (zz, thr)
        results[k] = _excess(bt.backtest(pos, close, cost), bh)
    results = {k: v for k, v in results.items() if v.pnl.notna().sum() > 200}

    def placebo(name):
        z, thr = sigs[name]
        def stat(s):
            p = (s > thr).astype(float); p[s.isna()] = 0.0
            return stats.sharpe(_excess(bt.backtest(p, close, cost), bh).pnl)
        return stat, z
    return gate.evaluate("H2b_etf_flows", results, ppy=365, placebo_fn=placebo, horizon=5, holdout_days=180)


def _funding_panel():
    """8 h bars and funding per coin: Binance (2019+) when its backfill exists, else Hyperliquid (2023+)."""
    if (paths.HIST / "binance_funding.parquet").exists() and (paths.HIST / "binance_klines_8h.parquet").exists():
        fu, kl = _hist("binance_funding").rename(columns={"sym": "coin"}), _hist("binance_klines_8h").rename(columns={"sym": "coin"})
        coins, venue = ("BTCUSDT", "ETHUSDT", "SOLUSDT"), "binance_perp"
    else:
        fu, kl = _hist("hl_funding"), _hist("hl_candles_8h")
        coins, venue = ("BTC", "ETH", "SOL"), "hyperliquid"
    out = {}
    for c in coins:
        close = bt.bars_from(kl, key="coin", key_val=c)
        f = fu[fu.coin == c].copy()
        f["tk"] = pd.to_datetime(f.tk, utc=True).astype("datetime64[ns, UTC]")
        fs = f.set_index("tk")["funding"].sort_index()
        # carry of the bar ending at t: every funding charged in (t - 8 h, t]
        cum = fs.cumsum()
        at = bt.asof(close.index, cum.rename("c").reset_index(), ["c"])["c"].fillna(0.0)
        carry = at.diff().fillna(0.0)
        # signal: 24 h average funding as known at t
        avg24 = fs.rolling("24h").mean()
        sig = bt.asof(close.index, avg24.rename("f").reset_index(), ["f"])["f"]
        first = fs.index.min()
        close, carry, sig = close[close.index > first], carry[close.index > first], sig[close.index > first]
        out[c] = (close, carry, sig)
    return out, venue


def h1_funding_crowding():
    panel, venue = _funding_panel()
    cost = bt.COSTS_BPS[venue]
    ppy = 3 * 365
    results, sigs = {}, {}

    def positions(z, thr, hold):
        p = pd.Series(np.nan, index=z.index)
        p[z > thr] = -1.0
        p[z < -thr] = 1.0
        return p.ffill(limit=hold - 1).fillna(0.0)

    for c, (close, carry, sig) in panel.items():
        for win, thr, hold in itertools.product((90, 270), (1.5, 2.0), (3, 9)):
            z = _z(sig, win, win // 2)
            k = f"{c[:3]}_win{win}_z{thr}_hold{hold}"
            sigs[k] = (z, thr, hold, close, carry)
            results[k] = bt.backtest(positions(z, thr, hold), close, cost, carry=carry, ppy=ppy)

    def placebo(name):
        z, thr, hold, close, carry = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(positions(s, thr, hold), close, cost, carry=carry, ppy=ppy).pnl)), z
    idx = sorted(set().union(*[v.pnl.index for v in results.values()]))
    results = {k: bt.Result(v.pnl.reindex(idx).fillna(0.0), v.gross, v.cost, v.carry, v.held.reindex(idx).fillna(0.0), v.ppy, v.pos) for k, v in results.items()}
    z0 = _z(panel[next(iter(panel))][2], 270, 135)
    ic = bt.ic_by_horizon(-z0, panel[next(iter(panel))][0], (1, 3, 9))
    notes = f"Venue {venue}. Rank IC of minus the BTC funding z (270 bars) with forward returns (bars of 8 h: ic, t, n): " + \
        "; ".join(f"{h}: {v[0]:.3f}, {v[1]:.2f}, {v[2]}" for h, v in ic.items())
    return gate.evaluate("H1_funding_crowding", results, ppy=ppy, placebo_fn=placebo, horizon=9, holdout_days=365, notes=notes)


EXPERIMENTS = {"H1_funding_crowding": h1_funding_crowding, "H2_stablecoin_liquidity": h2_stablecoin_liquidity, "H2b_etf_flows": h2b_etf_flows}


# ---------------------------------------------------------------- v50: macro, gamma, commodities, positioning
def _portfolio(pos, px, cost, extra_cost=None, ppy=252):
    """Sum of per-market backtests. pos/px: DataFrames (bars × markets). extra_cost: per-bar cost rate on the held
    position (e.g. rolls). Returns a bt.Result with total pnl and the gross exposure as `held`."""
    pnl, held, gross, cst, dec = [], [], [], [], {}
    for m in pos.columns:
        p = px[m].dropna()
        if len(p) < 50:
            continue
        r = bt.backtest(pos[m].reindex(p.index).fillna(0.0), p, cost)
        e = (r.held.abs() * extra_cost[m].reindex(r.pnl.index).fillna(0.0)) if extra_cost is not None else 0.0
        dec[m] = r.pos
        pnl.append((r.pnl - e).rename(m)); held.append(r.held.abs().rename(m)); gross.append(r.gross.rename(m)); cst.append((r.cost + e).rename(m))
    P = pd.concat(pnl, axis=1).fillna(0.0)
    H = pd.concat(held, axis=1).reindex(P.index).fillna(0.0)
    return bt.Result(P.sum(axis=1), pd.concat(gross, axis=1).reindex(P.index).fillna(0.0).sum(axis=1),
                     pd.concat(cst, axis=1).reindex(P.index).fillna(0.0).sum(axis=1), P.sum(axis=1) * 0, H.sum(axis=1), ppy,
                     pd.DataFrame(dec))


def _invvol(px, win=60, target=0.10, cap=3.0):
    """Weights that give each market ~`target` annual vol, from returns known up to the bar."""
    v = px.pct_change().rolling(win, min_periods=win // 2).std() * np.sqrt(252)
    return (target / v).clip(upper=cap)


def _shift_rows(df, s):
    """Placebo helper: apply the circular shift encoded in s (row positions) to every column at once."""
    out = df.iloc[s.to_numpy()].copy()
    out.index = df.index
    return out


def _fred(sid):
    f = _hist("fred_daily")
    d = f[f.sid == sid]
    return bt.bars_from(d, price="v")


def _bond_px(sid, dur):
    """Total-return index of a constant-maturity Treasury: -duration × Δyield + carry (yield / 252)."""
    y = _fred(sid) / 100
    r = (-dur * y.diff() + y.shift(1) / 252).fillna(0.0)
    return (1 + r).cumprod()


def _surprises():
    """Point-in-time release surprises from ALFRED vintages (see hypotheses/H3_macro_surprise_drift.toml)."""
    a = _hist("alfred_releases")
    a["obs"] = pd.to_datetime(a.obs, utc=True)
    ev = []
    for sid, g in a.groupby("sid"):
        prev_latest = None
        last_vint = None
        for ts, v in g.sort_values(["ts", "obs"]).groupby("ts"):
            v = v.set_index("obs")["value"].sort_index()
            latest = v.index.max()
            if prev_latest is not None and latest > prev_latest and last_vint is not None:
                old = last_vint  # the vintage published before this release
                if sid == "PAYEMS":
                    actual = v.iloc[-1] - v.iloc[-2]
                    exp = old.diff().dropna().tail(3).mean()
                    sign = 1
                elif sid == "CPILFESL":
                    actual = v.iloc[-1] / v.iloc[-2] - 1
                    exp = old.pct_change().dropna().tail(6).mean()
                    sign = 1
                else:
                    actual, exp, sign = v.iloc[-1], old.iloc[-1], -1
                ev.append({"sid": sid, "tk": v.attrs.get("tk", ts) if False else ts + pd.Timedelta(hours=14), "raw": sign * (actual - exp)})
            prev_latest = latest if prev_latest is None else max(prev_latest, latest)
            last_vint = v
    ev = pd.DataFrame(ev).sort_values("tk")
    ev["z"] = ev.groupby("sid")["raw"].transform(lambda x: x / x.pow(2).expanding().mean().shift(1).pow(0.5).where(x.expanding().count().shift(1) >= 24))
    ev = ev.dropna(subset=["z"])
    ev["day"] = ev.tk.dt.normalize()
    return ev.groupby("day").agg(tk=("tk", "max"), score=("z", "sum"), n=("z", "size")).reset_index()


def h3_macro_surprise_drift():
    ev = _surprises()
    inst = {"ust2": (_bond_px("DGS2", 1.9), -1), "ust10": (_bond_px("DGS10", 8.5), -1), "usd": (_fred("DTWEXBGS"), 1)}
    cost = bt.COSTS_BPS["cme"]
    results, sigs = {}, {}

    def positions(close, sc, direction, hold, thr):
        # event score as of the bar: only on the release-day bar (tk <= bar close, same day)
        s = bt.asof(close.index, sc[["tk", "score", "day"]], ["score", "day"])
        today = s["day"] == pd.DatetimeIndex(close.index).normalize()
        e = s["score"].where(today)
        p = pd.Series(np.nan, index=close.index)
        p[e > thr] = direction
        p[e < -thr] = -direction
        p[today & (e.abs() <= thr)] = 0.0
        return (p.ffill(limit=hold - 1) if hold > 1 else p).fillna(0.0)

    for (name, (close, direction)), hold, thr in itertools.product(inst.items(), (1, 3, 5), (0.0, 1.0)):
        close = close[close.index >= ev.tk.min() - pd.Timedelta(days=10)]
        k = f"{name}_hold{hold}_thr{thr:.1f}"
        sigs[k] = (close, direction, hold, thr)
        results[k] = bt.backtest(positions(close, ev, direction, hold, thr), close, cost, ppy=252)
    idx = sorted(set().union(*[v.pnl.index for v in results.values()]))
    results = {k: bt.Result(v.pnl.reindex(idx).fillna(0.0), v.gross, v.cost, v.carry, v.held.reindex(idx).fillna(0.0), 252, v.pos) for k, v in results.items()}

    def placebo(name):
        close, direction, hold, thr = sigs[name]
        base = ev.copy()
        def stat(s):
            e2 = base.copy()
            e2["score"] = s.to_numpy()
            return stats.sharpe(bt.backtest(positions(close, e2, direction, hold, thr), close, cost, ppy=252).pnl)
        return stat, ev["score"].reset_index(drop=True)

    # same-day reaction (not tradable at the close, only a sanity check that the proxy measures surprise)
    r2 = _fred("DGS2").diff()
    s2 = bt.asof(r2.index, ev[["tk", "score", "day"]], ["score", "day"])
    same = s2["day"] == pd.DatetimeIndex(r2.index).normalize()
    d = pd.DataFrame({"s": s2["score"][same], "dy": r2[same]}).dropna()
    notes = (f"{len(ev)} release days since {ev.day.min():%Y-%m}. Sanity check, release-day 2y yield change vs score: "
             f"rank corr {d.s.rank().corr(d.dy.rank()):.2f} (n {len(d)}): the proxy does capture surprises.")
    return gate.evaluate("H3_macro_surprise_drift", results, ppy=252, placebo_fn=placebo, horizon=5, holdout_days=365, notes=notes)


def _spx():
    y = _hist("yahoo_daily")
    return y[y.sym == "^GSPC"].sort_values("ts")


def h4_gex_intraday_vol():
    sp = _spx()
    sp = sp[sp.ts >= pd.Timestamp("2011-01-01", tz="UTC")]
    opn = bt.bars_from(sp.assign(tk=sp.tk_open), price="o")
    g = _hist("squeeze_gex")
    cost = bt.COSTS_BPS["cme"]
    closes = sp.set_index("tk")["c"]
    rprev = closes.pct_change().rename("r").reset_index()
    r_at = bt.asof(opn.index, rprev, ["r"])["r"]           # yesterday's close-to-close return, known before the open
    results, sigs = {}, {}

    def positions(z, mode, thr):
        sgn = np.sign(r_at).fillna(0.0)
        if mode == "switch":
            p = sgn * np.where(z < thr, 1.0, -1.0)
        elif mode == "low_only":
            p = sgn * (z < thr)
        else:
            p = -sgn * (z > thr)
        p = pd.Series(p, index=opn.index).astype(float)
        p[z.isna()] = 0.0
        return p

    for win in (252, 504):
        zg = _z(g.set_index("tk")["gex"], win, win // 2).rename("z").reset_index()
        z = bt.asof(opn.index, zg, ["z"])["z"]
        for mode, thrs in (("switch", (-0.5, 0.0, 0.5)), ("low_only", (-1.0, -0.5, 0.0)), ("high_only", (0.0, 0.5, 1.0))):
            for thr in thrs:
                k = f"win{win}_{mode}_thr{thr:+.1f}"
                sigs[k] = (z, mode, thr)
                results[k] = bt.backtest(positions(z, mode, thr), opn, cost, ppy=252)
    results = {k: v for k, v in results.items() if v.pnl.notna().sum() > 500}

    def placebo(name):
        z, mode, thr = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(positions(s, mode, thr), opn, cost, ppy=252).pnl)), z

    # the vol claim itself: GEX z (known before the open) vs that day's Parkinson range
    zg = _z(g.set_index("tk")["gex"], 252, 126).rename("z").reset_index()
    sp2 = sp.assign(rng=np.log(sp.h / sp.l))
    zz = bt.asof(pd.DatetimeIndex(sp2.tk_open), zg, ["z"])["z"].to_numpy()
    dd = pd.DataFrame({"z": zz, "rng": sp2.rng.to_numpy(), "rprev": np.log(sp2.h / sp2.l).shift(1).to_numpy()}).dropna()
    ic = dd.z.rank().corr(dd.rng.rank())
    resid = dd.rng.rank() - dd.rprev.rank() * dd.rng.rank().corr(dd.rprev.rank())
    notes = (f"Vol claim: rank corr of GEX z with the same day's high-low range {ic:.2f} (n {len(dd)}); after removing "
             f"yesterday's range {dd.z.rank().corr(resid):.2f}. Negative = low gamma, wider ranges.")
    return gate.evaluate("H4_gex_intraday_vol", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


def _nymex_expiries(sym, start, end):
    """Last trading day of each front contract. WTI: 3 business days before the 25th of the month before delivery
    (4 if the 25th is not a business day). Henry Hub: 3 business days before the first of the delivery month.
    Heating oil and RBOB: last business day of the month before delivery. US federal holidays as the calendar."""
    from pandas.tseries.holiday import USFederalHolidayCalendar
    from pandas.tseries.offsets import CustomBusinessDay
    bd = CustomBusinessDay(calendar=USFederalHolidayCalendar())
    out = []
    for m in pd.date_range(start.tz_localize(None) - pd.offsets.MonthBegin(2), end.tz_localize(None) + pd.offsets.MonthBegin(1), freq="MS"):
        if sym == "wti":
            d25 = m + pd.Timedelta(days=24)
            if not bd.is_on_offset(d25):
                d25 = d25 - bd
            e = d25 - 3 * bd
        elif sym == "natgas":
            e = (m + pd.offsets.MonthBegin(1)) - 3 * bd
        else:
            e = (m + pd.offsets.MonthBegin(1)) - bd
        out.append(pd.Timestamp(e, tz="UTC"))
    return out


def _energy_curves():
    e = _hist("eia_futures")
    out = {}
    for sym, g in e.groupby("sym"):
        w = g.pivot_table(index="tk", columns="c", values="px").sort_index()
        w.index = pd.to_datetime(w.index, utc=True).astype("datetime64[ns, UTC]")
        have4 = w.reindex(columns=[1, 2, 3, 4]).notna().all(axis=1)
        w = w[have4 & (w > 0).all(axis=1)] if have4.mean() > 0.5 else w[[1, 2]].dropna()
        w = w[(w[[1, 2]] > 0).all(axis=1)]
        c1, c2 = w[1], w[2]
        # Contract 1 switches the day after the front contract expires (NYMEX rules). The rule gives the month's
        # expected switch; the exact day is the one, within two sessions of it, where today's spreads look most like
        # yesterday's next spreads (a level move cancels in spreads, so it cannot fake a roll).
        L = np.log(w)
        days = pd.DatetimeIndex(w.index).normalize()
        flags = np.zeros(len(w), bool)
        if 3 in L:
            s12, s23 = (L[2] - L[1]).to_numpy(), (L[3] - L[2]).to_numpy()
        for exp_day in _nymex_expiries(sym, days.min(), days.max()):
            i = int(days.searchsorted(exp_day, side="right"))  # first session after expiry
            lo, hi = max(i - 2, 1), min(i + 3, len(w))
            if lo >= hi:
                continue
            if 3 in L:
                score = [abs(s12[j] - s23[j - 1]) - abs(s12[j] - s12[j - 1]) for j in range(lo, hi)]
                score = [x if np.isfinite(x) else 9.0 for x in score]
                j = lo + int(np.argmin(score)) if min(score) < 0 else i
            else:
                j = i
            if j < len(w):
                flags[j] = True
        roll = pd.Series(flags, index=w.index)
        ret = (c2 / c2.shift(1) - 1).where(~roll, c1 / c2.shift(1) - 1)
        ret = ret.clip(-0.5, 0.5).fillna(0.0)
        out[sym] = {"px": (1 + ret).cumprod(), "carry": np.log(c1 / c2) * 12, "roll": roll.astype(float)}
    return out


def h5_commodity_carry():
    cur = _energy_curves()
    px = pd.DataFrame({k: v["px"] for k, v in cur.items()}).sort_index()
    carry = pd.DataFrame({k: v["carry"] for k, v in cur.items()}).reindex(px.index)
    rollf = pd.DataFrame({k: v["roll"] for k, v in cur.items()}).reindex(px.index).fillna(0.0)
    cost = bt.COSTS_BPS["cme"]
    extra = rollf * 2 * cost / 1e4
    w = _invvol(px)
    results, sigs = {}, {}

    def positions(cs, mode, thr):
        if mode == "ts":
            raw = np.sign(cs.where(cs.abs() > thr, 0.0))
        else:
            rk = cs.rank(axis=1, pct=True)
            n = cs.notna().sum(axis=1)
            raw = ((rk > 0.5).astype(float) - (rk <= 0.5).astype(float)).where(cs.notna()).mul((n >= 2).astype(float), axis=0)
        return (raw * w).fillna(0.0) / max(len(cs.columns), 1)

    for n, (mode, thr) in itertools.product((1, 5, 21), (("ts", 0.0), ("ts", 0.05), ("xs", 0.0))):
        cs = carry.rolling(n, min_periods=1).mean()
        k = f"n{n}_{mode}_thr{thr:.2f}"
        sigs[k] = (cs, mode, thr)
        results[k] = _portfolio(positions(cs, mode, thr), px, cost, extra)

    def placebo(name):
        cs, mode, thr = sigs[name]
        rows = pd.Series(np.arange(len(cs)), index=cs.index)
        return (lambda s: stats.sharpe(_portfolio(positions(_shift_rows(cs, s), mode, thr), px, cost, extra).pnl)), rows
    yrs = {k: f"{v['px'].index.min():%Y}" for k, v in cur.items()}
    notes = "Energy only (EIA settlements end 2024-04-05, so the holdout is Apr 2023 - Apr 2024). Start years: " + ", ".join(f"{k} {v}" for k, v in yrs.items())
    return gate.evaluate("H5_commodity_carry", results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365, notes=notes)


def _cot_prices():
    f = lambda s: _fred(s)
    px = {"EUR": f("DEXUSEU"), "JPY": 1 / f("DEXJPUS"), "GBP": f("DEXUSUK"), "CHF": 1 / f("DEXSZUS"), "CAD": 1 / f("DEXCAUS"),
          "AUD": f("DEXUSAL"), "UST10": _bond_px("DGS10", 8.5)}
    try:
        px["WTI"] = _energy_curves()["wti"]["px"]
    except SystemExit:
        pass
    y = _hist("yahoo_daily")
    for m, s in (("GOLD", "GC=F"), ("ES", "^GSPC")):
        px[m] = bt.bars_from(y[y.sym == s], price="c")
    # one daily calendar: dates at 22:00 UTC
    out = {}
    for m, s in px.items():
        s.index = pd.DatetimeIndex(s.index).normalize() + pd.Timedelta(hours=22)
        out[m] = s[~s.index.duplicated(keep="last")]
    df = pd.DataFrame(out).sort_index().ffill(limit=3)
    return df[df.index >= pd.Timestamp("1986-01-01", tz="UTC")]


def h6_cot_contrarian():
    px = _cot_prices()
    cot = _hist("cftc_legacy")
    cost = bt.COSTS_BPS["cme"]
    w = _invvol(px)
    results, sigs = {}, {}
    zcache = {}
    for L in (52, 156):
        cols = {}
        for m, g in cot.groupby("mkt"):
            g = g.sort_values("tk")
            r = (g.nc_net / g.oi).replace([np.inf, -np.inf], np.nan)
            z = (r - r.rolling(L, min_periods=L // 2).mean()) / r.rolling(L, min_periods=L // 2).std()
            cols[m] = bt.asof(px.index, pd.DataFrame({"tk": g.tk, "z": z}), ["z"])["z"]
        zcache[L] = pd.DataFrame(cols).reindex(columns=px.columns)

    def positions(Z, thr, hold):
        raw = pd.DataFrame(np.nan, index=Z.index, columns=Z.columns)
        raw[Z > thr] = -1.0
        raw[Z < -thr] = 1.0
        if hold == "while":
            raw = raw.fillna(0.0)
        else:
            raw = raw.ffill(limit=hold).fillna(0.0)
        return (raw * w).fillna(0.0) / len(Z.columns)

    for L, thr, hold in itertools.product((52, 156), (1.5, 2.0), ("while", 40)):
        k = f"L{L}_z{thr}_hold{hold}"
        sigs[k] = (zcache[L], thr, hold)
        results[k] = _portfolio(positions(zcache[L], thr, hold), px, cost)

    def placebo(name):
        Z, thr, hold = sigs[name]
        rows = pd.Series(np.arange(len(Z)), index=Z.index)
        return (lambda s: stats.sharpe(_portfolio(positions(_shift_rows(Z, s), thr, hold), px, cost).pnl)), rows
    return gate.evaluate("H6_cot_contrarian", results, ppy=252, placebo_fn=placebo, horizon=40, holdout_days=365,
                         notes="Markets: " + ", ".join(px.columns) + ". FX is spot (no carry); WTI history ends 2024-04 (EIA).")


EXPERIMENTS.update({"H3_macro_surprise_drift": h3_macro_surprise_drift, "H4_gex_intraday_vol": h4_gex_intraday_vol,
                    "H5_commodity_carry": h5_commodity_carry, "H6_cot_contrarian": h6_cot_contrarian})


# ---------------------------------------------------------------- v50: long-horizon edges and the screener
def _etf_px(syms):
    y = _hist("yahoo_daily")
    y = y[y.sym.isin(syms)]
    px = y.pivot_table(index="tk", columns="sym", values="ac").sort_index()
    px.index = pd.to_datetime(px.index, utc=True).astype("datetime64[ns, UTC]")
    return px[[s for s in syms if s in px.columns]].ffill(limit=3)


def _every(pos, k):
    """Hold a target for k bars: only rebalance on every k-th bar."""
    keep = np.arange(len(pos)) % k == 0
    return pos.where(pd.Series(keep, index=pos.index), np.nan).ffill().fillna(0.0)


def h7_trend_multiasset():
    from .backfill import ETF_TREND
    px = _etf_px(ETF_TREND)
    px = px[px.index >= pd.Timestamp("2003-01-01", tz="UTC")]
    cost = bt.COSTS_BPS["spot_etf"]
    w = _invvol(px)
    n_av = px.notna().sum(axis=1).clip(lower=1)
    lo_pos = _every(w.div(n_av, axis=0).fillna(0.0), 5)
    lo = _portfolio(lo_pos, px, cost)
    gross_lo = lo_pos.abs().sum(axis=1)

    def signal(L):
        if L == "blend":
            return sum(np.sign(px / px.shift(l) - 1) for l in (63, 126, 252)) / 3
        return np.sign(px / px.shift(L) - 1)

    def positions(S, mode):
        s = S if mode == "ls" else S.clip(lower=0)
        return _every((s * w).div(n_av, axis=0).fillna(0.0), 5)

    def excess(pos):
        r = _portfolio(pos, px, cost)
        e = (pos.sum(axis=1) / gross_lo.replace(0, np.nan)).fillna(0.0).expanding().mean().shift(1).fillna(0.0)
        ex = r.pnl - e.reindex(r.pnl.index).fillna(0.0) * lo.pnl.reindex(r.pnl.index).fillna(0.0)
        return bt.Result(ex, r.gross, r.cost, r.carry, r.held, 252, r.pos)

    results, sigs = {}, {}
    for L, mode in itertools.product((63, 126, 252, "blend"), ("ls", "lf")):
        S = signal(L)
        k = f"L{L}_{mode}"
        sigs[k] = (S, mode)
        results[k] = excess(positions(S, mode))

    def placebo(name):
        S, mode = sigs[name]
        rows = pd.Series(np.arange(len(S)), index=S.index)
        return (lambda s: stats.sharpe(excess(positions(_shift_rows(S, s), mode)).pnl)), rows
    raw = {k: round(stats.sharpe_ann(_portfolio(positions(*sigs[k]), px, cost).pnl, 252), 2) for k in ("L252_ls", "Lblend_ls")}
    notes = (f"Raw (not excess) full-sample Sharpe of two configs, for context: {raw}. Long-only same-risk benchmark "
             f"Sharpe {stats.sharpe_ann(lo.pnl, 252):.2f}. The gate judges the excess over it.")
    return gate.evaluate("H7_trend_multiasset", results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365, notes=notes)


def h8_xs_momentum_screener():
    from .backfill import ETF_XS
    px = _etf_px(tuple(ETF_XS) + ("EWJ",))
    px = px[px.index >= pd.Timestamp("1998-12-22", tz="UTC")]
    cost = 5.0  # country ETFs trade wider than SPY: conservative for all
    lv = -(px.pct_change().rolling(126, min_periods=100).std())
    ew = _every(px.notna().astype(float).div(px.notna().sum(axis=1), axis=0), 21)
    ew_pnl = _portfolio(ew, px, cost).pnl

    def score(L, skip, kind):
        mom = px.shift(skip) / px.shift(L) - 1
        sc = mom.rank(axis=1, pct=True)
        if kind == "mom_lowvol":
            sc = (sc + lv.rank(axis=1, pct=True)) / 2
        return sc.where(mom.notna() & (px.notna().sum(axis=1) >= 12).to_numpy()[:, None])

    def positions(sc, mode):
        top = (sc >= 2 / 3).astype(float)
        bot = (sc <= 1 / 3).astype(float)
        p = top.div(top.sum(axis=1).replace(0, np.nan), axis=0)
        if mode == "ls":
            p = p - bot.div(bot.sum(axis=1).replace(0, np.nan), axis=0)
        return _every(p.fillna(0.0), 21)

    def run(sc, mode):
        r = _portfolio(positions(sc, mode), px, cost)
        if mode == "lo":
            r = bt.Result(r.pnl - ew_pnl.reindex(r.pnl.index).fillna(0.0), r.gross, r.cost, r.carry, r.held, 252, r.pos)
        return r

    results, sigs = {}, {}
    for L, skip, kind, mode in itertools.product((126, 252), (0, 21), ("mom", "mom_lowvol"), ("lo", "ls")):
        sc = score(L, skip, kind)
        k = f"L{L}_skip{skip}_{kind}_{mode}"
        sigs[k] = (sc, mode)
        results[k] = run(sc, mode)

    def placebo(name):
        sc, mode = sigs[name]
        rows = pd.Series(np.arange(len(sc)), index=sc.index)
        return (lambda s: stats.sharpe(run(_shift_rows(sc, s), mode).pnl)), rows
    return gate.evaluate("H8_xs_momentum_screener", results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes=f"Universe {len(px.columns)} ETFs: {', '.join(px.columns)}. Long-only versions are judged as the excess over the equally weighted universe.")


def h9_fx_carry():
    spot = _cot_prices()[["EUR", "JPY", "GBP", "CHF", "CAD", "AUD"]]
    spot = spot[spot.index >= pd.Timestamp("1999-01-04", tz="UTC")]
    rt = _hist("rates_3m")
    rates = pd.DataFrame({c: bt.asof(spot.index, rt[rt.ccy == c], ["v"])["v"] for c in ("USD", "EUR", "JPY", "GBP", "CHF", "CAD", "AUD")})
    diff = rates[spot.columns].sub(rates["USD"], axis=0) / 100 / 252
    tr = (1 + spot.pct_change().fillna(0.0) + diff.shift(1).fillna(0.0)).cumprod()  # spot + interest earned vs USD
    cost = bt.COSTS_BPS["cme"]
    mom = tr / tr.shift(63) - 1
    mom_usd = -mom.mean(axis=1)

    def positions(R, n, filt):
        p = pd.DataFrame(0.0, index=R.index, columns=spot.columns)
        for t in range(len(R)):
            row = R.iloc[t]
            if row.isna().sum() > 1:
                continue
            order = row.dropna().sort_values()
            lows, highs = list(order.index[:n]), list(order.index[-n:])
            for c in highs:
                ok = not filt or ((mom_usd.iloc[t] if c == "USD" else mom[c].iloc[t]) > 0)
                if c != "USD" and ok:
                    p.iat[t, p.columns.get_loc(c)] += 1.0 / n
                if c == "USD" and ok:  # long USD = short the low-rate side against it: nothing to add here
                    pass
            for c in lows:
                ok = not filt or ((mom_usd.iloc[t] if c == "USD" else mom[c].iloc[t]) < 0)
                if c != "USD" and ok:
                    p.iat[t, p.columns.get_loc(c)] -= 1.0 / n
        return _every(p, 21)

    results, sigs = {}, {}
    for n, filt in itertools.product((1, 2), (False, True)):
        k = f"n{n}_{'trend' if filt else 'plain'}"
        sigs[k] = (rates, n, filt)
        results[k] = _portfolio(positions(rates, n, filt), tr, cost)

    def placebo(name):
        R, n, filt = sigs[name]
        rows = pd.Series(np.arange(len(R)), index=R.index)
        return (lambda s: stats.sharpe(_portfolio(positions(_shift_rows(R, s), n, filt), tr, cost).pnl)), rows
    return gate.evaluate("H9_fx_carry", results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes="Returns include the 3-month rate differential vs USD day by day; rates are OECD monthly averages known 45 days late.")


EXPERIMENTS.update({"H7_trend_multiasset": h7_trend_multiasset, "H8_xs_momentum_screener": h8_xs_momentum_screener,
                    "H9_fx_carry": h9_fx_carry})

from .hlexp import EXPERIMENTS as _HLW  # noqa: E402  Hyperliquid wallets (HLW*)
EXPERIMENTS.update(_HLW)
from .btcintra import EXPERIMENTS as _HB  # noqa: E402  BTC intraday (HB*)
EXPERIMENTS.update(_HB)
from .swingeq import EXPERIMENTS as _SW  # noqa: E402  US ETF swing (HB11)
EXPERIMENTS.update(_SW)

# ---------------------------------------------------------------- H10: Polymarket US macro buckets (v51)
def h10_polymarket_macro():
    from . import polymacro as P
    I, fc, mk, pxs = P.prepare()
    runs = {P.cfg_name(c): (c, *P.run(c, I, fc, mk, pxs)) for c in P.CONFIGS}
    days = sorted(set().union(*[set(v[1].index) for v in runs.values()]))
    idx = pd.DatetimeIndex(days)
    yrs = max((idx.max() - idx.min()).days / 365.25, 0.5)
    ppy = len(idx) / yrs  # release days per year
    results = {}
    for k, (c, r, log, cal, eq) in runs.items():
        pnl = r.reindex(idx).fillna(0.0)
        held = pd.Series([float(len(log) and (log.day == d).any()) for d in idx], index=idx)
        results[k] = bt.Result(pnl, pnl, pnl * 0, pnl * 0, held, ppy, held)

    def placebo(name):
        c = runs[name][0]
        n = int(fc[("cpi_mom", c["h"])].f.notna().sum())

        def stat(s):
            k = int(s.iloc[0])
            fc2 = {key: (P.shifted(v, k) if key[1] == c["h"] else v) for key, v in fc.items()}
            r = P.run(c, I, fc2, mk, pxs)[0].reindex(idx).fillna(0.0)
            return stats.sharpe(r)
        return stat, pd.Series(np.arange(n), dtype=float)

    # diagnostics on every bucket priced at the decision (h = 24 h): are Sokovia's probabilities better than the market's?
    cal = runs[P.cfg_name({"h": 24, "edge": 0.05, "dist": "normal"})][3]
    br = lambda q: float(((cal[q] - cal.y) ** 2).mean())
    ll = lambda q: float(-(cal.y * np.log(cal[q].clip(1e-3, 1 - 1e-3)) + (1 - cal.y) * np.log((1 - cal[q]).clip(1e-3, 1 - 1e-3))).mean())
    fam_br = {f: (round(float(((g.q - g.y) ** 2).mean()), 4), round(float(((g.p - g.y) ** 2).mean()), 4), len(g)) for f, g in cal.groupby("fam")}
    lines = [f"Buckets priced at the decision (h 24): {len(cal)} markets, {cal.day.nunique()} release days, {cal.day.min():%d %b %Y} → {cal.day.max():%d %b %Y}.",
             f"Brier Sokovia {br('q'):.4f} vs Polymarket {br('p'):.4f}; log loss {ll('q'):.3f} vs {ll('p'):.3f} (lower is better).",
             "By family (Brier Sokovia, Brier market, n): " + "; ".join(f"{f} {v}" for f, v in fam_br.items()) + ".", "",
             "$200 simulated, compounding, quarter Kelly, 2 cents cost per share (whole sample, research + holdout):", "",
             "| Config | Bets | Hit | Final $ | Max DD |", "|---|---|---|---|---|"]
    for k, (c, r, log, cal_, eq) in runs.items():
        dd = float((eq / eq.cummax() - 1).min()) if len(eq) else 0.0
        lines.append(f"| `{k}` | {len(log)} | {log.won.mean() if len(log) else 0:.0%} | {eq.iloc[-1] if len(eq) else 200:.0f} | {dd:.0%} |")
    logs = [log.assign(cfg=k) for k, (c, r, log, cal_, eq) in runs.items() if len(log)]
    if logs:  # every simulated bet, one file: config, release, market, side, price, model and market probability, stake, P&L
        pd.concat(logs)[["cfg"] + [c for c in logs[0].columns if c != "cfg"]].to_csv(paths.FINDINGS / "H10_bets.csv", index=False)
    notes = "\n".join(lines) + "\n\nCaveats: claims and pre-2022 ADP are today's vintage (small seasonal revisions); prices are 12-hour buckets (the only resolution Polymarket keeps for old markets), counted only once their bucket ended; a 2-cent cost is optimistic for thin buckets."
    return gate.evaluate("H10_polymarket_macro", results, ppy, placebo_fn=placebo, holdout_days=180, n_folds=4, horizon=1, notes=notes)


EXPERIMENTS["H10_polymarket_macro"] = h10_polymarket_macro


# ---------------------------------------------------------------- H11-H14: other ways to use the same data on Polymarket
_PM = {}


def _pm_panel():
    if not _PM:
        from . import polymacro as P
        I, fc, mk, pxs = P.prepare()
        _PM.update(P=P, mk=mk, panel=P.panel(fc, mk, pxs, I))
    return _PM


def _pm_gate(hid, bets_by_cfg, notes=""):
    d = _pm_panel()
    P, Pn = d["P"], d["panel"]
    days = sorted(Pn.day.unique())
    idx = pd.DatetimeIndex(days)
    ppy = len(idx) / max((idx.max() - idx.min()).days / 365.25, 0.5)
    results, lines, logs = {}, ["$200 simulated over the whole sample (research + holdout):", "", "| Config | Bets | Hit | Final $ | Max DD |", "|---|---|---|---|---|"], []
    for k, b in bets_by_cfg.items():
        r, log, eq = P.simulate(b, days)
        held = pd.Series([float(len(b) > 0 and (b.day == x).any()) for x in idx], index=idx)
        results[k] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
        dd = float((eq / eq.cummax() - 1).min())
        lines.append(f"| `{k}` | {len(log)} | {log.won.mean() if len(log) else 0:.0%} | {eq.iloc[-1]:.0f} | {dd:.0%} |")
        if len(log):
            logs.append(log.assign(cfg=k))
    if logs:
        pd.concat(logs).to_csv(paths.FINDINGS / f"{hid.split('_')[0]}_bets.csv", index=False)
    lines.append("")
    lines.append("The table covers the holdout too, so the holdout is spent once read. No placebo for these rules (they have no "
                 "signal series to shift); the other checks apply. Prices are the last traded 12-hour price, not an executable quote.")
    gate_r = gate.evaluate(hid, results, ppy, holdout_days=180, n_folds=4, horizon=1, notes=(notes + "\n\n" if notes else "") + "\n".join(lines))
    gate._log([{"hid": hid, "run": gate_r["run"], "holdout_opened": True, "note": "whole-sample table in the findings note"}])
    return gate_r


def h11_polymarket_blend():
    d = _pm_panel()
    P, Pn = d["P"], d["panel"]
    bets, wsum = {}, []
    for e in (0.03, 0.05):
        for pool in ("linear", "logit"):
            b, ws = P.rule_blend(Pn, e, pool)
            bets[f"edge{e:.2f}_{pool}"] = b
            wsum.append(f"{pool}: weight on Sokovia at the last day {list(ws.values())[-1]:.2f}, mean {np.mean(list(ws.values())):.2f}")
    c = Pn[Pn.q24.notna()]
    br = lambda x: float(((c[x] - c.y) ** 2).mean())
    notes = f"Brier on {len(c)} buckets: market {br('p'):.4f}, Sokovia (all errors) {br('q'):.4f}, Sokovia (last 24 errors) {br('q24'):.4f}. " + "; ".join(sorted(set(wsum))) + "."
    return _pm_gate("H11_polymarket_blend", bets, notes)


def h12_polymarket_mom_yoy():
    d = _pm_panel()
    P, Pn = d["P"], d["panel"]
    return _pm_gate("H12_polymarket_mom_yoy", {f"edge{e:.2f}_{leg}": P.rule_mom_yoy(Pn, e, leg) for e in (0.05, 0.10) for leg in ("yoy", "mom")})


def h13_polymarket_overround():
    d = _pm_panel()
    P, Pn, mk = d["P"], d["panel"], d["mk"]
    n_listed = mk.groupby("event").size().to_dict()
    s = Pn.groupby("event").p.sum()
    notes = f"Sum of bucket prices per event at the decision: median {s.median():.3f}, 10th-90th percentile {s.quantile(.1):.3f}-{s.quantile(.9):.3f}."
    return _pm_gate("H13_polymarket_overround", {f"cost{c:.2f}": P.rule_overround(Pn, c, n_listed) for c in (0.01, 0.02)}, notes)


def h14_polymarket_longshot():
    d = _pm_panel()
    P, Pn = d["P"], d["panel"]
    lines = []
    for lo, hi in ((0, .05), (.05, .10), (.10, .15), (.15, .30), (.30, .60), (.60, 1.01)):
        g = Pn[(Pn.p >= lo) & (Pn.p < hi)]
        lines.append(f"Yes price {lo:.2f}-{hi:.2f}: n {len(g)}, mean price {g.p.mean():.3f}, won {g.y.mean():.3f}")
    return _pm_gate("H14_polymarket_longshot", {f"thr{t:.2f}": P.rule_longshot(Pn, t) for t in (0.05, 0.10, 0.15)}, "Calibration of the price: " + "; ".join(lines) + ".")


EXPERIMENTS.update({"H11_polymarket_blend": h11_polymarket_blend, "H12_polymarket_mom_yoy": h12_polymarket_mom_yoy,
                    "H13_polymarket_overround": h13_polymarket_overround, "H14_polymarket_longshot": h14_polymarket_longshot})


def h15_polymarket_fed_vs_futures():
    from . import polymacro as P
    F_ = P.fed_panel()
    days = sorted(F_.day.unique())
    idx = pd.DatetimeIndex(days)
    ppy = len(idx) / max((idx.max() - idx.min()).days / 365.25, 0.5)
    br = lambda c: float(((F_[c] - F_.y) ** 2).mean())
    results, lines, logs = {}, [f"{F_.event.nunique()} meetings, {len(F_)} buckets. Brier futures-implied {br('q'):.4f} vs Polymarket {br('p'):.4f}.", "",
                                "| Config | Bets | Hit | Final $ |", "|---|---|---|---|"], []
    for e in (0.03, 0.05):
        b = P.rule_fed(F_, e)
        r, log, eq = P.simulate(b, days)
        held = pd.Series([float(len(b) > 0 and (b.day == x).any()) for x in idx], index=idx)
        results[f"edge{e:.2f}"] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
        lines.append(f"| `edge{e:.2f}` | {len(log)} | {log.won.mean() if len(log) else 0:.0%} | {eq.iloc[-1]:.0f} |")
        if len(log):
            logs.append(log.assign(cfg=f"edge{e:.2f}"))
    if logs:
        pd.concat(logs).to_csv(paths.FINDINGS / "H15_bets.csv", index=False)
    F_.to_csv(paths.FINDINGS / "H15_panel.csv", index=False)
    lines += ["", "With so few meetings the bootstrap cannot pass (it needs 30); read this as a diagnostic. The table covers the holdout."]
    r = gate.evaluate("H15_polymarket_fed_vs_futures", results, ppy, holdout_days=180, n_folds=3, horizon=1, notes="\n".join(lines))
    gate._log([{"hid": "H15_polymarket_fed_vs_futures", "run": r["run"], "holdout_opened": True, "note": "whole-sample table in the findings note"}])
    return r


EXPERIMENTS["H15_polymarket_fed_vs_futures"] = h15_polymarket_fed_vs_futures


def h16_polymarket_favourites():
    from . import polymacro as P
    O_ = P.other_panel()
    days = sorted(O_.day.unique())
    idx = pd.DatetimeIndex(days)
    ppy = len(idx) / max((idx.max() - idx.min()).days / 365.25, 0.5)
    cal = []
    for lo, hi in ((0, .05), (.05, .15), (.15, .30), (.30, .60), (.60, .75), (.75, .90), (.90, .97), (.97, 1.01)):
        g = O_[(O_.p >= lo) & (O_.p < hi)]
        cal.append(f"| {lo:.2f}-{hi:.2f} | {len(g)} | {g.p.mean():.3f} | {g.y.mean():.3f} |")
    lines = [f"{O_.event.nunique()} events, {len(O_)} buckets, {O_.series.nunique()} series, {idx.min():%d %b %Y} → {idx.max():%d %b %Y}.", "",
             "| Yes price | Buckets | Mean price | Won |", "|---|---|---|---|", *cal, "", "| Config | Bets | Hit | Final $ | Max DD |", "|---|---|---|---|---|"]
    results, logs = {}, []
    for lo in (0.60, 0.75):
        b = P.rule_favourite(O_, lo)
        r, log, eq = P.simulate(b, days)
        held = pd.Series([float(len(b) > 0 and (b.day == x).any()) for x in idx], index=idx)
        results[f"lo{lo:.2f}"] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
        lines.append(f"| `lo{lo:.2f}` | {len(log)} | {log.won.mean() if len(log) else 0:.0%} | {eq.iloc[-1]:.0f} | {float((eq / eq.cummax() - 1).min()):.0%} |")
        if len(log):
            logs.append(log.assign(cfg=f"lo{lo:.2f}"))
    if logs:
        pd.concat(logs).to_csv(paths.FINDINGS / "H16_bets.csv", index=False)
    lines += ["", "The tables cover the holdout too. Prices are last-trade 12-hour buckets: an executable check on live books is needed before anything else."]
    r = gate.evaluate("H16_polymarket_favourites", results, ppy, holdout_days=180, n_folds=4, horizon=1, notes="\n".join(lines))
    gate._log([{"hid": "H16_polymarket_favourites", "run": r["run"], "holdout_opened": True, "note": "whole-sample table in the findings note"}])
    return r


EXPERIMENTS["H16_polymarket_favourites"] = h16_polymarket_favourites


def h17_polymarket_price_moves():
    from . import polymacro as P
    M_ = P.move_panel()
    clean = M_[M_.clean & M_.pn.notna()]
    idx = pd.date_range(clean["T"].min(), clean["T"].max(), freq="12h")
    ppy = 730
    results, lines = {}, ["| Config | Trades | Hit | Final $ (2 c) | Final $ (4 c) |", "|---|---|---|---|---|"]
    for direction in ("momentum", "reversal"):
        for k in (1, 2):
            for thr in (0.03, 0.06):
                name = f"{direction}_k{k}_thr{thr:.2f}"
                r, tr = P.rule_moves(M_, direction, k, thr)
                r = r.reindex(idx).fillna(0.0)
                r4 = P.rule_moves(M_, direction, k, thr, cost=0.04)[0].reindex(idx).fillna(0.0)
                held = (r != 0).astype(float)
                results[name] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
                lines.append(f"| `{name}` | {len(tr)} | {(tr.ret > 0).mean():.0%} | {200 * (1 + r).prod():.0f} | {200 * (1 + r4).prod():.0f} |")
    notes = f"{clean.token.nunique()} markets, {len(clean)} tradable 12-hour steps, {idx.min():%d %b %Y} → {idx.max():%d %b %Y}. $200 compounding, 20 % gross per 12 hours, whole sample (holdout included):\n\n" + "\n".join(lines)
    r = gate.evaluate("H17_polymarket_price_moves", results, ppy, holdout_days=180, n_folds=5, horizon=1, notes=notes)
    gate._log([{"hid": "H17_polymarket_price_moves", "run": r["run"], "holdout_opened": True, "note": "whole-sample table in the findings note"}])
    return r


EXPERIMENTS["H17_polymarket_price_moves"] = h17_polymarket_price_moves


# ---------------------------------------------------------------- v51: crypto (trend, cross-section, carry)
def h18_crypto_trend():
    cm = _hist("coinmetrics")
    cost = bt.COSTS_BPS["crypto_spot"]
    results, sigs = {}, {}
    for coin, start in (("btc", "2015-01-01"), ("eth", "2016-06-01")):
        close = bt.bars_from(cm[cm.asset == coin], price="price")
        close = close[close.index >= pd.Timestamp(start, tz="UTC")]
        bh = close.pct_change()
        for n in (20, 50, 100, 200):
            gap = close / close.rolling(n).mean() - 1  # known at t: uses closes up to t only
            k = f"{coin}_sma{n}"
            sigs[k] = (gap, close, bh)
            pos = (gap > 0).astype(float).where(gap.notna(), 0.0)
            results[k] = _excess(bt.backtest(pos, close, cost), bh)
    idx = sorted(set().union(*[v.pnl.index for v in results.values()]))
    results = {k: bt.Result(v.pnl.reindex(idx), v.gross, v.cost, v.carry, v.held.reindex(idx).fillna(0.0), v.ppy, v.pos) for k, v in results.items()}

    def placebo(name):
        gap, close, bh = sigs[name]
        return (lambda g: stats.sharpe(_excess(bt.backtest((g > 0).astype(float).where(g.notna(), 0.0), close, cost), bh).pnl)), gap
    raw = {k: round(stats.sharpe_ann(bt.backtest((sigs[k][0] > 0).astype(float).where(sigs[k][0].notna(), 0.0), sigs[k][1], cost).pnl, 365), 2) for k in sigs}
    notes = ("Raw net Sharpe of each rule before the exposure-matched benchmark (whole sample, in-sample, for context): "
             + ", ".join(f"{k} {v}" for k, v in raw.items()) + ". Buy and hold: "
             + ", ".join(f"{c} {stats.sharpe_ann(sigs[c + '_sma20'][2].dropna(), 365):.2f}" for c in ("btc", "eth")) + ".")
    return gate.evaluate("H18_crypto_trend", results, ppy=365, placebo_fn=placebo, horizon=50, holdout_days=365, notes=notes)


def _hl_panel(top=30, win=30, min_age=60):
    """Daily closes, dollar volume, point-in-time universe mask and daily funding (sum of the hourly rates paid in
    each bar) for every Hyperliquid perp. Index: the time each daily close is known (00:00 UTC of the next day)."""
    d = _hist("hl_daily")
    d = d[d.ts >= pd.Timestamp("2023-05-12", tz="UTC")]  # funding history (and the venue as it trades now) starts here
    d["tk"] = pd.to_datetime(d.tk, utc=True).astype("datetime64[ns, UTC]")
    px = d.pivot_table(index="tk", columns="coin", values="c").sort_index()
    dv = (d.assign(dv=d.v * d.c)).pivot_table(index="tk", columns="coin", values="dv").reindex(px.index)
    age = px.notna().cumsum()
    adv = dv.rolling(win, min_periods=win // 2).mean().where(age >= min_age)
    uni = adv.rank(axis=1, ascending=False) <= top
    f = _hist("hl_funding_all")
    f["tk"] = pd.to_datetime(f.tk, utc=True).astype("datetime64[ns, UTC]")
    # funding of the bar ending at t: rates charged in (t - 1 d, t]; bar labels are 00:00 UTC
    f["bar"] = f.tk.dt.ceil("1D")
    fund = f.pivot_table(index="bar", columns="coin", values="funding", aggfunc="sum").reindex(index=px.index, columns=px.columns)
    return px, uni, fund


def _ls_book(score, uni, n=6, every=1):
    """Equal-weight dollar-neutral book: long the n highest scores, short the n lowest, among the universe."""
    sc = score.where(uni)
    hi = sc.rank(axis=1, ascending=False, method="first") <= n
    lo = sc.rank(axis=1, ascending=True, method="first") <= n
    ok = (sc.notna().sum(axis=1) >= 2 * n).astype(float)
    w = ((hi.astype(float) - lo.astype(float)) / n).mul(ok, axis=0)
    return _every(w, every)


def _ls_backtest(w, px, fund, cost, ppy=365):
    """Weights decided at t are held over (t, t+1]: price return of the next bar, minus its funding (longs pay
    when the rate is positive), minus costs on every change of weight. A coin with no price that bar returns 0."""
    ret = px.pct_change(fill_method=None)
    held = w.shift(1).fillna(0.0)
    gross = (held * ret.fillna(0.0)).sum(axis=1)
    carry = -(held * fund.fillna(0.0)).sum(axis=1)
    cst = held.diff().abs().fillna(held.abs()).sum(axis=1) * cost / 1e4
    pnl = (gross + carry - cst).iloc[2:]
    return bt.Result(pnl, gross.loc[pnl.index], cst.loc[pnl.index], carry.loc[pnl.index], held.abs().sum(axis=1).loc[pnl.index], ppy, w)


def h19_crypto_xs_momentum():
    px, uni, fund = _hl_panel()
    cost = bt.COSTS_BPS["hyperliquid"]
    results, sigs = {}, {}
    for L, every in itertools.product((7, 14, 28), (1, 7)):
        mom = px / px.shift(L) - 1
        k = f"L{L}_reb{every}"
        sigs[k] = (mom, every)
        results[k] = _ls_backtest(_ls_book(mom, uni, 6, every), px, fund, cost)

    def placebo(name):
        mom, every = sigs[name]
        rows = pd.Series(np.arange(len(mom)), index=mom.index)
        return (lambda s: stats.sharpe(_ls_backtest(_ls_book(_shift_rows(mom, s), uni, 6, every), px, fund, cost).pnl)), rows
    parts = {k: (round(float(v.gross.mean() * 365), 3), round(float(v.carry.mean() * 365), 3), round(float(v.cost.mean() * 365), 3)) for k, v in results.items()}
    notes = (f"Universe: {int(uni.any().sum())} coins entered the top 30 at some point; {len(px.columns)} perps in the file "
             f"(delisted included). Annual gross / funding / costs per config (whole sample): " + "; ".join(f"{k} {v}" for k, v in parts.items()) + ".")
    return gate.evaluate("H19_crypto_xs_momentum", results, ppy=365, placebo_fn=placebo, horizon=7, holdout_days=365, notes=notes)


def h20_crypto_funding_carry():
    px, uni, fund = _hl_panel()
    cost = bt.COSTS_BPS["hyperliquid"]
    results, sigs = {}, {}
    for W, every in itertools.product((3, 7, 14), (1, 7)):
        avg = fund.rolling(W, min_periods=max(2, W // 2)).mean()
        k = f"W{W}_reb{every}"
        sigs[k] = (-avg, every)  # long the lowest funding, short the highest
        results[k] = _ls_backtest(_ls_book(-avg, uni, 6, every), px, fund, cost)

    def placebo(name):
        sc, every = sigs[name]
        rows = pd.Series(np.arange(len(sc)), index=sc.index)
        return (lambda s: stats.sharpe(_ls_backtest(_ls_book(_shift_rows(sc, s), uni, 6, every), px, fund, cost).pnl)), rows
    parts = {k: (round(float(v.gross.mean() * 365), 3), round(float(v.carry.mean() * 365), 3), round(float(v.cost.mean() * 365), 3)) for k, v in results.items()}
    notes = ("Annual price leg / funding received / costs per config (whole sample): " + "; ".join(f"{k} {v}" for k, v in parts.items())
             + ". The funding leg is what the carry trade is paid; the price leg is what the crowded coins did to it.")
    return gate.evaluate("H20_crypto_funding_carry", results, ppy=365, placebo_fn=placebo, horizon=7, holdout_days=365, notes=notes)


EXPERIMENTS.update({"H18_crypto_trend": h18_crypto_trend, "H19_crypto_xs_momentum": h19_crypto_xs_momentum,
                    "H20_crypto_funding_carry": h20_crypto_funding_carry})


# ---------------------------------------------------------------- v51: liquidation magnets (Charts heatmap rebuilt in time)
LIQ_LEV = ((5, .12), (10, .28), (25, .30), (50, .18), (100, .12))  # same tiers as LEV in index.html (gcLiqGrid)


def liq_features(o, adds, long_share, shrink, windows=(0.01, 0.03), max_age=720, step=0.001):
    """Point-in-time estimate of resting liquidations, as gcLiqGrid in index.html, reduced to what the trade needs.
    o: hourly bars (h, l, c). adds[j] >= 0: size opened in bar j (volume, or the open-interest increase);
    long_share[j]: the long part; shrink[j]: running factor of open-interest decreases (levels opened at j weigh
    adds/shrink[j], so a later fall shrinks them all pro rata). A long level sits at e(1 - 1/L + 0.5 %), a short one
    at e(1 + 1/L - 0.5 %), e = typical price of bar j. It counts at the close of bar t if j <= t, no bar in j+1..t
    traded through it and t - j < max_age.
    For each window d returns (log of short fuel above / long fuel below within ±d, price of the biggest bucket
    above, price of the biggest bucket below), all known at the close of t."""
    h, l, c = (o[k].to_numpy(float) for k in ("h", "l", "c"))
    T = len(c)
    e0 = (h + l + c) / 3
    base = np.log(np.nanmin(l) * 0.5)
    nb = int(np.ceil((np.log(np.nanmax(h) * 2) - base) / step))
    ev_t, ev_k, ev_v = [], [], []
    for j in range(T - 1):
        if not adds[j] > 0:
            continue
        a, b = j + 1, min(T, j + max_age)
        rmin = np.minimum.accumulate(l[a:b])
        rmax = np.maximum.accumulate(h[a:b])
        for lev, w in LIQ_LEV:
            for side in (0, 1):  # 0 = long (liquidated below), 1 = short (above)
                p = e0[j] * (1 + 1 / lev - .005) if side else e0[j] * (1 - 1 / lev + .005)
                k = int((np.log(p) - base) / step)
                hit = np.searchsorted(-rmin, -p, side="left") if not side else np.searchsorted(rmax, p, side="left")
                end = a + int(hit) if hit < len(rmin) else b
                x = adds[j] * w * ((1 - long_share[j]) if side else long_share[j]) / shrink[j]
                ev_t += [j, end]; ev_k += [k, k]; ev_v += [x, -x]
    ev_t, ev_k, ev_v = np.array(ev_t), np.array(ev_k), np.array(ev_v)
    order = np.argsort(ev_t, kind="stable")
    ev_t, ev_k, ev_v = ev_t[order], ev_k[order], ev_v[order]
    cuts = np.searchsorted(ev_t, np.arange(T + 1))
    run = np.zeros(nb)
    kc = ((np.log(c) - base) / step).astype(int)
    out = {d: (np.zeros(T), np.zeros(T), np.zeros(T)) for d in windows}
    ws = {d: int(round(d / step)) for d in windows}
    for t in range(T):
        np.add.at(run, ev_k[cuts[t]:cuts[t + 1]], ev_v[cuts[t]:cuts[t + 1]])
        for d, w in ws.items():
            up = run[kc[t] + 1:kc[t] + 1 + w]
            dn = run[kc[t] - w:kc[t]]
            lr, tu, td = out[d]
            lr[t] = np.log((max(up.sum(), 0) + 1e-9) / (max(dn.sum(), 0) + 1e-9))
            tu[t] = np.exp(base + (kc[t] + 1 + int(np.argmax(up)) + .5) * step)
            td[t] = np.exp(base + (kc[t] - w + int(np.argmax(dn)) + .5) * step)
    return out


def _magnet_positions(lr, tu, td, hi, lo, R, H):
    """Enter at the close of t toward the side with R times more fuel; target = the biggest bucket on that side.
    Exit at the close of the bar that reaches the target, or after H bars."""
    T = len(lr)
    pos = np.zeros(T)
    cur, tgt, age, thr = 0.0, np.nan, 0, np.log(R)
    for t in range(T):
        if cur != 0:
            age += 1
            if (cur > 0 and hi[t] >= tgt) or (cur < 0 and lo[t] <= tgt) or age >= H:
                cur = 0.0
        if cur == 0:
            if lr[t] > thr:
                cur, tgt, age = 1.0, tu[t], 0
            elif lr[t] < -thr:
                cur, tgt, age = -1.0, td[t], 0
        pos[t] = cur
    return pos


def _binance_btc():
    k = _hist("binance_btc_1h").sort_values("ts")
    k["tk"] = pd.to_datetime(k.tk, utc=True).astype("datetime64[ns, UTC]")
    k = k.set_index("tk")
    # funding stamped at hour h is charged on the position held into h, i.e. during the bar that ends at h
    carry = k.funding.shift(-1).fillna(0.0)
    tilt = 0.5 + 0.3 * ((2 * k.tbqv - k.qv) / k.qv.replace(0, np.nan)).clip(-1, 1).fillna(0.0)
    return k, carry, tilt


def _magnets(hid, o, close, carry, feats, warm, notes0):
    cost = bt.COSTS_BPS["binance_perp"]
    hi, lo, T = o.h.to_numpy(float), o.l.to_numpy(float), len(close)
    ppy = 24 * 365
    results, sigs = {}, {}
    for d, R, H in itertools.product((0.01, 0.03), (2.0, 4.0), (6, 24)):
        lr, tu, td = feats[d]
        k = f"d{int(d * 100)}_R{R:g}_H{H}"
        sigs[k] = (d, R, H)
        r = bt.backtest(pd.Series(_magnet_positions(lr, tu, td, hi, lo, R, H), index=close.index), close, cost, carry=carry, ppy=ppy)
        results[k] = bt.Result(r.pnl.iloc[warm:], r.gross.iloc[warm:], r.cost.iloc[warm:], r.carry.iloc[warm:], r.held.iloc[warm:], ppy, r.pos)

    def placebo(name):
        d, R, H = sigs[name]
        lr, tu, td = feats[d]
        def stat(s):
            ix = s.to_numpy()
            r = bt.backtest(pd.Series(_magnet_positions(lr[ix], tu[ix], td[ix], hi, lo, R, H), index=close.index), close, cost, carry=carry, ppy=ppy)
            return stats.sharpe(r.pnl.iloc[warm:])
        return stat, pd.Series(np.arange(T), index=close.index)
    lines = []
    for d in (0.01, 0.03):
        x = pd.Series(feats[d][0], index=close.index).iloc[warm:]
        ic = bt.ic_by_horizon(x, close.iloc[warm:], (1, 6, 24))
        f6 = (np.log(close).shift(-6) - np.log(close)).iloc[warm:]
        m = x.abs() > np.log(2)
        hit = float((np.sign(x[m]) == np.sign(f6[m])).mean())
        reach = (pd.Series(feats[d][1], index=close.index).iloc[warm:] <= o.h.rolling(6).max().shift(-6).iloc[warm:])[x > np.log(2)].mean()
        lines.append(f"±{int(d * 100)} %: rank IC of the log fuel ratio with forward returns " + "; ".join(f"{h}h {v[0]:.3f} (t {v[1]:.2f}, n {v[2]})" for h, v in ic.items())
                     + f"; beyond 2x the next 6 h go toward the bigger side {hit:.1%} of the time; a long signal's target is reached within 6 h {reach:.1%} of the time")
    gm = {k: (round(float((v.held != 0).mean()), 3), int((v.held.diff().abs() > 0).sum()), round(float(v.gross.sum() / len(v.gross) * ppy), 3), round(float(v.cost.sum() / len(v.gross) * ppy), 3)) for k, v in results.items()}
    notes = notes0 + " " + ". ".join(lines) + ". Exposure, position changes, gross and costs a year per config: " + "; ".join(f"{k} {v}" for k, v in gm.items()) + "."
    return gate.evaluate(hid, results, ppy=ppy, placebo_fn=placebo, horizon=24, holdout_days=365, notes=notes)


def h21_liq_magnets():
    k, carry, tilt = _binance_btc()
    T = len(k)
    feats = liq_features(k, k.qv.to_numpy(), np.full(T, 0.5), np.ones(T))
    return _magnets("H21_liq_magnets", k, k.c.astype(float), carry, feats, 24 * 30,
                    "Volume model on Binance BTCUSDT perp 1 h since 2020 (first 30 days only build the map).")


def h21b_liq_magnets_oi():
    k, carry, tilt = _binance_btc()
    oi = _hist("binance_btc_oi")
    oi = oi[oi.oi > 0].copy()
    k = k[k.index >= pd.Timestamp("2020-09-01 01:00", tz="UTC")]
    v = bt.asof(k.index, oi, ["oi"])["oi"].ffill()
    dv = v.diff().fillna(0.0).to_numpy()
    lvl = v.bfill().to_numpy()
    shrink = np.cumprod(np.where(dv < 0, np.maximum(1e-6, (lvl + dv) / np.maximum(lvl - dv, 1.0)), 1.0))  # running product of (after / before) on falls
    feats = liq_features(k, np.maximum(dv, 0.0), tilt.reindex(k.index).to_numpy(), shrink)
    return _magnets("H21b_liq_magnets_oi", k, k.c.astype(float), carry.reindex(k.index), feats, 24 * 30,
                    "Open-interest model on Binance BTCUSDT perp since Sep 2020 (first 30 days only build the map).")


EXPERIMENTS.update({"H21_liq_magnets": h21_liq_magnets, "H21b_liq_magnets_oi": h21b_liq_magnets_oi})


# ---------------------------------------------------------------- H22: GEX and the opening gap (edge board, 24 Dec)
def h22_gex_gap():
    y = _hist("yahoo_daily")
    sp = y[y.sym == "SPY"].sort_values("ts")   # tradable open; ^GSPC's official open is stale (void run 12:47:36)
    sp = sp[sp.ts >= pd.Timestamp("2011-01-01", tz="UTC")].dropna(subset=["o", "c", "tk_open", "tk"])
    o = bt.bars_from(sp.assign(tk=sp.tk_open), price="o")
    c = bt.bars_from(sp, price="c")
    px = pd.concat([o, c]).sort_index()                      # open and close bars interleaved
    px = px[~px.index.duplicated(keep="last")]
    is_open = pd.Series(px.index.isin(o.index), index=px.index)
    prev_close = c.reindex(px.index, method="ffill")          # at an open bar: the latest close, i.e. the previous day
    prev_close[~is_open] = np.nan
    gap = (px / prev_close - 1).where(is_open)
    g = _hist("squeeze_gex")
    cost = bt.COSTS_BPS["cme"]
    results, sigs = {}, {}

    def positions(z, thr):
        p = pd.Series(0.0, index=px.index)
        big = is_open & (gap.abs() >= thr) & z.notna()
        side = np.sign(gap) * np.where(z > 0, -1.0, 1.0)     # long gamma: fade; short gamma: follow
        p[big] = side[big]
        return p                                             # 0 at every close bar: flat overnight

    for win in (252, 504):
        zg = _z(g.set_index("tk")["gex"], win, win // 2).rename("z").reset_index()
        z = bt.asof(px.index, zg, ["z"])["z"].where(is_open)
        for thr in (0.0025, 0.005):
            k = f"win{win}_gap{thr * 100:.2f}"
            sigs[k] = (z, thr)
            results[k] = bt.backtest(positions(z, thr), px, cost, ppy=504)

    def placebo(name):
        z, thr = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(positions(s, thr), px, cost, ppy=504).pnl)), z

    # descriptive context (not part of the decision): open-to-close return after big gaps by GEX sign
    oc = (px.shift(-1) / px - 1).where(is_open)
    z0 = sigs["win252_gap0.25"][0]
    d = pd.DataFrame({"gap": gap, "oc": oc, "z": z0}).dropna()
    d = d[d.gap.abs() >= 0.0025]
    cont = np.sign(d.gap) * d.oc
    notes = (f"{len(d)} days with |gap| >= 0.25 % since 2011. Mean open-to-close move in the gap's direction (bp): "
             f"GEX z > 0 {cont[d.z > 0].mean() * 1e4:.1f} (n {(d.z > 0).sum()}), GEX z <= 0 {cont[d.z <= 0].mean() * 1e4:.1f} "
             f"(n {(d.z <= 0).sum()}). Positive = the gap extends. Two bars per day, so ppy = 504.")
    return gate.evaluate("H22_gex_gap", results, ppy=504, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H22_gex_gap"] = h22_gex_gap


# ---------------------------------------------------------------- H24: term-premium yield shocks (sell-side papers, 24 Dec)
def h24_term_premium_yield_shock():
    y = _hist("yahoo_daily")
    spy = y[y.sym == "SPY"].sort_values("ts")
    px = bt.bars_from(spy, price="ac")
    tp = pd.read_csv(paths.HIST / "threefytp10.csv")
    tp = pd.DataFrame({"ts": pd.to_datetime(tp.iloc[:, 0], utc=True), "v": pd.to_numeric(tp.iloc[:, 1], errors="coerce")}).dropna()
    tp["tk"] = tp.ts + pd.Timedelta(days=7)
    y10 = _hist("fred_daily"); y10 = y10[y10.sid == "DGS10"].dropna(subset=["v"])
    a10 = bt.asof(px.index, y10, ["v"])["v"]
    atp = bt.asof(px.index, tp, ["v"])["v"]
    d10 = (a10.shift(5) - a10.shift(25))                     # window ending 5 sessions ago: term premium known by then
    dtp = (atp.shift(5) - atp.shift(25))
    sig = d10.rolling(756, min_periods=500).std()
    cost = bt.COSTS_BPS["spot_etf"]
    bh = px.pct_change()
    results, trig = {}, {}

    def positions(k):
        t = (d10 > k * sig) & (dtp >= 0.5 * d10) & (d10 > 0)
        on = t.astype(float).rolling(20, min_periods=1).max()  # hold 20 sessions after any trigger
        return (1.0 - 0.5 * on).where(sig.notna(), 1.0), t

    for k in (1.5, 2.0):
        p, t = positions(k)
        trig[k] = t
        results[f"k{k}"] = _excess(bt.backtest(p, px, cost, ppy=252), bh)

    def placebo(name):
        k = float(name[1:])
        z = (d10 / sig)
        def stat(s):
            t = (s > k) & (dtp >= 0.5 * d10) & (d10 > 0)
            on = t.astype(float).rolling(20, min_periods=1).max()
            return stats.sharpe(_excess(bt.backtest((1.0 - 0.5 * on).where(sig.notna(), 1.0), px, cost, ppy=252), bh).pnl)
        return stat, z

    ep = {k: int((t & ~t.shift(1, fill_value=False)).sum()) for k, t in trig.items()}
    notes = f"Trigger episodes (starts): k1.5 {ep[1.5]}, k2.0 {ep[2.0]}. Term premium assumed known 7 days after its date."
    return gate.evaluate("H24_term_premium_yield_shock", results, ppy=252, placebo_fn=placebo, horizon=20, holdout_days=365, notes=notes)


EXPERIMENTS["H24_term_premium_yield_shock"] = h24_term_premium_yield_shock


def h25_calendar_month_seasonality():
    syms = tuple(s for s in sorted(_hist("yahoo_daily").sym.unique()) if s not in ("^GSPC", "GC=F"))
    px = _etf_px(syms)
    cost = 5.0
    me = px.groupby(px.index.to_period("M")).tail(1).index  # last trading day of each month (index in UTC)
    mpx = px.loc[me]
    mret = mpx.pct_change()  # return of the month ending at each month-end
    cal = pd.Series([d.month for d in mret.index], index=mret.index)

    def score(win):
        """At month-end t: mean return of the coming calendar month over the past years, known at t."""
        out = pd.DataFrame(np.nan, index=mret.index, columns=mret.columns)
        for i in range(len(mret.index) - 1):
            nxt = cal.iloc[i + 1]
            past = mret.iloc[: i + 1]
            past = past[cal.iloc[: i + 1].to_numpy() == nxt]
            if win:
                past = past.tail(win)
            ok = past.notna().sum() >= 8
            out.iloc[i] = past.mean().where(ok)
        return out

    def positions(sc, n):
        rk_hi = sc.rank(axis=1, ascending=False)
        rk_lo = sc.rank(axis=1, ascending=True)
        enough = (sc.notna().sum(axis=1) >= 18).astype(float)
        p = ((rk_hi <= n).astype(float) - (rk_lo <= n).astype(float)) / n
        p = p.mul(enough, axis=0).fillna(0.0)
        d = p.reindex(px.index).ffill().fillna(0.0)
        return d

    def run(sc, n):
        return _portfolio(positions(sc, n), px, cost)

    results, sigs = {}, {}
    for win, n in itertools.product((10, 0), (5, 9)):
        sc = score(win)
        k = f"win{win or 'all'}_n{n}"
        sigs[k] = (sc, n)
        r = run(sc, n)
        first = r.held[r.held > 0].index.min()
        results[k] = bt.Result(*(x[x.index >= first] if hasattr(x, "index") and not isinstance(x, pd.DataFrame) else x
                                 for x in (r.pnl, r.gross, r.cost, r.carry, r.held)), r.ppy, r.pos)

    def placebo(name):
        sc, n = sigs[name]
        rows = pd.Series(np.arange(len(sc)), index=sc.index)
        return (lambda s: stats.sharpe(run(_shift_rows(sc, s), n).pnl)), rows

    # overlap with H8 momentum (12-month, long-short) on the same universe
    mom = px.shift(0) / px.shift(252) - 1
    sc8 = mom.rank(axis=1, pct=True)
    p8 = _every(((sc8 >= 2 / 3).astype(float).div((sc8 >= 2 / 3).sum(axis=1).replace(0, np.nan), axis=0)
                 - (sc8 <= 1 / 3).astype(float).div((sc8 <= 1 / 3).sum(axis=1).replace(0, np.nan), axis=0)).fillna(0.0), 21)
    m8 = _portfolio(p8, px, cost).pnl
    cors = {k: round(float(v.pnl.corr(m8.reindex(v.pnl.index))), 3) for k, v in results.items()}
    return gate.evaluate("H25_calendar_month_seasonality", results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes=f"Universe {len(px.columns)} ETFs. Daily pnl correlation with 12-month long-short momentum: {cors}.")
EXPERIMENTS["H25_calendar_month_seasonality"] = h25_calendar_month_seasonality


def h26_copper_gold_rates():
    px = _etf_px(("GC=F", "IEF"))
    hg = pd.read_csv(paths.HIST / "hg_yahoo.csv", index_col=0, parse_dates=True)["hg"]
    hg.index = pd.to_datetime(hg.index, utc=True).normalize()
    px.index = px.index.normalize()
    px = px[~px.index.duplicated()]
    hg = hg[~hg.index.duplicated()].reindex(px.index).ffill(limit=3)
    ief = px["IEF"].dropna()
    ratio = np.log(hg / px["GC=F"]).reindex(ief.index)
    cost = 2.0
    bh_trend = {}
    results, sigs = {}, {}
    for L in (63, 126):
        sig = -np.sign(ratio.diff(L))
        tr = np.sign(np.log(ief).diff(L))
        pos = _every(sig.where(sig.notna(), 0.0).to_frame("IEF"), 21)["IEF"]
        pb = _every(tr.where(tr.notna(), 0.0).to_frame("IEF"), 21)["IEF"]
        r = bt.backtest(pos, ief, cost)
        b = bt.backtest(pb, ief, cost)
        ok = ratio.diff(L).notna() & tr.notna()
        first = ok[ok].index.min()
        ex = (r.pnl - b.pnl.reindex(r.pnl.index).fillna(0.0))
        m = r.pnl.index >= first
        results[f"L{L}"] = bt.Result(ex[m], r.gross[m], r.cost[m], r.carry[m], r.held[m], 252, r.pos)
        sigs[f"L{L}"] = (sig, b)

    def placebo(name):
        sig, b = sigs[name]
        rows = pd.Series(np.arange(len(sig)), index=sig.index)
        def stat(s):
            ss = pd.Series(sig.to_numpy()[s.to_numpy()], index=sig.index)
            p = _every(ss.where(ss.notna(), 0.0).to_frame("IEF"), 21)["IEF"]
            rr = bt.backtest(p, ief, cost)
            return stats.sharpe(rr.pnl - b.pnl.reindex(rr.pnl.index).fillna(0.0))
        return stat, rows
    raw = {k: round(np.sqrt(252) * stats.sharpe(bt.backtest(_every((-np.sign(ratio.diff(int(k[1:])))).fillna(0.0).to_frame("IEF"), 21)["IEF"], ief, cost).pnl), 2) for k in results}
    return gate.evaluate("H26_copper_gold_rates", results, ppy=252, placebo_fn=placebo, horizon=21, holdout_days=365,
                         notes=f"Scored as the difference with the IEF own-trend position. Raw annualised Sharpe of the copper/gold position alone (full sample, in-sample view): {raw}.")


EXPERIMENTS["H26_copper_gold_rates"] = h26_copper_gold_rates

# ---------------------------------------------------------------- H27: variance risk premium, adaptive model (Quant Guild video, 24 Dec)
def h27_vrp_adaptive():
    from . import vrp
    return vrp.h27_vrp_adaptive(_hist("yahoo_daily"), _hist("yahoo_vol"))


EXPERIMENTS["H27_vrp_adaptive"] = h27_vrp_adaptive


# ---------------------------------------------------------------- H28: BTC and the dollar (from the relationship scan, 24 Dec)
def h28_btc_dollar():
    from . import explore as X
    idx = X._wk_index("2010-07-01")
    cm = _hist("coinmetrics")
    b = cm[cm.asset == "btc"]
    bars = idx + pd.Timedelta(days=1, hours=5)                 # Sunday 02:00 UTC: Saturday's close is known
    px = bt.asof(bars, b, ["price"])["price"].dropna()
    y = _hist("yahoo_daily")
    fd = _hist("fred_daily")
    dol = {"uup": bt.asof(idx, y[y.sym == "UUP"], ["ac"])["ac"],
           "broad": bt.asof(idx, fd[fd.sid == "DTWEXBGS"].dropna(subset=["v"]), ["v"])["v"]}
    bh = px.pct_change()
    cost = bt.COSTS_BPS["crypto_spot"]
    results, sigs = {}, {}

    def pos_from(z, thr):
        p = (z < thr).astype(float)
        p[z.isna()] = 0.0
        return p

    for name, s in dol.items():
        z = X._ez(np.log(s).diff(13))
        z.index = bars
        z = z.reindex(px.index)
        for thr in (0.0, 0.5):
            k = f"{name}_thr{thr:+.1f}"
            sigs[k] = (z, thr)
            results[k] = _excess(bt.backtest(pos_from(z, thr), px, cost, ppy=52), bh)
    results = {k: v for k, v in results.items() if v.pnl.notna().sum() > 200}

    def placebo(name):
        z, thr = sigs[name]
        return (lambda s: stats.sharpe(_excess(bt.backtest(pos_from(s, thr), px, cost, ppy=52), bh).pnl)), z

    raw = {k: bt.backtest(pos_from(*sigs[k]), px, cost, ppy=52).metrics() for k in results}
    hold = bt.backtest(pd.Series(1.0, index=px.index), px, cost, ppy=52).metrics()
    notes = ("Raw (not excess) net metrics: " + "; ".join(f"{k}: Sharpe {m['sharpe_ann']:.2f}, max DD {m['max_dd']:.0%}, "
             f"exposure {m['exposure']:.0%}" for k, m in raw.items()) +
             f". Buy and hold BTC: Sharpe {hold['sharpe_ann']:.2f}, max DD {hold['max_dd']:.0%}. Weekly bars, ppy 52.")
    return gate.evaluate("H28_btc_dollar", results, ppy=52, placebo_fn=placebo, horizon=13, holdout_days=365, notes=notes)


EXPERIMENTS["H28_btc_dollar"] = h28_btc_dollar


# ---------------------------------------------------------------- H29: bond hedge by the stock-bond correlation (edge board 19, F2)
def h29_bond_hedge_corr():
    y = _hist("yahoo_daily")
    px = {s: bt.bars_from(y[y.sym == s], price="ac") for s in ("SPY", "IEF", "SHY")}
    P = pd.DataFrame(px).dropna()
    r = P.pct_change()
    leg = (1 + (r.IEF - r.SHY).fillna(0.0)).cumprod()          # the bond leg's excess over cash
    bh = leg.pct_change()
    lr = np.log(P).diff()
    cost = bt.COSTS_BPS["spot_etf"]
    results, sigs = {}, {}

    def pos_from(c, thr):
        p = (c < thr).astype(float)
        p[c.isna()] = 0.0
        return p

    for win in (63, 126):
        c = lr.SPY.rolling(win).corr(lr.IEF)
        for thr in (0.0, 0.2):
            k = f"win{win}_thr{thr:+.1f}"
            sigs[k] = (c, thr)
            results[k] = _excess(bt.backtest(pos_from(c, thr), leg, cost, ppy=252), bh)

    def placebo(name):
        c, thr = sigs[name]
        return (lambda s: stats.sharpe(_excess(bt.backtest(pos_from(s, thr), leg, cost, ppy=252), bh).pnl)), c

    # context: the 60/40 with and without the rule (raw, not excess)
    c0, t0 = sigs["win126_thr+0.0"]
    held = pos_from(c0, t0).shift(1).fillna(0.0)
    p_rule = 0.6 * r.SPY + 0.4 * (held * r.IEF + (1 - held) * r.SHY)
    p_stat = 0.6 * r.SPY + 0.4 * r.IEF
    def mm(x):
        x = x.dropna(); eq = (1 + x).cumprod()
        return f"Sharpe {x.mean() / x.std() * np.sqrt(252):.2f}, max DD {(eq / eq.cummax() - 1).min():.0%}, 2022 {((1 + x[x.index.year == 2022]).prod() - 1):.0%}"
    notes = (f"Context (raw, win126 thr 0): 60/40 with the rule: {mm(p_rule)}; static 60/40: {mm(p_stat)}. "
             f"Share of days in IEF: {held.mean():.0%}.")
    return gate.evaluate("H29_bond_hedge_corr", results, ppy=252, placebo_fn=placebo, horizon=20, holdout_days=365, notes=notes)


EXPERIMENTS["H29_bond_hedge_corr"] = h29_bond_hedge_corr


# ---------------------------------------------------------------- H30: fade the unexplained move (attribution, 24 Dec)
def h30_factor_residual_reversal():
    from . import attribution
    return attribution.h30()


EXPERIMENTS["H30_factor_residual_reversal"] = h30_factor_residual_reversal


def h31_factor_residual_weekly():
    from . import attribution
    return attribution.h30(weekly=True)


EXPERIMENTS["H31_factor_residual_weekly"] = h31_factor_residual_weekly


# ---------------------------------------------------------------- H32: volatility-managed S&P (edge board 19, F1)
def h32_vol_managed_spx():
    from . import relations
    y = _hist("yahoo_daily")
    px = bt.bars_from(y[y.sym == "SPY"], price="ac")
    V = relations.weekly_var_forecasts()
    V.index = pd.DatetimeIndex(V.index).tz_localize("UTC") + pd.Timedelta(hours=21)   # known at Friday's close
    bh = px.pct_change()
    cost = bt.COSTS_BPS["cme"]
    results, sigs = {}, {}

    def pos_from(v, cap):
        tgt = v.expanding(52).median().shift(1)                  # target from past forecasts only
        w = (tgt / v).clip(upper=cap)
        return w.reindex(px.index).ffill().fillna(0.0)

    for kind in ("har_vix", "vix_only"):
        v = V[kind].dropna()
        for cap in (1.5, 2.0):
            k = f"{kind}_cap{cap}"
            sigs[k] = (v, cap)
            results[k] = _excess(bt.backtest(pos_from(v, cap), px, cost, ppy=252), bh)

    def placebo(name):
        v, cap = sigs[name]
        return (lambda s: stats.sharpe(_excess(bt.backtest(pos_from(s, cap), px, cost, ppy=252), bh).pnl)), v

    raw = {k: bt.backtest(pos_from(*sigs[k]), px, cost, ppy=252).metrics() for k in results}
    hold = bt.backtest(pd.Series(1.0, index=px.index), px, cost, ppy=252).metrics()
    notes = ("Raw net metrics: " + "; ".join(f"{k}: Sharpe {m['sharpe_ann']:.2f}, vol {m['vol_ann']:.0%}, max DD {m['max_dd']:.0%}, "
             f"avg exposure {m['exposure']:.2f}" for k, m in raw.items()) +
             f". SPY held: Sharpe {hold['sharpe_ann']:.2f}, vol {hold['vol_ann']:.0%}, max DD {hold['max_dd']:.0%}.")
    return gate.evaluate("H32_vol_managed_spx", results, ppy=252, placebo_fn=placebo, horizon=5, holdout_days=365, notes=notes)


EXPERIMENTS["H32_vol_managed_spx"] = h32_vol_managed_spx


# ---------------------------------------------------------------- H33: SVXY premium, vol-targeted, curve exit (Pau, 24 Dec)
def h33_svxy_premium_managed():
    v = _hist("yahoo_vol")
    px = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    vix = bt.bars_from(v[v.sym == "^VIX"], price="c").reindex(px.index).ffill()
    vix3 = bt.bars_from(v[v.sym == "^VIX3M"], price="c").reindex(px.index).ffill()
    r = px.pct_change()
    rv = r.rolling(21).std() * np.sqrt(252)
    inverted = vix >= vix3
    cost = 5.0
    results, sigs = {}, {}

    def pos_from(score, tgt, filt):
        w = (tgt / score).clip(upper=1.0)
        if filt:
            w = w.where(~inverted, 0.0)
        return w.fillna(0.0)

    for tgt in (0.20, 0.35):
        for filt in (False, True):
            k = f"tv{int(tgt * 100)}_{'term' if filt else 'none'}"
            sigs[k] = (tgt, filt)
            results[k] = bt.backtest(pos_from(rv, tgt, filt), px, cost, ppy=252)

    def placebo(name):
        tgt, filt = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(pos_from(s, tgt, filt), px, cost, ppy=252).pnl)), rv

    hold = bt.backtest(pd.Series(1.0, index=px.index), px, cost, ppy=252)
    lines = []
    for k, res in {**results, "hold_SVXY": hold}.items():
        m = res.metrics()
        p = res.pnl
        yr = (1 + p).groupby(p.index.year).prod() - 1
        def ep(a, b):
            q = p[(p.index >= pd.Timestamp(a, tz="UTC")) & (p.index <= pd.Timestamp(b, tz="UTC"))]
            return (1 + q).prod() - 1
        lines.append(f"{k}: return {m['ret_ann']:.1%}/yr, vol {m['vol_ann']:.0%}, Sharpe {m['sharpe_ann']:.2f}, max DD {m['max_dd']:.0%}, "
                     f"Feb 2018 {ep('2018-02-01', '2018-02-28'):.0%}, Mar 2020 {ep('2020-02-20', '2020-03-31'):.0%}, "
                     f"Aug 2024 {ep('2024-07-25', '2024-08-15'):.0%}, Apr 2025 {ep('2025-04-01', '2025-04-30'):.0%}, "
                     f"worst year {yr.min():.0%} ({yr.idxmin()}), avg weight {res.held.mean():.2f}")
    notes = "Raw (absolute) results, full sample:\n\n" + "\n".join(f"- {l}" for l in lines)
    return gate.evaluate("H33_svxy_premium_managed", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H33_svxy_premium_managed"] = h33_svxy_premium_managed


# ---------------------------------------------------------------- H34: SVXY with a Markov regime exit (Pau, 24 Dec)
def _tails(res):
    p = res.pnl.dropna()
    wk = (1 + p).resample("W").prod() - 1
    q = p.quantile(0.01)
    m = res.metrics()
    def ep(a, b):
        x = p[(p.index >= pd.Timestamp(a, tz="UTC")) & (p.index <= pd.Timestamp(b, tz="UTC"))]
        return (1 + x).prod() - 1
    return (f"return {m['ret_ann']:.1%}/yr, Sharpe {m['sharpe_ann']:.2f}, max DD {m['max_dd']:.0%}, worst day {p.min():.1%}, "
            f"worst week {wk.min():.1%}, CVaR 1 % {p[p <= q].mean():.1%}, skew {p.skew():.1f}, time in {(res.held > 0).mean():.0%}; "
            f"Feb 2018 {ep('2018-02-01', '2018-02-28'):.0%}, Mar 2020 {ep('2020-02-20', '2020-03-31'):.0%}, Aug 2024 {ep('2024-07-25', '2024-08-15'):.0%}, "
            f"Apr 2025 {ep('2025-04-01', '2025-04-30'):.0%}")


def h34_svxy_markov_exit():
    from . import regime
    v = _hist("yahoo_vol")
    px = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    vix_all = bt.bars_from(v[v.sym == "^VIX"], price="c")
    ph, params = regime.p_high_tomorrow(vix_all)
    ph = ph.reindex(px.index).ffill()
    vix = vix_all.reindex(px.index).ffill()
    vix3 = bt.bars_from(v[v.sym == "^VIX3M"], price="c").reindex(px.index).ffill()
    inverted = vix >= vix3
    rv = px.pct_change().rolling(21).std() * np.sqrt(252)
    cost = 5.0
    base = (0.35 / rv).clip(upper=1.0)

    def pos_from(p, thr, curve):
        w = base.where(~(p > thr), 0.0)
        if curve:
            w = w.where(~inverted, 0.0)
        w[p.isna()] = 0.0
        return w.fillna(0.0)

    results, sigs = {}, {}
    for thr in (0.5, 0.3):
        for curve in (False, True):
            k = f"mk{int(thr * 100)}{'_curve' if curve else ''}"
            sigs[k] = (thr, curve)
            results[k] = bt.backtest(pos_from(ph, thr, curve), px, cost, ppy=252)

    def placebo(name):
        thr, curve = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(pos_from(s, thr, curve), px, cost, ppy=252).pnl)), ph

    h33 = bt.backtest(base.where(~inverted, 0.0).fillna(0.0), px, cost, ppy=252)
    hold = bt.backtest(pd.Series(1.0, index=px.index), px, cost, ppy=252)
    hit = pd.DataFrame({"p": ph, "next": px.pct_change().shift(-1)}).dropna()
    worst = hit.next.nsmallest(20)
    lines = [f"- {k}: {_tails(r)}" for k, r in results.items()] + [f"- H33 tv35 + curve: {_tails(h33)}", f"- SVXY held: {_tails(hold)}"]
    notes = ("Raw (absolute) results and tails, full sample:\n\n" + "\n".join(lines) +
             f"\n\nMarkov model: P(high tomorrow) > 0.5 on {(ph > 0.5).mean():.0%} of days; before the 20 worst SVXY days it was above 0.5 "
             f"on {(hit.p[worst.index] > 0.5).sum()} and above 0.3 on {(hit.p[worst.index] > 0.3).sum()}. Fitted VIX levels by state "
             f"(calm, high) in {max(params)}: {params[max(params)]['mu_vix']}; transition matrix {params[max(params)]['A']}.")
    return gate.evaluate("H34_svxy_markov_exit", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H34_svxy_markov_exit"] = h34_svxy_markov_exit


# ---------------------------------------------------------------- H35: short-vol premium in spot ETFs, small drawdown (Pau)
def h35_svxy_spot_lowdd():
    v, d = _hist("yahoo_vol"), _hist("yahoo_daily")
    px = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    idx = px.index
    other = {s: bt.bars_from(d[d.sym == s], price="ac").reindex(idx).ffill() for s in ("IEF", "GLD")}
    vix = bt.bars_from(v[v.sym == "^VIX"], price="c").reindex(idx).ffill()
    vix3 = bt.bars_from(v[v.sym == "^VIX3M"], price="c").reindex(idx).ffill()
    inverted = vix >= vix3
    closes = {"SVXY": px, **other}
    rets = pd.DataFrame({k: c.pct_change() for k, c in closes.items()})
    cost = 5.0

    def weights(tv, div, inv):
        cols = ["SVXY", "IEF", "GLD"] if div else ["SVXY"]
        iv = 1 / rets[cols].rolling(63).std()
        w = iv.div(iv.sum(1), axis=0)
        port_vol = (rets[cols] * w.shift(1)).sum(1).rolling(63).std() * np.sqrt(252)
        w = w.mul((tv / port_vol).clip(upper=1e9), axis=0)
        w = w.div(w.sum(1).clip(lower=1.0), axis=0)          # no leverage
        w["SVXY"] = w["SVXY"].where(~inv, 0.0)
        return w.fillna(0.0)

    def run(tv, div, inv=inverted):
        w = weights(tv, div, inv)
        parts = [bt.backtest(w[c], closes[c], cost, ppy=252) for c in w.columns]
        r0 = parts[0]
        tot = lambda a: sum(getattr(p, a) for p in parts)
        return bt.Result(tot("pnl"), tot("gross"), tot("cost"), tot("carry"), tot("held"), 252, sum(p.pos for p in parts))

    results, sigs = {}, {}
    for tv in (0.10, 0.15):
        for div in (False, True):
            k = f"tv{int(tv * 100)}{'_ief_gld' if div else '_svxy'}"
            sigs[k] = (tv, div)
            results[k] = run(tv, div)

    def placebo(name):
        tv, div = sigs[name]
        return (lambda s: stats.sharpe(run(tv, div, s.astype(bool)).pnl)), inverted.astype(float)

    lines = [f"- {k}: {_tails(r)}" for k, r in results.items()]
    notes = "Raw (absolute) results and tails, full sample since 2012:\n\n" + "\n".join(lines)
    return gate.evaluate("H35_svxy_spot_lowdd", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H35_svxy_spot_lowdd"] = h35_svxy_spot_lowdd


# ---------------------------------------------------------------- H36: SVXY + VIXM term spread in spot ETPs (Pau)
def h36_svxy_vixm_term():
    v, e = _hist("yahoo_vol"), _hist("yahoo_vix_etp")
    sv = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    idx = sv.index
    vm = bt.bars_from(e[e.sym == "VIXM"], price="ac").reindex(idx).ffill()
    vix = bt.bars_from(v[v.sym == "^VIX"], price="c").reindex(idx).ffill()
    vix3 = bt.bars_from(v[v.sym == "^VIX3M"], price="c").reindex(idx).ffill()
    inverted = vix >= vix3
    closes = {"SVXY": sv, "VIXM": vm}
    rets = pd.DataFrame({k: c.pct_change() for k, c in closes.items()})
    cost = 5.0

    def run(h, curve, inv=inverted):
        base = pd.DataFrame({"SVXY": 1.0, "VIXM": h}, index=idx) / (1 + h)
        pv = (rets * base).sum(1).rolling(63).std() * np.sqrt(252)
        w = base.mul((0.15 / pv).clip(upper=1.0), axis=0)        # total weight <= 1
        if curve:
            w = w.mul((~inv).astype(float), axis=0)
        w = w.fillna(0.0)
        parts = [bt.backtest(w[c], closes[c], cost, ppy=252) for c in w.columns]
        tot = lambda a: sum(getattr(p, a) for p in parts)
        return bt.Result(tot("pnl"), tot("gross"), tot("cost"), tot("carry"), tot("held"), 252, sum(p.pos for p in parts))

    results, sigs = {}, {}
    for h in (0.5, 1.0):
        for curve in (False, True):
            k = f"h{int(h * 100)}{'_curve' if curve else ''}"
            sigs[k] = (h, curve)
            results[k] = run(h, curve)

    def placebo(name):
        h, curve = sigs[name]
        if not curve:
            return None
        return (lambda s: stats.sharpe(run(h, True, s.astype(bool)).pnl)), inverted.astype(float)

    def plc(name):
        out = placebo(name)
        if out is None:      # no signal to shift: placebo on the curve arm with the same h
            return placebo(name + "_curve")
        return out

    lines = [f"- {k}: {_tails(r)}" for k, r in results.items()]
    notes = "Raw (absolute) results and tails, full sample since 2011:\n\n" + "\n".join(lines)
    return gate.evaluate("H36_svxy_vixm_term", results, ppy=252, placebo_fn=plc, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H36_svxy_vixm_term"] = h36_svxy_vixm_term


# ---------------------------------------------------------------- H37: the video's VRP rule traded with SVXY (Pau)
def _har_vol21(spy_close):
    """SPY realised vol over the next 21 days (vol points) from a HAR on daily/weekly/monthly realised variance.
    Expanding OLS refit at each month end on rows whose 21-day target was complete by then."""
    r2 = np.log(spy_close).diff() ** 2 * 252
    X = pd.DataFrame({"c": 1.0, "d": r2, "w": r2.rolling(5).mean(), "m": r2.rolling(22).mean()})
    y = r2[::-1].rolling(21).mean()[::-1].shift(-1)          # mean of days t+1..t+21
    ok = X.notna().all(1)
    out = pd.Series(np.nan, index=X.index)
    pos = {t: i for i, t in enumerate(X.index)}
    ends = set(X.index.to_series().groupby([X.index.year, X.index.month]).max())
    beta = None
    for i, t in enumerate(X.index):
        if beta is not None and ok.iloc[i]:
            out.iloc[i] = 100 * np.sqrt(max(float(X.iloc[i].to_numpy() @ beta), 1e-4))
        if t in ends:
            last = pos[t] - 21                                 # targets complete by t
            m = ok & y.notna()
            m.iloc[max(last, 0):] = False
            if m.sum() > 500:
                A, b = X[m].to_numpy(), y[m].to_numpy()
                beta = np.linalg.lstsq(A, b, rcond=None)[0]
    return out


def h37_svxy_vrp_rule():
    v = _hist("yahoo_vol")
    spy = bt.bars_from(v[v.sym == "SPY"], price="ac")
    vix_all = bt.bars_from(v[v.sym == "^VIX"], price="c")
    fc = _har_vol21(spy)
    px = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    idx = px.index
    gap = (vix_all.reindex(idx).ffill() - fc.reindex(idx).ffill())
    rv = px.pct_change().rolling(21).std() * np.sqrt(252)
    tvw = (0.35 / rv).clip(upper=1.0)
    cost = 5.0

    def pos_from(score, thr, tv):
        w = (score > thr).astype(float) * (tvw if tv else 1.0)
        w[score.isna()] = 0.0
        return w.fillna(0.0)

    results, sigs = {}, {}
    for thr in (0.0, 3.0, 6.0):
        for tv in (False, True):
            k = f"thr{thr:.0f}{'_tv35' if tv else '_full'}"
            sigs[k] = (thr, tv)
            results[k] = bt.backtest(pos_from(gap, thr, tv), px, cost, ppy=252)

    def placebo(name):
        thr, tv = sigs[name]
        return (lambda s: stats.sharpe(bt.backtest(pos_from(s, thr, tv), px, cost, ppy=252).pnl)), gap

    hold = bt.backtest(pd.Series(1.0, index=idx), px, cost, ppy=252)
    sp = pd.DataFrame({"vix": vix_all, "fc": fc, "real": (np.log(spy).diff() ** 2 * 252)[::-1].rolling(21).mean()[::-1].shift(-1) ** 0.5 * 100}).dropna()
    lines = [f"- {k}: {_tails(r)}" for k, r in results.items()] + [f"- SVXY held: {_tails(hold)}"]
    notes = (f"HAR forecast vs realised next 21 days (SPY, {len(sp)} days): mean forecast {sp.fc.mean():.1f}, realised {sp.real.mean():.1f}, "
             f"VIX {sp.vix.mean():.1f}; VIX - forecast > 0 on {(sp.vix > sp.fc).mean():.0%} of days. Share of SVXY days with gap > 0 / 3 / 6: "
             f"{(gap > 0).mean():.0%} / {(gap > 3).mean():.0%} / {(gap > 6).mean():.0%}.\n\nRaw (absolute) results and tails, full sample:\n\n" + "\n".join(lines))
    return gate.evaluate("H37_svxy_vrp_rule", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H37_svxy_vrp_rule"] = h37_svxy_vrp_rule


# ---------------------------------------------------------------- H38: SVXY + monthly OTM VIX calls (model prices, Pau)
def _b76_call(F, K, T, iv):
    from scipy.stats import norm
    if T <= 0:
        return max(F - K, 0.0)
    s = iv * np.sqrt(T / 365)
    d1 = (np.log(F / K) + s * s / 2) / s
    return F * norm.cdf(d1) - K * norm.cdf(d1 - s)


def _vix_call(vix, vix3, vvix, K, dte):
    F = vix3 + (vix - vix3) * np.exp(-dte / 45)
    iv = vvix / 100 * (30 / max(dte, 5)) ** 0.25 + 0.4 * max(np.log(K / F), 0.0)
    return _b76_call(F, K, dte, iv), F


def h38_svxy_vix_calls():
    v = _hist("yahoo_vol")
    px = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    idx = px.index
    g = lambda s: bt.bars_from(v[v.sym == s], price="c").reindex(idx).ffill()
    vix, vix3, vvix = g("^VIX"), g("^VIX3M"), g("^VVIX")
    r = px.pct_change().fillna(0.0)
    month = pd.Series(idx.year * 100 + idx.month, index=idx)
    roll = month.ne(month.shift()).to_numpy()
    half_spread, etf = 0.05, 5e-4

    def run(b, mny):
        eq, sv, n, K, expiry = 1.0, 0.0, 0.0, 0.0, None
        out = []
        for i, t in enumerate(idx):
            sv *= 1 + r.iloc[i]
            opt = 0.0
            if n:
                dte = (expiry - t).days
                opt = n * _vix_call(vix.iloc[i], vix3.iloc[i], vvix.iloc[i], K, dte)[0]
            eq = sv + opt
            if roll[i] and np.isfinite(vvix.iloc[i]) and i > 0:
                cash = sv + opt * (1 - half_spread) - (eq - opt) * 0 
                eq = cash
                prem, F = _vix_call(vix.iloc[i], vix3.iloc[i], vvix.iloc[i], 0.0 + mny * (vix3.iloc[i]), 75)
                K = mny * F
                prem = _vix_call(vix.iloc[i], vix3.iloc[i], vvix.iloc[i], K, 75)[0]
                spend = b * eq
                n = spend / (prem * (1 + half_spread)) if prem > 1e-6 else 0.0
                new_sv = eq - spend
                eq_cost = abs(new_sv - sv) * etf
                sv = new_sv - eq_cost
                expiry = t + pd.Timedelta(days=75)
                eq = sv + n * prem
            elif i == 0:
                sv = 1.0
                eq = 1.0
            out.append(eq)
        e = pd.Series(out, index=idx)
        p = e.pct_change().iloc[1:]
        z = pd.Series(1.0, index=p.index)
        zero = p * 0
        return bt.Result(p, p, zero, zero, z, 252, z)

    results = {}
    for b in (0.005, 0.01):
        for mny in (1.3, 1.8):
            results[f"b{b * 1000:.0f}pm_k{mny}"] = run(b, mny)
    hold = run(0.0, 1.3)
    cal = []
    for t in pd.to_datetime(["2015-06-01", "2017-11-01", "2018-02-01", "2020-03-02", "2024-08-01"]).tz_localize("UTC"):
        i = idx.searchsorted(t)
        c, F = _vix_call(vix.iloc[i], vix3.iloc[i], vvix.iloc[i], 1.3 * vix3.iloc[i], 75)
        cal.append(f"{idx[i].date()}: VIX {vix.iloc[i]:.1f}, F {F:.1f}, K {1.3 * F:.1f}, call {c:.2f}")
    lines = [f"- {k}: {_tails(r)}" for k, r in results.items()] + [f"- SVXY held (same loop, b = 0): {_tails(hold)}"]
    notes = ("MODEL PRICES (no VIX option data): Black-76 on F(T) = VIX3M + (VIX - VIX3M) exp(-T/45), IV = VVIX (30/T)^0.25 "
             "+ 0.4 ln(K/F), 5 % of premium each side. Sample 75-day call prices: " + "; ".join(cal) +
             ".\n\nRaw (absolute) results and tails, full sample:\n\n" + "\n".join(lines))
    return gate.evaluate("H38_svxy_vix_calls", results, ppy=252, placebo_fn=None, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H38_svxy_vix_calls"] = h38_svxy_vix_calls


# ---------------------------------------------------------------- H39: the volatility traffic light (edge board 21-22)
def h39_vol_light():
    from . import semaforo
    return semaforo.h39_vol_light()


EXPERIMENTS["H39_vol_light"] = h39_vol_light


# ---------------------------------------------------------------- H40: the video's traffic light, as rules (Pau)
def h40_vol_light_rules():
    v, e, d = _hist("yahoo_vol"), _hist("yahoo_vix_etp"), _hist("yahoo_daily")
    sv = bt.bars_from(v[v.sym == "SVXY"], price="ac")
    idx = sv.index
    P = {"SVXY": sv, "GLD": bt.bars_from(d[d.sym == "GLD"], price="ac").reindex(idx).ffill(),
         "VIXM": bt.bars_from(e[e.sym == "VIXM"], price="ac").reindex(idx).ffill()}
    vixs = bt.bars_from(v[v.sym == "^VIX"], price="c")
    vix3s = bt.bars_from(v[v.sym == "^VIX3M"], price="c")
    full = pd.DataFrame({"vix": vixs, "vix3": vix3s}).ffill()
    full["ratio"] = full.vix / full.vix3
    cost = 5.0

    def pct(s):                      # expanding percentile of today's reading, history since 1990 / 2006
        s = s.dropna()
        out = s.expanding(500).apply(lambda x: (x[:-1] < x[-1]).mean() if len(x) > 1 else np.nan, raw=True)
        return out.reindex(idx).ffill()

    pcts = {"vix": pct(full.vix), "ratio": pct(full.ratio)}

    def light(p):
        s = pd.Series(np.nan, index=idx)
        s[p < 0.60] = 1; s[(p >= 0.60) & (p < 0.9735)] = 2; s[p >= 0.9735] = 3
        return s

    def run(lt, delay):
        parts = []
        for j, a in enumerate(("SVXY", "GLD", "VIXM"), start=1):
            parts.append(bt.backtest((lt == j).astype(float), P[a], cost, delay=delay, ppy=252))
        tot = lambda k: sum(getattr(p, k) for p in parts)
        return bt.Result(tot("pnl"), tot("gross"), tot("cost"), tot("carry"), tot("held"), 252, lt)

    results, sigs = {}, {}
    for m in ("vix", "ratio"):
        for delay, nm in ((1, "close"), (2, "next")):
            k = f"{m}_{nm}"
            sigs[k] = (m, delay)
            results[k] = run(light(pcts[m]), delay)

    def placebo(name):
        m, delay = sigs[name]
        return (lambda s: stats.sharpe(run(light(s), delay).pnl)), pcts[m]

    legs = []
    for m in ("vix", "ratio"):
        lt = light(pcts[m])
        sh = {a: float((lt == j).mean()) for j, a in enumerate(("SVXY", "GLD", "VIXM"), start=1)}
        for j, a in enumerate(("SVXY", "GLD", "VIXM"), start=1):
            r = bt.backtest((lt == j).astype(float), P[a], cost, delay=1, ppy=252)
            legs.append(f"  - {m} · {a} only in its state ({sh[a]:.0%} of days): {_tails(r)}")
    hold = bt.backtest(pd.Series(1.0, index=idx), P["SVXY"], cost, ppy=252)
    lines = [f"- {k}: {_tails(r)}" for k, r in results.items()] + [f"- SVXY held: {_tails(hold)}"]
    notes = ("Raw results and tails, full sample since 2011 (VIXM for the long-vol leg):\n\n" + "\n".join(lines) +
             "\n\nEach leg alone (rest of the time in cash), same-close execution:\n\n" + "\n".join(legs))
    return gate.evaluate("H40_vol_light_rules", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=notes)


EXPERIMENTS["H40_vol_light_rules"] = h40_vol_light_rules
# ---------------------------------------------------------------- H41: WTI day direction (Pau's oil model)
OIL_FEATS = {"mkt": ["crack_chg", "dxy_chg", "wti_ret"], "mkt_cush": ["crack_chg", "dxy_chg", "wti_ret", "cush_chg"]}


def oil_panel():
    """One row per WTI trading day, indexed by the close (tk). Features only from what is known before that day's
    open (23:00 UTC the evening before): yesterday's closes and the last EIA Cushing report out by then."""
    e = _hist("energy_daily")
    px = {s: e[e.sym == s].set_index("ts").sort_index() for s in ("CL=F", "RB=F", "HO=F", "DX-Y.NYB")}
    cl = px["CL=F"]
    cl = cl[(cl.o > 0) & (cl.c > 0) & ((cl.c / cl.o - 1).abs() < 0.3)]   # April 2020 negative prints out
    d = pd.DataFrame({"o": cl.o, "c": cl.c, "tk": cl.tk, "tk_open": cl.tk_open})
    for s, k in (("RB=F", "rb"), ("HO=F", "ho"), ("DX-Y.NYB", "dxy")):
        d[k] = px[s].c.reindex(d.index).ffill(limit=3)
    crack = (2 * d.rb * 42 + d.ho * 42 - 3 * d.c) / 3                    # 3:2:1, $/bbl
    raw = pd.DataFrame({"crack_chg": crack.diff() / d.c, "dxy_chg": d.dxy.pct_change(), "wti_ret": d.c.pct_change()})
    d = d.join(raw.shift(1))                                              # yesterday's values only
    w = _hist("eia_weekly")
    w = w[w.sid == "cushing"].sort_values("ts")
    w = w.assign(cush_chg=w.v.pct_change())[["tk", "cush_chg"]]
    d["cush_chg"] = bt.asof(pd.DatetimeIndex(d.tk_open), w, ["cush_chg"])["cush_chg"].to_numpy()
    d["y"] = (d.c > d.o).astype(float)
    d["r"] = d.c / d.o - 1
    d = d[d.index >= pd.Timestamp("2004-06-01", tz="UTC")].dropna(subset=OIL_FEATS["mkt_cush"] + ["r"])
    return d.set_index(pd.DatetimeIndex(d.tk)).drop(columns=["tk"])


def oil_model(kind):
    if kind == "lgbm":
        import lightgbm as lgb   # Pau's parameters
        return lgb.LGBMClassifier(n_estimators=150, learning_rate=0.03, max_depth=4, num_leaves=15, subsample=0.8,
                                  subsample_freq=1, random_state=42, verbose=-1)
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=500))


def oil_probs(d, feats, kind, min_train=750, refit=63):
    """Expanding-window probability that the day closes green: the model used on day t was fitted on days whose
    outcome was known before t (all earlier rows), refitted every `refit` days."""
    X, y = d[feats].to_numpy(), d.y.to_numpy()
    p = np.full(len(d), np.nan)
    for a in range(min_train, len(d), refit):
        m = oil_model(kind).fit(X[:a], y[:a])
        p[a:a + refit] = m.predict_proba(X[a:a + refit])[:, 1]
    return pd.Series(p, index=d.index)


def oil_result(prob, d, thr, cost):
    pos = pd.Series(np.where(prob > thr, 1.0, np.where(prob < 1 - thr, -1.0, 0.0)), index=d.index)
    pos[prob.isna()] = 0.0
    gross = pos * d.r
    cst = pos.abs() * 2 * cost / 1e4
    ok = prob.notna()
    return bt.Result((gross - cst)[ok], gross[ok], cst[ok], gross[ok] * 0, pos[ok], 252, pos)


def h41_oil_direction():
    d = oil_panel()
    cost = bt.COSTS_BPS["cme"]
    bh = d.r
    results, probs, notes = {}, {}, []
    for fs, feats in OIL_FEATS.items():
        for kind in ("lgbm", "logit"):
            pr = oil_probs(d, feats, kind)
            probs[(fs, kind)] = pr
            ok = pr.notna()
            auc_ok = d.y[ok]
            from sklearn.metrics import roc_auc_score
            notes.append(f"{fs}/{kind}: AUC {roc_auc_score(auc_ok, pr[ok]):.3f}")
            for thr in (0.55, 0.60):
                k = f"{fs}_{kind}_thr{thr:.2f}"
                res = oil_result(pr, d, thr, cost)
                act = res.held != 0
                hit = float((np.sign(res.held[act]) == np.sign(d.r.reindex(res.held.index)[act])).mean()) if act.any() else float("nan")
                notes.append(f"{k}: {int(act.sum())} signal days, hit {hit:.1%}")
                results[k] = _excess(res, bh)

    def placebo(name):
        fs, kind, thr = name.split("_thr")[0].rsplit("_", 1)[0], name.split("_thr")[0].rsplit("_", 1)[1], float(name.split("_thr")[1])
        return (lambda s: stats.sharpe(_excess(oil_result(s, d, thr, cost), bh).pnl)), probs[(fs, kind)]

    base = float(d.y.mean())
    txt = (f"Sample {d.index[0]:%Y-%m-%d} to {d.index[-1]:%Y-%m-%d}, {len(d)} days; green days {base:.1%}. "
           "Hit = share of signal days whose open-to-close move had the predicted sign (Pau's «winrate»). " + " · ".join(notes))
    return gate.evaluate("H41_oil_direction", results, ppy=252, placebo_fn=placebo, horizon=1, holdout_days=365, notes=txt)


EXPERIMENTS["H41_oil_direction"] = h41_oil_direction

from .fx1 import experiment as _fx1  # noqa: E402  FX Repricing Engine (FX*)
EXPERIMENTS.update({"FX1_rate_repricing": _fx1})
from .fx2 import experiment as _fx2  # noqa: E402
EXPERIMENTS.update({"FX2_fx_brain": _fx2})
