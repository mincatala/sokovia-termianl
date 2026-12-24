"""Stage 1 of the research workflow (docs/RESEARCH.md §0): look for relationships in our data before any strategy.

The steps follow Quant Guild's "How to Quant Trade in 3 Minutes": (1) find a relationship in the data, (2) specify
and parameterise a model of the expected value, (3) trade the gap between price and expectation, (4) watch for
structural breaks and re-estimate. This module does (1), (2) and (4) for every feature × target × horizon pair:

* weekly bars, decided at Friday 21:00 UTC; every feature joined point in time (`tk`), every target entered at the
  next trading day's close and held h weeks (no same-close peeking);
* the model is a univariate regression re-estimated every week on the labels known by then (expanding window);
  its out-of-sample R² against the expanding historical mean (Campbell and Thompson 2008) is the "edge";
* discovery sample up to 2018, confirmation sample 2019 on (never used to choose anything);
* multiple testing: Newey-West t of the standardised cross-product, Benjamini-Hochberg over every pair scanned;
* breaks: information coefficient by thirds, the last 3 years against the rest, and the date where a Chow-style
  split of the slope is largest.

A surviving relationship is not an edge. It becomes a registered hypothesis (step 3) and goes through the gate.
Every scan is logged to the trial registry as one line with the number of pairs, so the search is on the record.
Not investment advice."""
import datetime as dt
import json

import numpy as np
import pandas as pd

from . import bt, gate, paths, stats

DISC_END = pd.Timestamp("2018-12-31", tz="UTC")
HORIZONS = (1, 4, 13)
TARGETS = ("SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "HYG", "LQD", "GLD", "SLV", "USO", "DBC", "UUP", "FXE",
           "FXY", "VNQ", "XLE", "XLF", "XLK", "XLU", "BTC", "SHORTVOL")


def _h(name):
    return pd.read_parquet(paths.HIST / f"{name}.parquet")


def _wk_index(start="1993-01-01"):
    now = pd.Timestamp.now(tz="UTC")
    fr = pd.date_range(pd.Timestamp(start, tz="UTC"), now, freq="W-FRI") + pd.Timedelta(hours=21)
    return fr[fr < now]


def _at(idx, df, col, tk="tk"):
    return bt.asof(idx, df.dropna(subset=[col]), [col], tk=tk)[col]


def _daily_closes():
    y = pd.concat([_h("yahoo_daily"), _h("yahoo_vol")])
    y = y.drop_duplicates(["sym", "ts"], keep="first")
    px = y.pivot_table(index="tk", columns="sym", values="ac").sort_index()
    px.index = pd.DatetimeIndex(px.index)
    cm = _h("coinmetrics")
    b = cm[cm.asset == "btc"].set_index("tk")["price"]
    b.index = pd.DatetimeIndex(b.index)
    px = px.join(b.rename("BTC"), how="outer")
    sx = px["SVXY"].dropna()
    sv = sx.pct_change()
    sv = sv.where(sx.index < pd.Timestamp("2018-02-28", tz="UTC"), 2 * sv)   # -0.5x after Feb 2018 → -1x
    px["SHORTVOL"] = (1 + sv.fillna(0)).cumprod().reindex(px.index)
    return px


def targets(idx, px):
    """Forward log return over h weeks, entered at the first close after the decision, exited h weeks later."""
    out = {}
    for s in TARGETS:
        if s not in px:
            continue
        c = px[s].dropna()
        pos = c.index.searchsorted(idx, side="right")          # first close strictly after the decision time
        entry = pd.Series(np.where(pos < len(c), c.to_numpy()[np.minimum(pos, len(c) - 1)], np.nan), index=idx)
        entry_t = pd.Series(np.where(pos < len(c), c.index.to_numpy()[np.minimum(pos, len(c) - 1)], np.datetime64("NaT")), index=idx)
        first = c.index[0]
        entry[idx < first] = np.nan
        for h in HORIZONS:
            ex = entry.shift(-h)
            out[(s, h)] = np.log(ex / entry)
        out[(s, "entry_t")] = entry_t
    return out


def features(idx, px):
    F = {}
    w = px.reindex(px.index.union(idx)).ffill().reindex(idx)   # last known close at each decision time
    # own-asset features are added per target in scan(); these are the shared macro and flow features
    vix, vix3 = w["^VIX"], w["^VIX3M"]
    spx = px["SPY"].dropna()
    rv = np.sqrt((np.log(spx).diff() ** 2).rolling(21).mean() * 252) * 100
    rvw = rv.reindex(rv.index.union(idx)).ffill().reindex(idx)
    F["vix_level"] = vix
    F["vrp_spx"] = vix - rvw
    F["vix_term"] = vix / vix3
    F["vvix"] = w["^VVIX"]
    F["spx_mom_52w"] = np.log(w["SPY"]).diff(52)
    F["credit_13w"] = np.log(w["HYG"] / w["IEF"]).diff(13)
    F["dollar_13w"] = np.log(w["UUP"]).diff(13)
    fd = _h("fred_daily")
    g = {s: _at(idx, fd[fd.sid == s], "v") for s in ("DGS10", "DGS2", "DTWEXBGS")}
    F["slope_2s10s"] = g["DGS10"] - g["DGS2"]
    F["d10y_4w"] = g["DGS10"].diff(4)
    F["d2y_13w"] = g["DGS2"].diff(13)
    fw = _h("fred_weekly")
    ic = _at(idx, fw[fw.sid == "ICSA"], "v")
    F["claims_4v26"] = ic.rolling(4).mean() / ic.rolling(26).mean() - 1
    F["dff_13w"] = _at(idx, fw[fw.sid == "DFF"], "v").diff(13)
    gx = _h("squeeze_gex")
    F["gex"] = _at(idx, gx, "gex")
    F["dix"] = _at(idx, gx, "dix")
    cf = _h("cftc_legacy")
    for m in ("ES", "UST10", "GOLD", "WTI", "EUR", "JPY"):
        d = cf[cf.mkt == m].assign(r=lambda x: x.nc_net / x.oi)
        F[f"cftc_{m.lower()}"] = _at(idx, d, "r")
    st = _h("stablecoins")
    F["stable_4w"] = np.log(_at(idx, st, "supply")).diff(4)
    cm = _h("coinmetrics")
    F["btc_mvrv"] = _at(idx, cm[cm.asset == "btc"], "mvrv")
    return F


def _ez(x, minp=104):
    m = x.expanding(minp).mean().shift(1)
    s = x.expanding(minp).std().shift(1)
    return ((x - m) / s).clip(-5, 5)


def _oos(x, y, h, start_n=156):
    """Expanding univariate OLS of y on x, refit every week on labels known (s <= t - h - 1). Returns forecast and
    the benchmark (expanding mean of known labels)."""
    ok = (x.notna() & y.notna()).astype(float)
    xv, yv = x.fillna(0) * ok, y.fillna(0) * ok
    lag = h + 1
    n = ok.cumsum().shift(lag)
    sx, sy = xv.cumsum().shift(lag), yv.cumsum().shift(lag)
    sxx, sxy = (xv * xv).cumsum().shift(lag), (xv * yv).cumsum().shift(lag)
    vx = sxx / n - (sx / n) ** 2
    b = (sxy / n - sx / n * sy / n) / vx
    a = sy / n - b * sx / n
    f = (a + b * x).where(n >= start_n)
    bench = (sy / n).where(n >= start_n)
    return f, bench, b.where(n >= start_n)


def _r2(y, f, m):
    d = pd.DataFrame({"y": y, "f": f, "m": m}).dropna()
    if len(d) < 52:
        return np.nan, 0
    return float(1 - ((d.y - d.f) ** 2).sum() / ((d.y - d.m) ** 2).sum()), len(d)


def _ic(x, y):
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    return (float(d.x.rank().corr(d.y.rank())), len(d)) if len(d) >= 52 else (np.nan, len(d))


def _break_date(x, y, min_side=104):
    """Week where splitting the slope of y on x in two differs most (a sup-Chow scan, descriptive)."""
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(d) < 2 * min_side + 10:
        return None, np.nan
    X, Y = d.x.to_numpy(), d.y.to_numpy()
    best, bt_ = None, -1
    for k in range(min_side, len(d) - min_side, 13):
        b1 = np.polyfit(X[:k], Y[:k], 1)[0]
        b2 = np.polyfit(X[k:], Y[k:], 1)[0]
        se = np.sqrt(np.var(Y) / (np.var(X) + 1e-12) * (1 / k + 1 / (len(d) - k)))
        t = abs(b1 - b2) / se
        if t > bt_:
            bt_, best = t, d.index[k]
    return best, float(bt_)


def scan(log=True):
    idx = _wk_index()
    px = _daily_closes()
    T = targets(idx, px)
    F0 = features(idx, px)
    w = px.reindex(px.index.union(idx)).ffill().reindex(idx)
    rows = []
    for s in TARGETS:
        if (s, 1) not in T:
            continue
        p = w[s]
        own = {"own_mom_4w": np.log(p).diff(4), "own_mom_13w": np.log(p).diff(13), "own_mom_52w": np.log(p).diff(52),
               "own_vol_13w": np.log(p).diff().rolling(13).std(), "own_off_high_52w": np.log(p / p.rolling(52).max())}
        for fname, raw in {**F0, **own}.items():
            x = _ez(raw)
            for h in HORIZONS:
                y = T[(s, h)]
                f, m, b = _oos(x, y, h)
                disc, conf = x.index <= DISC_END, x.index > DISC_END
                r2d, nd = _r2(y[disc], f[disc], m[disc])
                r2c, nc = _r2(y[conf], f[conf], m[conf])
                if nd < 104:
                    continue
                icd, _ = _ic(x[disc], y[disc])
                icc, _ = _ic(x[conf], y[conf])
                z = (x * (y - y.expanding(52).mean().shift(h + 1)) / y.expanding(52).std().shift(h + 1))[disc]
                t = stats.newey_west_t(z, lags=h + 4)
                full = pd.DataFrame({"x": x, "y": y}).dropna()
                thirds = [float(c.x.rank().corr(c.y.rank())) for c in (full.iloc[:len(full) // 3], full.iloc[len(full) // 3:2 * len(full) // 3], full.iloc[2 * len(full) // 3:])] if len(full) > 156 else []
                last3 = full[full.index > full.index.max() - pd.Timedelta(days=3 * 365)]
                bd, bt_ = _break_date(x, y)
                rows.append({"target": s, "feature": fname, "h": h, "n_disc": nd, "n_conf": nc, "ic_disc": icd,
                             "ic_conf": icc, "t_disc": t, "r2_disc": r2d, "r2_conf": r2c,
                             "ic_thirds": thirds, "ic_last3y": float(last3.x.rank().corr(last3.y.rank())) if len(last3) > 52 else np.nan,
                             "slope_now": float(b.dropna().iloc[-1]) if b.notna().any() else np.nan,
                             "break_at": str(bd.date()) if bd is not None else None, "break_t": bt_,
                             "first": str(full.index.min().date()) if len(full) else None})
    R = pd.DataFrame(rows)
    from scipy import stats as st
    R["p_disc"] = 2 * st.norm.sf(R.t_disc.abs())
    ok, adj = stats.bh(R.p_disc.fillna(1).tolist(), 0.10)
    R["bh_disc"], R["p_adj"] = ok, adj
    R["holds"] = R.bh_disc & (np.sign(R.ic_conf) == np.sign(R.ic_disc)) & (R.r2_conf > 0) & (R.r2_disc > 0)
    R["consistent"] = (np.sign(R.ic_conf) == np.sign(R.ic_disc)) & (R.r2_conf > 0) & (R.r2_disc > 0) & (R.t_disc.abs() >= 2)
    R["broke_lately"] = R.holds & (np.sign(R.ic_last3y) != np.sign(R.ic_disc))
    if log:
        run = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        gate._log([{"hid": "_explore_scan", "run": run, "kind": "scan", "pairs": int(len(R)),
                    "bh_disc": int(R.bh_disc.sum()), "holds": int(R.holds.sum())}])
    return R


def report(R, out_md):
    top = R[R.holds].sort_values("r2_conf", ascending=False)
    cons = R[R.consistent].sort_values("r2_conf", ascending=False)
    lines = ["# Relationship scan (stage 1 of the research workflow)", "",
             f"Run {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC. Weekly bars, {R.target.nunique()} targets × "
             f"{R.feature.nunique()} features × horizons {HORIZONS} weeks = **{len(R)} pairs**. Discovery to 2018, "
             f"confirmation 2019 on. BH q = 0.10 on discovery: {int(R.bh_disc.sum())}. **Hold in confirmation "
             f"(same sign, OOS R² > 0 in both): {len(top)}.** Broke lately (last 3 years against): {int(R.broke_lately.sum())}.", "",
             "OOS R² is against the expanding mean, with the model re-estimated every week on what was known. In weekly",
             "returns 0.5-1 % is already economically large (Campbell and Thompson 2008). A relationship is not an edge:",
             "it becomes a registered hypothesis and goes through the gate.", "",
             "| Target | Feature | h (w) | IC disc | IC conf | IC last 3y | OOS R² disc | OOS R² conf | p adj | Biggest slope change |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    if top.empty:
        lines.append("| — | none pass BH and hold | | | | | | | | |")
    lines += ["", f"**Consistent but not significant after BH** (|t| >= 2 on discovery, same sign and OOS R² > 0 in both): "
              f"{len(cons)}. About {0.0455 * len(R) * 0.15:.0f} are expected by chance, so read these as leads, not facts.", "",
              "| Target | Feature | h (w) | IC disc | IC conf | IC last 3y | OOS R² disc | OOS R² conf | p adj | Biggest slope change |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in pd.concat([top, cons]).drop_duplicates(["target", "feature", "h"]).head(60).iterrows():
        lines.append(f"| {r.target} | {r.feature} | {r.h} | {r.ic_disc:+.3f} | {r.ic_conf:+.3f} | {r.ic_last3y:+.3f} | "
                     f"{r.r2_disc:.2%} | {r.r2_conf:.2%} | {r.p_adj:.3f} | {r.break_at} (t {r.break_t:.1f}) |")
    lines += ["", "Not investment advice."]
    open(out_md, "w", encoding="utf-8").write("\n".join(lines))
    return top
