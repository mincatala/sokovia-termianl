"""The relationship family fixed in docs/edge-board/19-family.md (F1-F7), tested once with the rule written there.
Each test returns per-observation losses of the naive and of the model (or a per-month statistic for F7), split
into discovery (to 2018) and confirmation (2019 on). Not investment advice."""
import datetime as dt
import json

import numpy as np
import pandas as pd
from scipy import stats as st

from . import gate, paths, stats

DISC_END = pd.Timestamp("2018-12-31")
SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")


def _h(n):
    return pd.read_parquet(paths.HIST / f"{n}.parquet")


def _day(s):
    s = s.copy()
    s.index = pd.to_datetime(s.index).tz_convert(None).normalize() if getattr(s.index, "tz", None) else pd.to_datetime(s.index).normalize()
    return s[~s.index.duplicated(keep="last")].sort_index()


def _px(sym, src="yahoo_daily", col="ac"):
    y = _h(src)
    return _day(y[y.sym == sym].set_index("ts")[col].astype(float))


def _fred(sid):
    f = _h("fred_daily")
    return _day(f[f.sid == sid].set_index("ts")["v"].astype(float)).dropna()


def _expanding_ols(X, y, known_after, start_n):
    """Forecast y[i] from X[i] with OLS on rows j whose label is known by i (j + known_after <= i)."""
    X = np.column_stack([np.ones(len(X)), X])
    out = np.full(len(y), np.nan)
    for i in range(len(y)):
        m = np.arange(len(y)) + known_after <= i
        m &= ~np.isnan(y) & ~np.isnan(X).any(1)
        if m.sum() >= start_n and not np.isnan(X[i]).any():
            b, *_ = np.linalg.lstsq(X[m], y[m], rcond=None)
            out[i] = X[i] @ b
    return out


def _expanding_mean(y, known_after, start_n):
    s = pd.Series(y)
    m = s.expanding().mean().shift(known_after)
    n = s.notna().cumsum().shift(known_after)
    return m.where(n >= start_n).to_numpy()


def _qlike(y, f):
    r = y / f
    return r - np.log(r) - 1


def _dm(d, lag):
    """One-sided Diebold-Mariano: H1 mean(d) > 0, d = loss naive - loss model."""
    d = pd.Series(d).dropna()
    if len(d) < 20:
        return np.nan, np.nan, len(d)
    t = stats.newey_west_t(d, lags=lag)
    return float(d.mean()), float(st.norm.sf(t)), len(d)


def _halves(idx, d, lag, rel_skill=None):
    idx = pd.DatetimeIndex(idx)
    out = {}
    for name, m in (("disc", idx <= DISC_END), ("conf", idx > DISC_END)):
        dd = pd.Series(np.asarray(d)[m], index=idx[m]).dropna()
        mean, p, n = _dm(dd, lag)
        # robustness: drop the worst 13 observations of the half (worst for the model)
        trim = dd.drop(dd.nsmallest(min(13, max(len(dd) // 20, 1))).index)
        out[name] = {"skill": mean, "p": p, "n": n, "skill_trim": float(trim.mean()) if len(trim) else np.nan,
                     "from": str(dd.index.min().date()) if n else None, "to": str(dd.index.max().date()) if n else None}
        if rel_skill is not None:
            out[name]["rel_gain"] = rel_skill(m)
    return out


# ---------------------------------------------------------------- F1 positive control: VIX in a HAR for 5-day variance
def f1():
    spy = _px("SPY")
    r = np.log(spy).diff().dropna()
    r2 = (r ** 2).clip(lower=1e-8)
    vix = _px("^VIX", "yahoo_vol", "c").reindex(r.index).ffill()
    fri = r.index[r.index.weekday == 4]
    pos = r.index.get_indexer(fri)
    fut = np.array([r2.iloc[p + 1:p + 6].sum() if p + 6 <= len(r2) else np.nan for p in pos])
    D = pd.DataFrame({"y": fut, "rv1": r2.loc[fri].to_numpy(), "rv5": r2.rolling(5).mean().loc[fri].to_numpy(),
                      "rv22": r2.rolling(22).mean().loc[fri].to_numpy(), "vix": (vix.loc[fri] ** 2 / 1e4 / 252).to_numpy()}, index=fri)
    D = D[D.index >= "1993-03-01"]
    ly = np.log(D.y.to_numpy())
    base = np.log(D[["rv1", "rv5", "rv22"]].to_numpy())
    full = np.column_stack([base, np.log(D.vix.to_numpy())])
    fb = _expanding_ols(base, ly, 2, 156)
    ff = _expanding_ols(full, ly, 2, 156)
    # log forecasts → variance with the expanding residual variance (known residuals only)
    rb, rf = pd.Series(ly - fb).expanding().var().shift(2), pd.Series(ly - ff).expanding().var().shift(2)
    vb, vf = np.exp(fb + 0.5 * rb.to_numpy()), np.exp(ff + 0.5 * rf.to_numpy())
    d = _qlike(D.y.to_numpy(), vb) - _qlike(D.y.to_numpy(), vf)
    lb = _qlike(D.y.to_numpy(), vb)
    return _halves(D.index, d, 4, lambda m: float(np.nanmean(d[m]) / np.nanmean(lb[m]))), "QLIKE HAR → HAR + VIX"


# ---------------------------------------------------------------- F2 stock-bond correlation persists
def f2():
    a = np.log(pd.concat([_px("SPY"), _px("IEF")], axis=1, keys=["s", "b"]).dropna()).diff().dropna()
    idx = np.arange(126, len(a) - 20, 20)
    x = np.array([a.iloc[i - 126:i].corr().iloc[0, 1] for i in idx])
    y = np.array([a.iloc[i:i + 20].corr().iloc[0, 1] for i in idx])
    f = _expanding_ols(x[:, None], y, 1, 24)
    m0 = _expanding_mean(y, 1, 24)
    d = (y - m0) ** 2 - (y - f) ** 2
    t = a.index[idx]
    L = (y - m0) ** 2
    return _halves(t, d, 2, lambda m: float(np.nanmean(d[m]) / np.nanmean(L[m]))), "MSE corr(SPY, IEF) next 20d"


# ---------------------------------------------------------------- F3 release days raise 2y variance
def f3():
    al = _h("alfred_releases")
    rel = set()
    for sid in ("PAYEMS", "CPILFESL"):
        x = al[al.sid == sid].groupby("obs").ts.min()
        rel |= {pd.Timestamp(t).tz_convert(None).normalize() for t in x if t > pd.Timestamp("1999-01-07", tz="UTC")}
    g = _fred("DGS2")
    y = (g.diff() * 100) ** 2                          # bp²
    y = y.dropna()
    y = y.clip(lower=0.25)                             # 0.5 bp floor: FRED rounds to 1 bp
    y = y[y.index >= "1998-06-01"]
    naive = y.rolling(60).mean().shift(1)
    isrel = pd.Series(y.index.isin(list(rel)), index=y.index)
    ratio = (y / naive).where(isrel)
    mult = ratio.expanding().mean().shift(1).ffill()   # expanding mean multiplier on past release days
    model = naive * np.where(isrel, mult.fillna(1.0), 1.0)
    D = pd.DataFrame({"y": y, "n": naive, "m": model, "rel": isrel}).dropna()
    D = D[D.index >= "1999-06-01"]
    d = _qlike(D.y, D.n) - _qlike(D.y, D.m)
    L = _qlike(D.y, D.n)
    res = _halves(D.index, d.to_numpy(), 5, lambda m: float(np.nanmean(d.to_numpy()[m]) / np.nanmean(L.to_numpy()[m])))
    for k, m in (("disc", D.index <= DISC_END), ("conf", D.index > DISC_END)):
        dd = D[m]
        res[k]["var_ratio_release"] = float(dd.y[dd.rel].mean() / dd.y[~dd.rel].mean())
        res[k]["release_days"] = int(dd.rel.sum())
    return res, "QLIKE (ΔDGS2)² with release-day multiplier"


# ---------------------------------------------------------------- F4 VIX vs its median predicts sector correlation
def f4():
    P = pd.concat([_px(s) for s in SECTORS], axis=1, keys=SECTORS).dropna()
    R = np.log(P).diff().dropna()
    vix = _px("^VIX", "yahoo_vol", "c").reindex(R.index).ffill()
    xv = np.log(vix / vix.rolling(252).median())

    def avgc(w):
        c = w.corr().to_numpy()
        return c[np.triu_indices(len(SECTORS), 1)].mean()
    idx = np.arange(252, len(R) - 21, 21)
    y = np.array([avgc(R.iloc[i:i + 21]) for i in idx])
    c21 = np.array([avgc(R.iloc[i - 21:i]) for i in idx])
    c126 = np.array([avgc(R.iloc[i - 126:i]) for i in idx])
    z = lambda v: np.arctanh(np.clip(v, -0.99, 0.99))
    Y = z(y)
    base = np.column_stack([z(c21), z(c126)])
    full = np.column_stack([base, xv.iloc[idx].to_numpy()])
    fb, ff = _expanding_ols(base, Y, 1, 36), _expanding_ols(full, Y, 1, 36)
    d = (Y - fb) ** 2 - (Y - ff) ** 2
    L = (Y - fb) ** 2
    return _halves(R.index[idx], d, 2, lambda m: float(np.nanmean(d[m]) / np.nanmean(L[m]))), "MSE Fisher-z sector correlation"


# ---------------------------------------------------------------- F5 month-end rebalancing, stocks minus bonds
def f5():
    a = pd.concat([_px("SPY"), _px("IEF")], axis=1, keys=["s", "b"]).dropna()
    l = np.log(a.s / a.b)
    months = l.groupby(l.index.to_period("M"))
    rows = []
    prev_end = None
    for per, s in months:
        if prev_end is not None and len(s) >= 8:
            x = s.iloc[-4] - prev_end
            y = s.iloc[-1] - s.iloc[-4]
            rows.append((s.index[-4], x, y))
        prev_end = s.iloc[-1]
    D = pd.DataFrame(rows, columns=["t", "x", "y"]).set_index("t")
    D = D.iloc[:-1] if D.index[-1].to_period("M") == pd.Timestamp.now().to_period("M") else D
    f = _expanding_ols(D[["x"]].to_numpy(), D.y.to_numpy(), 1, 36)
    d = D.y.to_numpy() ** 2 - (D.y.to_numpy() - f) ** 2
    L = D.y.to_numpy() ** 2
    res = _halves(D.index, d, 1, lambda m: float(np.nanmean(d[m]) / np.nanmean(L[m])))
    for k, m in (("disc", D.index <= DISC_END), ("conf", D.index > DISC_END)):
        res[k]["slope_ic"] = float(D[m].x.rank().corr(D[m].y.rank()))
    return res, "MSE last-3-session SPY−IEF vs zero"


# ---------------------------------------------------------------- F6 inflation and the stock-bond correlation
def f6():
    sp = np.log(_px("^GSPC", col="c")).diff()
    b = -_fred("DGS10").diff()
    a = pd.concat([sp, b], axis=1, keys=["s", "b"]).dropna()
    cpi = _h("fred_cpi").set_index("ts")["v"]
    cpi.index = cpi.index.tz_convert(None)
    yoy = np.log(cpi).diff(12)
    me = a.groupby(a.index.to_period("M")).tail(1).index
    rows = []
    for t in me:
        i = a.index.get_loc(t)
        if i < 252 or i + 126 > len(a):
            continue
        known = t.to_period("M") - 1                     # CPI of month m-1 is out by the end of month m
        if pd.Timestamp(known.start_time) not in yoy.index:
            continue
        rows.append((t, yoy.loc[known.start_time], a.iloc[i - 252:i].corr().iloc[0, 1], a.iloc[i + 1:i + 127].corr().iloc[0, 1]))
    D = pd.DataFrame(rows, columns=["t", "x", "c252", "y"]).set_index("t").dropna()
    D = D[D.index >= "1971-01-01"]
    fb = _expanding_ols(D[["c252"]].to_numpy(), D.y.to_numpy(), 7, 60)
    ff = _expanding_ols(D[["c252", "x"]].to_numpy(), D.y.to_numpy(), 7, 60)
    d = (D.y.to_numpy() - fb) ** 2 - (D.y.to_numpy() - ff) ** 2
    L = (D.y.to_numpy() - fb) ** 2
    res = _halves(D.index, d, 10, lambda m: float(np.nanmean(d[m]) / np.nanmean(L[m])))
    A = np.column_stack([np.ones(len(D)), D.c252, D.x])
    res["coef_x_full"] = float(np.linalg.lstsq(A, D.y.to_numpy(), rcond=None)[0][2])
    return res, "MSE next-126d corr(S&P, bond return) with CPI y/y"


# ---------------------------------------------------------------- F7 index roll window and energy calendar spreads
def f7():
    e = _h("eia_futures")
    e["day"] = e.ts.dt.tz_convert(None).dt.normalize()
    vals = []
    for sym in ("wti", "heatoil", "rbob", "natgas"):
        p = e[e.sym == sym].pivot_table(index="day", columns="c", values="px")
        if 1 not in p or 2 not in p:
            continue
        sp = ((p[2] - p[1]) / p[2]).dropna()
        sp = sp[sp.index >= "1991-01-01"]
        for per, s in sp.groupby(sp.index.to_period("M")):
            prev = sp[sp.index < s.index[0]]
            if len(prev) == 0 or len(s) < 15:
                continue
            path = pd.concat([prev.iloc[-1:], s])
            roll = path.iloc[5] - path.iloc[0]
            other = [path.iloc[k + 5] - path.iloc[k] for k in range(5, len(path) - 5)]
            vals.append((s.index[0], sym, roll - np.mean(other)))
    D = pd.DataFrame(vals, columns=["t", "sym", "d"])
    M = D.groupby("t").d.mean()                         # pooled across contracts, one value per month
    return _halves(M.index, M.to_numpy(), 3), "roll-window spread change minus other weeks"


FAMILY = {"F1": f1, "F2": f2, "F3": f3, "F4": f4, "F5": f5, "F6": f6, "F7": f7}
SIGN = {"F1": 1, "F2": 1, "F3": 1, "F4": 1, "F5": 1, "F6": 1, "F7": 1}   # skill is already oriented (> 0 = expected)


def run():
    out = {}
    for k, fn in FAMILY.items():
        r, what = fn()
        out[k] = {"what": what, **r}
    pc = [out[k]["conf"]["p"] if np.isfinite(out[k]["conf"]["p"]) else 1.0 for k in FAMILY]
    ok, adj = stats.bh(pc, 0.10)
    for (k, o), passed, a in zip(out.items(), ok, adj):
        dsc, cnf = o["disc"], o["conf"]
        o["bh_conf"] = bool(passed)
        o["p_conf_adj"] = float(a)
        o["valid"] = bool(dsc["skill"] > 0 and dsc["p"] <= 0.10 and cnf["skill"] > 0 and passed)
    run_t = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    gate._log([{"hid": "_relations_family_19", "run": run_t, "kind": "relationship_family", "m": len(FAMILY),
                "valid": [k for k, o in out.items() if o["valid"]]}])
    (paths.FINDINGS / "_relations_19.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    return out


def weekly_var_forecasts():
    """F1's model as a forecast series: each Friday, SPY's next-5-day variance from log-HAR + VIX (expanding fit on
    known labels) and from VIX² alone. Index: Friday dates (naive, normalised)."""
    spy = _px("SPY")
    r = np.log(spy).diff().dropna()
    r2 = (r ** 2).clip(lower=1e-8)
    vix = _px("^VIX", "yahoo_vol", "c").reindex(r.index).ffill()
    fri = r.index[r.index.weekday == 4]
    pos = r.index.get_indexer(fri)
    fut = np.array([r2.iloc[p + 1:p + 6].sum() if p + 6 <= len(r2) else np.nan for p in pos])
    D = pd.DataFrame({"y": fut, "rv1": r2.loc[fri].to_numpy(), "rv5": r2.rolling(5).mean().loc[fri].to_numpy(),
                      "rv22": r2.rolling(22).mean().loc[fri].to_numpy(), "vix": (vix.loc[fri] ** 2 / 1e4 / 252).to_numpy()}, index=fri)
    D = D[D.index >= "1993-03-01"]
    ly = np.log(D.y.to_numpy())
    full = np.column_stack([np.log(D[["rv1", "rv5", "rv22"]].to_numpy()), np.log(D.vix.to_numpy())])
    ff = _expanding_ols(full, ly, 2, 156)
    rf = pd.Series(ly - ff).expanding().var().shift(2)
    return pd.DataFrame({"har_vix": np.exp(ff + 0.5 * rf.to_numpy()), "vix_only": D.vix.to_numpy() * 5}, index=D.index)
