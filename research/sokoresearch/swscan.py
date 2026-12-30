"""SW1 / SW2: the stock scanner's setups on S&P 500 point-in-time members, with the regime filter and an XGBoost ranker.

Data (never in the repo, built by `build`):
  hist/sp500_pit_daily.parquet   sym, d, o, h, l, c, v (split-adjusted, Yahoo v8 chart) and craw (unadjusted close)
  hist/sp500_pit_members.csv     ticker, start_date, end_date (github.com/fja05680/sp500 «Ticker Intervals»)
  hist/sp500_sectors.csv         ticker, gics (current components' GICS; Yahoo search sector for the others)
  hist/sw_etf_daily.parquet      SPY, the 11 SPDR sectors and ^VIX
  hist/sw_fred_monthly.parquet   CFNAIMA3, CPILFESL (monthly) and DFF (monthly mean)

The setups are a line-by-line port of collector.mjs `swCompute` (engine v63): breakout `brk`, gap `ep`, tight base
`vcp`, 52-week-low breakdown `bd` (the refuted RSI(2) pullback is left out). Survivorship: Yahoo has no prices for
about a third of the members since 2004, so a pass here cannot promote; a rejection is informative.
Not investment advice."""
import glob
import json
import os

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats

FWD = 10
COST = 25 / 1e4
YH2GICS = {"Technology": "Information Technology", "Healthcare": "Health Care", "Financial Services": "Financials",
           "Consumer Cyclical": "Consumer Discretionary", "Consumer Defensive": "Consumer Staples", "Industrials": "Industrials",
           "Basic Materials": "Materials", "Energy": "Energy", "Utilities": "Utilities", "Real Estate": "Real Estate",
           "Communication Services": "Communication Services"}
GICS2ETF = {"Information Technology": "XLK", "Health Care": "XLV", "Financials": "XLF", "Consumer Discretionary": "XLY",
            "Consumer Staples": "XLP", "Industrials": "XLI", "Materials": "XLB", "Energy": "XLE", "Utilities": "XLU",
            "Real Estate": "XLRE", "Communication Services": "XLC"}
# before their ETFs existed these stocks sat inside other GICS sectors (real estate in financials until 2016,
# communication services was built in 2018 from telecoms, technology and media)
ETF_PRE = {"XLRE": ("2015-10-08", "XLF"), "XLC": ("2018-06-19", "XLK")}
ETFS = ["XLK", "XLV", "XLF", "XLY", "XLP", "XLI", "XLB", "XLE", "XLU", "XLRE", "XLC"]


# ---------------------------------------------------------------- build the data files from raw downloads
def _chart(f):
    j = json.load(open(f, encoding="utf-8"))
    r = (j.get("chart") or {}).get("result") or []
    if not r or not r[0].get("timestamp"):
        return None
    r = r[0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"d": pd.to_datetime(r["timestamp"], unit="s").normalize(), "o": q["open"], "h": q["high"],
                       "l": q["low"], "c": q["close"], "v": q["volume"]})
    return df.dropna().drop_duplicates("d", keep="last")


def build(raw_dir, spl_dir, etf_dir, members_csv, current_csv, search_dir, fred_dir):
    out = paths.HIST
    rows = []
    for f in sorted(glob.glob(os.path.join(raw_dir, "*.json"))):
        t = os.path.basename(f)[:-5]
        df = _chart(f)
        if df is None or len(df) < 200:
            continue
        fac = pd.Series(1.0, index=df.index)
        sf = os.path.join(spl_dir, t + ".json")
        if os.path.exists(sf):
            ev = ((json.load(open(sf, encoding="utf-8")).get("chart") or {}).get("result") or [{}])[0].get("events", {}).get("splits", {})
            for s in ev.values():
                d = pd.to_datetime(s["date"], unit="s").normalize()
                fac[df.d < d] *= s["numerator"] / s["denominator"]
        df["craw"] = df.c * fac
        df["sym"] = t
        rows.append(df)
    px = pd.concat(rows, ignore_index=True)
    px["v"] = px.v.astype("float64")
    px.to_parquet(out / "sp500_pit_daily.parquet", index=False)
    etf = []
    for f in glob.glob(os.path.join(etf_dir, "*.json")):
        df = _chart(f)
        df["sym"] = os.path.basename(f)[:-5].replace("VIX", "^VIX")
        etf.append(df)
    pd.concat(etf, ignore_index=True).to_parquet(out / "sw_etf_daily.parquet", index=False)
    pd.read_csv(members_csv).to_csv(out / "sp500_pit_members.csv", index=False)
    cur = pd.read_csv(current_csv)
    sec = {r["Symbol"]: r["GICS Sector"] for _, r in cur.iterrows()}
    for t in px.sym.unique():
        if t in sec:
            continue
        f = os.path.join(search_dir, t + ".json")
        if not os.path.exists(f):
            continue
        try:
            q = [x for x in json.load(open(f, encoding="utf-8")).get("quotes", []) if x.get("symbol") == t.replace(".", "-")]
        except ValueError:
            continue
        if q and q[0].get("sectorDisp") in YH2GICS:
            sec[t] = YH2GICS[q[0]["sectorDisp"]]
    pd.DataFrame({"ticker": list(sec), "gics": list(sec.values())}).to_csv(out / "sp500_sectors.csv", index=False)
    fr = []
    for sid in ["CFNAIMA3", "CPILFESL"]:
        d = pd.read_csv(os.path.join(fred_dir, sid + ".csv"))
        d.columns = ["d", "v"]
        d["sid"] = sid
        fr.append(d)
    w = pd.read_parquet(paths.HIST / "fred_weekly.parquet")
    w = w[w.sid == "DFF"].copy()
    w["d"] = pd.to_datetime(w.ts).dt.tz_localize(None).dt.to_period("M").dt.to_timestamp()
    fr.append(w.groupby("d").v.mean().reset_index().assign(sid="DFF"))
    f = pd.concat(fr, ignore_index=True)
    f["d"] = pd.to_datetime(f.d)
    f["v"] = pd.to_numeric(f.v, errors="coerce")
    f.dropna().to_parquet(out / "sw_fred_monthly.parquet", index=False)
    return {"stocks": int(px.sym.nunique()), "rows": int(len(px)), "sectors": len(sec)}


# ---------------------------------------------------------------- panel and indicators (port of swInd / swCompute)
def panel(start="2004-01-01"):
    px = pd.read_parquet(paths.HIST / "sp500_pit_daily.parquet")
    etf = pd.read_parquet(paths.HIST / "sw_etf_daily.parquet")
    spy = etf[etf.sym == "SPY"].set_index("d").sort_index()
    cal = spy.index[spy.index >= start]
    W = {k: px.pivot_table(index="d", columns="sym", values=k).reindex(cal) for k in ["o", "h", "l", "c", "v", "craw"]}
    mem = pd.read_csv(paths.HIST / "sp500_pit_members.csv")
    M = pd.DataFrame(False, index=cal, columns=W["c"].columns)
    for _, r in mem.iterrows():
        if r.ticker not in M.columns:
            continue
        e = pd.Timestamp(r.end_date) if isinstance(r.end_date, str) else cal[-1] + pd.Timedelta(days=1)
        M.loc[(cal >= pd.Timestamp(r.start_date)) & (cal < e), r.ticker] = True
    sec = pd.read_csv(paths.HIST / "sp500_sectors.csv").set_index("ticker").gics
    keep = [s for s in M.columns if s in sec.index]
    W = {k: v[keep] for k, v in W.items()}
    return W, M[keep], sec[keep], etf, spy.reindex(cal)


def indicators(W):
    o, h, l, c, v = W["o"], W["h"], W["l"], W["c"], W["v"]
    n = c.notna().cumsum()                                    # bars seen so far (engine index i + 1)
    sma = lambda w: c.rolling(w, min_periods=w).mean()
    pc = c.shift(1)
    tr = pd.DataFrame(np.fmax(np.fmax((h - l).to_numpy(), (h - pc).abs().to_numpy()), (l - pc).abs().to_numpy()), index=c.index, columns=c.columns)
    tr = tr.where(pc.notna(), h - l)
    up, dn = c.diff().clip(lower=0), (-c.diff()).clip(lower=0)
    ag, al = up.ewm(alpha=0.5, adjust=False).mean(), dn.ewm(alpha=0.5, adjust=False).mean()
    I = {"n": n, "s50": sma(50), "s150": sma(150), "s200": sma(200), "atr": tr.rolling(14, min_periods=14).mean(),
         "adr": (h / l - 1).rolling(20, min_periods=20).mean(), "dv20": (c * v).rolling(20, min_periods=20).mean(),
         "vol50": v.shift(1).rolling(50, min_periods=50).mean(), "v10": v.rolling(10, min_periods=10).mean(),
         "gap": o / pc - 1, "rng10": (h.rolling(10, min_periods=10).max() - l.rolling(10, min_periods=10).min()) / c,
         "mxC1": c.shift(1).rolling(251, min_periods=120).max(), "mnC1": c.shift(1).rolling(251, min_periods=120).min(),
         "mxH": h.rolling(252, min_periods=60).max(), "mnL": l.rolling(252, min_periods=60).min(),
         "rsi2": 100 - 100 / (1 + ag / al.replace(0, np.nan)), "r21": c / c.shift(21) - 1, "r63": c / c.shift(63) - 1,
         "r126": c / c.shift(126) - 1, "r189": c / c.shift(189) - 1, "r252": c / c.shift(252) - 1}
    I["s200p"] = I["s200"].shift(20)
    return I


def rs_pct(I, M):
    r189 = I["r189"].fillna(I["r126"])
    raw = 2 * I["r63"] + I["r126"] + r189 + I["r252"].fillna(r189)
    raw = raw.where(M & (I["n"] >= 127))
    k = raw.notna().sum(axis=1)
    rk = raw.rank(axis=1, method="first")
    return ((rk - 0.5) / k.values[:, None] * 100).round().clip(1, 99)


def setups(W, I, M, R):
    c, v = W["c"], W["v"]
    liq = (I["dv20"] >= 10e6) & (W["craw"] >= 5) & M
    tt = ((c > I["s150"]) & (c > I["s200"]) & (I["s150"] > I["s200"]) & (I["s200"] > I["s200p"]) & (I["s50"] > I["s150"])
          & (c > I["s50"]) & (c >= 1.3 * I["mnL"]) & (c >= 0.75 * I["mxH"]) & (R >= 70))
    brk = liq & (I["n"] >= 121) & (R >= 80) & (c > I["mxC1"])
    ep = liq & I["vol50"].notna() & (I["gap"] >= 0.04) & (v >= 3 * I["vol50"])
    vcp = liq & tt & ~brk & (I["rng10"] <= np.minimum(0.12, 2.5 * I["adr"])) & (c >= 0.85 * I["mxH"]) & (I["v10"] < I["vol50"])
    bd = liq & (I["n"] >= 121) & (R <= 20) & (c < I["mnC1"]) & (c < I["s200"].fillna(I["s50"]))
    return {"brk": brk.fillna(False), "ep": ep.fillna(False), "vcp": vcp.fillna(False), "bd": bd.fillna(False)}


# ---------------------------------------------------------------- the terminal's regime, point in time
def tape(spy):
    c = spy.c
    s200, k10, k20 = c.rolling(200).mean(), c.rolling(10).mean(), c.rolling(20).mean()
    up = c > s200
    kf = (k10 > k20) & (k10 > k10.shift(1)) & (k20 > k20.shift(1))      # engine: 10-day above 20-day, both rising
    return pd.DataFrame({"up": up, "kf": kf, "s200": s200, "c": c})


def _nw_t(a, L=3):
    a = np.asarray(a, float)
    n = len(a)
    if n < 6:
        return 0.0
    e = a - a.mean()
    var = (e * e).sum() / n
    for l in range(1, L + 1):
        var += 2 * (1 - l / (L + 1)) * (e[l:] * e[:-l]).sum() / n
    return float(a.mean() / np.sqrt(var / n)) if var > 0 else 0.0


def sector_score(etf, cal):
    """sectScore without valuation, rebuilt point in time: returns a (day x ETF) score and its three parts."""
    fr = pd.read_parquet(paths.HIST / "sw_fred_monthly.parquet").pivot_table(index="d", columns="sid", values="v").sort_index()
    cf, cp, ff = fr.CFNAIMA3, fr.CPILFESL, fr.DFF
    g = cf - cf.shift(3)
    p = ((cp / cp.shift(6)) ** 2 - 1) * 100 - (cp / cp.shift(12) - 1) * 100
    raw = pd.Series(np.where(g > 0, np.where(p > 0, "exp", "rec"), np.where(p > 0, "est", "des")), index=fr.index).where(g.notna() & p.notna())
    prev = raw.shift(1)
    phase = raw.where((raw == prev) | prev.isna(), prev)            # a change needs 2 months in a row
    fd = ff - ff.shift(6)
    fed = pd.Series(np.where(fd > 0.25, "sub", np.where(fd < -0.25, "baj", "pau")), index=fr.index).where(fd.notna())
    px = etf.pivot_table(index="d", columns="sym", values="c").sort_index()
    mon = px.resample("ME").last()
    mon.index = mon.index.to_period("M").to_timestamp()
    ex = (np.log(mon[ETFS]).diff().sub(np.log(mon.SPY).diff(), axis=0)) * 100
    months = pd.period_range(cal[0], cal[-1], freq="M").to_timestamp()
    part_ph, part_fd = pd.DataFrame(index=months, columns=ETFS, dtype=float), pd.DataFrame(index=months, columns=ETFS, dtype=float)
    for m in months:
        hist = ex[ex.index < m]
        lab_ph = phase.reindex(hist.index - pd.DateOffset(months=2)).to_numpy()
        lab_fd = fed.reindex(hist.index - pd.DateOffset(months=1)).to_numpy()
        cur_ph = phase.get(m - pd.DateOffset(months=2))
        cur_fd = fed.get(m - pd.DateOffset(months=1))
        for e in ETFS:
            x = hist[e].to_numpy()
            for cur, lab, P in ((cur_ph, lab_ph, part_ph), (cur_fd, lab_fd, part_fd)):
                if not isinstance(cur, str):
                    continue
                a = x[(lab == cur) & np.isfinite(x)]
                if len(a) >= 12:
                    P.loc[m, e] = max(-1.0, min(1.0, _nw_t(a) / 2.5))
    day_m = cal.to_period("M").to_timestamp()
    ph_d = pd.DataFrame(part_ph.reindex(day_m).to_numpy(), index=cal, columns=ETFS)
    fd_d = pd.DataFrame(part_fd.reindex(day_m).to_numpy(), index=cal, columns=ETFS)
    rs63 = (px[ETFS] / px[ETFS].shift(63)).div(px.SPY / px.SPY.shift(63), axis=0).reindex(cal)
    rk = rs63.rank(axis=1, ascending=False)
    nn = rs63.notna().sum(axis=1)
    mom = 1 - (rk - 1).div((nn - 1).replace(0, np.nan), axis=0) * 2
    score = pd.concat([ph_d, fd_d, mom]).groupby(level=0).mean().reindex(cal)
    return score, {"phase": ph_d, "fed": fd_d, "mom": mom}


def stock_etf(sec, cal):
    """(day x stock) ETF code for the stock's sector, with the pre-inception mapping."""
    base = sec.map(GICS2ETF).to_numpy().astype(object)
    out = np.repeat(base[None, :], len(cal), axis=0)
    for e, (d0, alt) in ETF_PRE.items():
        out[(out == e) & (cal < pd.Timestamp(d0))[:, None]] = alt
    return pd.DataFrame(out, index=cal, columns=sec.index)


def stock_score(score, emap):
    cols = {e: i for i, e in enumerate(score.columns)}
    S = score.to_numpy()
    idx = emap.replace(cols).to_numpy()
    ok = pd.notna(emap.to_numpy())
    ii = np.where(ok, idx, 0).astype(int)
    v = np.take_along_axis(S, ii, axis=1)
    return pd.DataFrame(np.where(ok, v, np.nan), index=emap.index, columns=emap.columns)


# ---------------------------------------------------------------- books
def returns(W):
    o, c = W["o"], W["c"]
    rco = (c / o - 1).fillna(0.0).to_numpy()
    rcc = (c / c.shift(1) - 1).fillna(0.0).to_numpy()
    return rco, rcc


def book(F, rco, rcc, fwd=FWD, cost=COST):
    """F: (day x stock) cohort weights formed at each close (rows sum |w| = 1 or 0). Returns daily net and gross."""
    F = np.nan_to_num(np.asarray(F, float))
    T = len(F)
    F1 = np.vstack([np.zeros((1, F.shape[1])), F[:-1]])
    cs = np.vstack([np.zeros((1, F.shape[1])), np.cumsum(F, axis=0)])
    t = np.arange(T)
    G = cs[np.maximum(0, t - 1)] - cs[np.maximum(0, t - fwd)]  # cohorts formed at t-2 ... t-fwd
    gross = ((F1 * rco).sum(1) + (G * rcc).sum(1)) / fwd
    ne = (np.abs(F).sum(1) > 0).astype(float)
    ent = np.concatenate([[0], ne[:-1]])
    ext = np.concatenate([np.zeros(fwd), ne[:-fwd]])
    cst = (ent + ext) * cost / fwd
    return gross - cst, gross, cst


def weights(sig_long, sig_short):
    w = sig_long.astype(float) - sig_short.astype(float)
    a = np.abs(w).sum(axis=1)
    return w.div(a.replace(0, np.nan), axis=0).fillna(0.0)


def fwd_excess(W, M):
    """10-session forward return (next open -> close 10 later) and its universe mean, per stock-day."""
    o, c = W["o"], W["c"]
    f = c.shift(-FWD) / o.shift(-1) - 1
    u = f.where(M).mean(axis=1)
    return f, u


def _md(df):
    f = lambda x: f"{x:.2f}" if isinstance(x, float) else str(x)
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)] +
                     ["| " + " | ".join(f(x) for x in r) + " |" for r in df.itertuples(index=False)])


def _res(pnl, idx, held):
    s = pd.Series(pnl, index=idx + pd.Timedelta(hours=21))
    return bt.Result(s, s, s * 0, s * 0, pd.Series(held, index=s.index), 252)


# ---------------------------------------------------------------- SW1
def sw1(hid="SW1_scanner_regime_filter", n_placebo=300):
    W, M, sec, etf, spy = panel()
    cal = W["c"].index
    I = indicators(W)
    R = rs_pct(I, M)
    S = setups(W, I, M, R)
    tp = tape(spy)
    score, parts = sector_score(etf, cal)
    sc = stock_score(score, stock_etf(sec, cal))
    rco, rcc = returns(W)
    L0 = S["brk"] | S["ep"] | S["vcp"]
    S0 = S["bd"]
    allw = weights(L0, S0)
    all_net, all_g, _ = book(allw, rco, rcc)
    ups, kfs = tp.up.to_numpy(), tp.kf.to_numpy()
    SC = sc.to_numpy()
    Lv, Sv = L0.to_numpy(), S0.to_numpy()

    def fit_pnl(rows, cfg):
        u, k, s = ups[rows], kfs[rows], SC[rows]
        tl = u if cfg[0] == "T200" else (u & k)
        ts = ~u if cfg[0] == "T200" else (~u & ~k)
        lf = Lv & tl[:, None]
        sf = Sv & ts[:, None]
        if cfg[1] == "sector":
            lf = lf & (s >= 0)
            sf = sf & (s <= 0)
        w = lf.astype(float) - sf.astype(float)
        a = np.abs(w).sum(1, keepdims=True)
        w = np.divide(w, a, out=np.zeros_like(w), where=a > 0)
        net, _, _ = book(w, rco, rcc)
        return net - all_net, w

    cfgs = {f"{t}_{m}": (t, m) for t in ("T200", "T200K") for m in ("none", "sector")}
    base_rows = np.arange(len(cal))
    first = 260                                                 # one year of history before the first trade
    results, heldd = {}, {}
    for name, cfg in cfgs.items():
        d, w = fit_pnl(base_rows, cfg)
        results[name] = _res(d[first:], cal[first:], (np.abs(w).sum(1) > 0).astype(float)[first:])
    # placebo: the regime's daily states (tape and sector scores) circularly shifted against the signals
    def placebo_fn(name):
        cfg = cfgs[name]
        def stat(sh):
            d, _ = fit_pnl(sh.to_numpy(), cfg)
            return stats.sharpe(pd.Series(d[first:]))
        return stat, pd.Series(base_rows)
    # descriptive: per setup, fit vs not fit 10-session excess, by halves
    f, u = fwd_excess(W, M)
    ex = f.sub(u, axis=0)
    desc = []
    for name, cfg in cfgs.items():
        tl = ups if cfg[0] == "T200" else (ups & kfs)
        ts = ~ups if cfg[0] == "T200" else (~ups & ~kfs)
        for k in ["brk", "ep", "vcp", "bd"]:
            sv = S[k].to_numpy()
            side = -1 if k == "bd" else 1
            fit = sv & ((ts if k == "bd" else tl)[:, None])
            if cfg[1] == "sector":
                fit = fit & ((SC <= 0) if k == "bd" else (SC >= 0))
            X = ex.to_numpy() * side
            for half, rows in (("2005-15", cal < "2016-01-01"), ("2016-26", cal >= "2016-01-01")):
                rr = rows[:, None]
                a, b = X[fit & rr], X[sv & ~fit & rr]
                desc.append({"cfg": name, "setup": k, "half": half, "fit_n": int(np.isfinite(a).sum()), "fit_ex": float(np.nanmean(a) * 100) if a.size else None,
                             "out_n": int(np.isfinite(b).sum()), "out_ex": float(np.nanmean(b) * 100) if b.size else None})
    desc = pd.DataFrame(desc)
    allx = ex.to_numpy()
    base_desc = {k: {"n": int(S[k].to_numpy().sum()), "ex10": float(np.nanmean(allx[S[k].to_numpy()]) * (-100 if k == "bd" else 100))} for k in S}
    notes = ("Universe: S&P 500 members on each date with Yahoo prices (688 of 1,055 tickers since 2004; delisted names "
             "missing, so survivorship flatters long setups). Kullamaegi tape as in the engine: 10-day above 20-day, both "
             "rising on the day. Sector score = Sectors screen without valuation, point in time; macro data are revised "
             "vintages. PnL = fit book minus all-signal book, both net of 25 bp a side. Signals per setup over the whole "
             f"sample (count, mean 10-session excess vs the universe in %): {json.dumps(base_desc)}.\n\n"
             "Fit vs not fit, mean 10-session excess in % by half:\n\n" + _md(desc))
    r = gate.evaluate(hid, results, 252, placebo_fn=placebo_fn, horizon=FWD, notes=notes)
    return r, desc, base_desc


# ---------------------------------------------------------------- SW2
FEATS = ["is_brk", "is_ep", "is_vcp", "rs", "rs_ch", "rv", "gap", "rng_adr", "adr", "atrp", "h52", "c50", "c200", "rsi2",
         "ldv", "r21", "r63", "r126", "spy200", "spy1020", "b50", "b200", "vix", "cnt_x", "p_phase", "p_fed", "p_mom"]


def sw2_frame():
    W, M, sec, etf, spy = panel()
    cal = W["c"].index
    I = indicators(W)
    R = rs_pct(I, M)
    S = setups(W, I, M, R)
    tp = tape(spy)
    score, parts = sector_score(etf, cal)
    em = stock_etf(sec, cal)
    P = {k: stock_score(v, em) for k, v in parts.items()}
    f, u = fwd_excess(W, M)
    c = W["c"]
    vix = etf[etf.sym == "^VIX"].set_index("d").c.reindex(cal).ffill()
    b50 = ((c > I["s50"]) & M).sum(1) / M.sum(1).replace(0, np.nan) * 100
    b200 = ((c > I["s200"]) & M).sum(1) / M.sum(1).replace(0, np.nan) * 100
    k10, k20 = spy.c.rolling(10).mean(), spy.c.rolling(20).mean()
    L = S["brk"] | S["ep"] | S["vcp"]
    cnt = {k: S[k].sum(1) for k in ["brk", "ep", "vcp"]}
    cntx = {k: cnt[k] / cnt[k].shift(1).rolling(140, min_periods=60).median().clip(lower=1) for k in cnt}
    di, si = np.nonzero(L.to_numpy())
    g = lambda X: np.asarray(X.to_numpy() if hasattr(X, "to_numpy") else X)[di, si]
    gd = lambda s: np.asarray(s.to_numpy())[di]
    D = pd.DataFrame({"di": di, "si": si, "d": cal[di], "sym": L.columns[si],
                      "is_brk": g(S["brk"]).astype(int), "is_ep": g(S["ep"]).astype(int), "is_vcp": g(S["vcp"]).astype(int),
                      "rs": g(R), "rs_ch": g(R - R.shift(21)), "rv": g(W["v"] / I["vol50"]), "gap": g(I["gap"]),
                      "rng_adr": g(I["rng10"] / I["adr"]), "adr": g(I["adr"]), "atrp": g(I["atr"] / c), "h52": g(c / I["mxH"] - 1),
                      "c50": g(c / I["s50"] - 1), "c200": g(c / I["s200"] - 1), "rsi2": g(I["rsi2"]), "ldv": g(np.log(I["dv20"])),
                      "r21": g(I["r21"]), "r63": g(I["r63"]), "r126": g(I["r126"]), "spy200": gd(spy.c / tp.s200 - 1),
                      "spy1020": gd(k10 / k20 - 1), "b50": gd(b50), "b200": gd(b200), "vix": gd(vix),
                      "p_phase": g(P["phase"]), "p_fed": g(P["fed"]), "p_mom": g(P["mom"]),
                      "y": g(f.sub(u, axis=0))})
    D["cnt_x"] = np.select([D.is_brk == 1, D.is_ep == 1], [gd(cntx["brk"]), gd(cntx["ep"])], gd(cntx["vcp"]))
    rco, rcc = returns(W)
    return D, (rco, rcc), cal, L.columns


def _xgb(depth, seed=0):
    from xgboost import XGBRegressor
    return XGBRegressor(n_estimators=300, max_depth=depth, learning_rate=0.03, subsample=0.7, colsample_bytree=0.7,
                        min_child_weight=200, reg_lambda=10.0, n_jobs=4, random_state=seed, tree_method="hist")


def sw2_predict(D, cal, depth, y=None, first_year=2009, seed=0):
    """Walk-forward by calendar year with purge (labels ending at or after the test start) and a 5-session embargo."""
    y = D.y.to_numpy() if y is None else y
    pred = np.full(len(D), np.nan)
    years = sorted({d.year for d in D.d})
    pos = {d: i for i, d in enumerate(cal)}
    dpos = D.di.to_numpy()
    for Y in [yy for yy in years if yy >= first_year]:
        te = (D.d.dt.year == Y).to_numpy()
        if not te.any():
            continue
        t0 = dpos[te].min()
        tr = (dpos + FWD + 1 < t0 - 5) & np.isfinite(y)
        if tr.sum() < 2000:
            continue
        yt = y[tr]
        lo, hi = np.nanpercentile(yt, [1, 99])
        m = _xgb(depth, seed)
        m.fit(D.loc[tr, FEATS].to_numpy(float), np.clip(yt, lo, hi))
        pred[te] = m.predict(D.loc[te, FEATS].to_numpy(float))
    return pred


def topk_weights(D, score, shape, k=5):
    F = np.zeros(shape)
    ok = np.isfinite(score)
    Dd = D.assign(sc=score)[ok]
    for di, g in Dd.groupby("di"):
        s = g.nlargest(k, "sc") if len(g) > k else g
        F[di, s.si.to_numpy()] = 1.0 / len(s)
    return F


def all_weights(D, shape, mask=None):
    F = np.zeros(shape)
    Dd = D if mask is None else D[mask]
    for di, g in Dd.groupby("di"):
        F[di, g.si.to_numpy()] = 1.0 / len(g)
    return F


def sw2(hid="SW2_scanner_xgb_rank", n_placebo=20):
    D, (rco, rcc), cal, cols = sw2_frame()
    shape = (len(cal), len(cols))
    first = cal.searchsorted(pd.Timestamp("2009-01-01"))
    Fa = all_weights(D[D.d >= "2009-01-01"], shape)
    a_net, _, _ = book(Fa, rco, rcc)
    preds, results = {}, {}
    for depth in (2, 3):
        p = sw2_predict(D, cal, depth)
        preds[depth] = p
        F = topk_weights(D, p, shape)
        n_, _, _ = book(F, rco, rcc)
        results[f"xgb_d{depth}_top5"] = _res((n_ - a_net)[first:], cal[first:], (np.abs(F).sum(1) > 0).astype(float)[first:])
    # benchmarks reported, not gated: top 5 by RS, and the all-signal book vs the universe
    rsF = topk_weights(D[D.d >= "2009-01-01"].reset_index(drop=True), D[D.d >= "2009-01-01"].rs.to_numpy(), shape)
    rs_net, _, _ = book(rsF, rco, rcc)
    best = max(results, key=lambda k: stats.sharpe(results[k].pnl))
    bdep = int(best.split("_d")[1][0])
    # placebo: refit on labels shuffled within each day (keeps the daily mean, breaks the cross-section)
    rng = np.random.default_rng(0)
    real = stats.sharpe(results[best].pnl)
    null = []
    for i in range(n_placebo):
        ys = D.y.to_numpy().copy()
        for _, ix in D.groupby("di").indices.items():
            ys[ix] = ys[rng.permutation(ix)]
        p = sw2_predict(D, cal, bdep, y=ys, seed=i + 1)
        F = topk_weights(D, p, shape)
        n_, _, _ = book(F, rco, rcc)
        null.append(stats.sharpe(pd.Series((n_ - a_net)[first:])))
    plc = {"obs": real, "p": float((1 + sum(x >= real for x in null)) / (n_placebo + 1)), "null": [round(x, 4) for x in null]}
    pb = D[D.d >= "2009-01-01"]
    ic = {}
    for depth, p in preds.items():
        q = pd.DataFrame({"d": D.d, "p": p, "y": D.y}).dropna()
        ic[depth] = float(q.groupby("d").apply(lambda g: g.p.corr(g.y, method="spearman") if len(g) >= 5 else np.nan).mean())
    sh = lambda x: stats.sharpe_ann(pd.Series(x[first:]), 252)
    notes = (f"Signals 2009+: {len(pb):,} on {pb.di.nunique():,} days (median {int(pb.groupby('di').size().median())} a day). "
             f"Mean daily rank IC of the prediction vs the 10-session excess: {json.dumps({k: round(v, 4) for k, v in ic.items()})}. "
             f"Benchmarks (annualised Sharpe of the book difference, not gated): top 5 by RS minus all = {sh(rs_net - a_net):.2f}; "
             f"all long signals minus nothing (raw book) = {sh(a_net):.2f}. Within-day label-shuffle placebo for `{best}`: "
             f"p = {plc['p']:.3f} over {n_placebo} refits (null Sharpes per day {plc['null']}). Survivorship as in SW1.")
    r = gate.evaluate(hid, results, 252, placebo_fn=None, horizon=FWD, notes=notes)
    if plc["p"] > gate.TH["placebo_p"] and r["status"] != "rejected":
        r["status"] = "rejected"
        r["why"].append(f"label-shuffle placebo p {plc['p']:.3f} > 0.05")
    r["placebo"] = plc
    gate._write(hid, gate.load_hypothesis(hid), gate._clean(r))
    return r
