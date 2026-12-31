"""H23: 5-day SPY variance forecast, HAR + VIX vs HAR + VIX + GEX + OpEx + fragility (edge board 16).
A forecast test: scored by QLIKE and Diebold-Mariano, booked as one trial, no trading."""
import datetime as dt
import json

import numpy as np
import pandas as pd
from scipy import stats as st

from . import paths

H = 5


def _third_fridays(days):
    out = set()
    for y, m in sorted({(d.year, d.month) for d in days}):
        fr = [d for d in days if d.year == y and d.month == m and d.weekday() == 4]
        cand = pd.Timestamp(y, m, 1) + pd.offsets.WeekOfMonth(week=2, weekday=4)
        if cand in days:
            out.add(cand)
        else:  # holiday: the session before
            prev = [d for d in days if d < cand and d.year == y and d.month == m]
            if prev:
                out.add(prev[-1])
    return out


def build(yahoo, gex, vix):
    d = yahoo.copy()
    d["day"] = pd.to_datetime(d.ts).dt.tz_convert(None).dt.normalize()
    px = d.pivot_table(index="day", columns="sym", values="ac").sort_index()
    spy = px["SPY"].dropna()
    days = spy.index
    r = np.log(spy).diff()
    r2 = (r ** 2).clip(lower=1e-6)
    X = pd.DataFrame(index=days)
    X["rvd"] = np.log(r2)
    X["rvw"] = np.log(r2.rolling(5).mean())
    X["rvm"] = np.log(r2.rolling(22).mean())
    v = vix.set_index("day")["v"].reindex(days).ffill()
    X["vix"] = np.log((v / 100) ** 2 / 252)
    # GEX known 13:00 UTC next day: at the close of t (21:00 UTC) the latest value is the one with tk <= that time
    g = gex[["tk", "gex"]].dropna().sort_values("tk")
    close_t = pd.DatetimeIndex(days).tz_localize("UTC") + pd.Timedelta(hours=21)
    m = pd.merge_asof(pd.DataFrame({"t": close_t}), g.rename(columns={"tk": "t"}), on="t", direction="backward")
    gx = pd.Series(m.gex.to_numpy(), index=days)
    X["gexz"] = (gx - gx.expanding(250).mean()) / gx.expanding(250).std()
    # OpEx share of the 5 target sessions
    tf = _third_fridays(set(days))
    post = pd.Series(0.0, index=days)
    idx = {dd: i for i, dd in enumerate(days)}
    for f in tf:
        i = idx[f]
        post.iloc[i + 1:i + 6] = 1.0
    X["opex"] = sum(post.shift(-k) for k in range(1, H + 1)) / H
    # fragility breadth
    etf = px.drop(columns=[c for c in px if c in ("SPY", "^GSPC", "GC=F")]).reindex(days)
    er = np.log(etf).diff()
    sd = er.rolling(21).std().shift(1)
    hit = (er.abs() > 3 * sd).where(er.notna() & sd.notna())
    X["frag"] = hit.mean(axis=1).rolling(5).mean()
    rv5 = sum(r2.shift(-k) for k in range(1, H + 1))
    X["y"] = np.log(rv5)
    X["rv5"] = rv5
    return X


BASE = ["rvd", "rvw", "rvm", "vix"]
FULL = BASE + ["gexz", "opex", "frag"]


def forecast(X, cols, first="2012-12-31"):
    D = X.dropna(subset=cols)
    days = D.index
    ends = pd.date_range(first, days[-1], freq="BME")
    out = pd.Series(np.nan, index=days)
    for a, b in zip(ends, list(ends[1:]) + [days[-1] + pd.Timedelta(days=1)]):
        pos_a = days.searchsorted(a, side="right")
        tr = D.iloc[:max(pos_a - H, 0)].dropna(subset=["y"])  # targets fully realised by the refit date
        if len(tr) < 300:
            continue
        A = np.column_stack([np.ones(len(tr)), tr[cols].to_numpy()])
        beta, *_ = np.linalg.lstsq(A, tr.y.to_numpy(), rcond=None)
        s2 = np.var(tr.y.to_numpy() - A @ beta, ddof=A.shape[1])
        te = D[(D.index > a) & (D.index <= b)]
        if len(te):
            out.loc[te.index] = np.exp(np.column_stack([np.ones(len(te)), te[cols].to_numpy()]) @ beta + s2 / 2)
    return out


def qlike(rv, f):
    x = rv / f
    return x - np.log(x) - 1


def dm(d, lag=H):
    d = d.dropna().to_numpy()
    T = len(d); m = d.mean(); u = d - m
    lrv = u @ u / T + 2 * sum((1 - k / (lag + 1)) * (u[k:] @ u[:-k]) / T for k in range(1, lag + 1))
    t = m / np.sqrt(lrv / T)
    hln = np.sqrt((T + 1 - 2 * lag + lag * (lag - 1) / T) / T)
    t *= hln
    return t, 1 - st.t.cdf(t, T - 1), T


def run():
    y = pd.read_parquet(paths.HIST / "yahoo_daily.parquet")
    g = pd.read_parquet(paths.HIST / "squeeze_gex.parquet")
    v = pd.read_csv(paths.HIST / "vixcls.csv")
    v = pd.DataFrame({"day": pd.to_datetime(v.iloc[:, 0]), "v": pd.to_numeric(v.iloc[:, 1], errors="coerce")}).dropna()
    X = build(y, g, v)
    fb, ff = forecast(X, BASE), forecast(X, FULL)
    A = pd.DataFrame({"rv": X.rv5, "b": fb, "f": ff}).dropna()
    res = {}
    def seg(lo, hi=None):
        s = A[(A.index >= lo) & ((A.index < hi) if hi else True)]
        lb, lf = qlike(s.rv, s.b), qlike(s.rv, s.f)
        t, p, T = dm(lb - lf)
        return {"n": T, "qlike_base": round(lb.mean(), 4), "qlike_full": round(lf.mean(), 4), "gain_pct": round((1 - lf.mean() / lb.mean()) * 100, 2), "dm_t": round(t, 2), "p_one_sided": round(p, 4)}
    res["2016+"] = seg("2016-01-01"); res["2018+"] = seg("2018-01-01")
    res["2018-21"] = seg("2018-01-01", "2022-01-01"); res["2022+"] = seg("2022-01-01")
    abl = {}
    for c in ["gexz", "opex", "frag"]:
        fc = forecast(X, BASE + [c]); s = pd.DataFrame({"rv": X.rv5, "b": fb, "f": fc}).dropna(); s = s[s.index >= "2018-01-01"]
        abl[c] = round((1 - qlike(s.rv, s.f).mean() / qlike(s.rv, s.b).mean()) * 100, 2)
    r18 = res["2018+"]
    passed = r18["gain_pct"] >= 3 and r18["p_one_sided"] < 0.05 and res["2018-21"]["gain_pct"] > 0 and res["2022+"]["gain_pct"] > 0
    out = {"hid": "H23_vol_forecast", "run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "status": "passed" if passed else "rejected",
           "segments": res, "ablation_gain_2018_pct": abl, "last_forecast": {"day": str(A.index[-1].date()), "base_ann_vol": round(float(np.sqrt(A.b.iloc[-1] / H * 252)) * 100, 1), "full_ann_vol": round(float(np.sqrt(A.f.iloc[-1] / H * 252)) * 100, 1)}}
    with open(paths.TRIALS, "a") as fh:
        fh.write(json.dumps({"hid": "H23_vol_forecast", "run": out["run"], "cfg": "full_vs_base", "kind": "forecast", "gain_2018": r18["gain_pct"], "p": r18["p_one_sided"]}) + "\n")
    (paths.FINDINGS / "H23_vol_forecast.json").write_text(json.dumps(out, indent=1))
    return out, X, fb, ff


if __name__ == "__main__":
    o, *_ = run()
    print(json.dumps(o, indent=1))
