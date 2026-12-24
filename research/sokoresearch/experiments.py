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
