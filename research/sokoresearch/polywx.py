"""H44: Polymarket NYC daily high temperature buckets against NOAA's NBM station forecast for KLGA
(hypotheses/H44_pm_nyc_weather_nbm.toml). Discovery on pm_wx_nyc_* (2025); the test uses pm_wx_nyc26_* only.
Not investment advice."""
import re

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import bt, gate, paths

BIAS = -0.35
SIG = ((36, 2.75), (48, 2.9), (72, 3.1), (1e9, 3.3))
FEE, HALF, HALF_STRESS = 0.05, 0.015, 0.03
THETAS = (0.08, 0.12)


def bounds(q):
    q = q.replace("be tween", "between").replace("–", "-")
    for pat, f in ((r"between (-?\d+)-(-?\d+)°F", lambda g: (int(g[0]), int(g[1]))), (r"(-?\d+)°F or (?:below|lower)", lambda g: (-99, int(g[0]))),
                   (r"(-?\d+)°F or (?:higher|above)", lambda g: (int(g[0]), 199)), (r"be (-?\d+)°F on", lambda g: (int(g[0]), int(g[0])))):
        r = re.search(pat, q)
        if r:
            return f(r.groups())
    return None


def mdate(q, ts):
    g = re.search(r"on ([A-Z][a-z]+) (\d+)", q)
    if not g:
        return None
    e = pd.Timestamp(ts).tz_convert(None)
    d = pd.Timestamp(f"{g.group(1)} {g.group(2)} {e.year}")
    if d - e > pd.Timedelta(days=200):
        d = d - pd.DateOffset(years=1)
    return d.date().isoformat()


def panel(markets="pm_wx_nyc26_markets", prices="pm_wx_nyc26_prices"):
    m = pd.read_parquet(paths.HIST / f"{markets}.parquet")
    B = m.q.map(bounds)
    m = m[B.notna()].copy()
    m["lo"] = [b[0] for b in B[B.notna()]]
    m["hi"] = [b[1] for b in B[B.notna()]]
    m["date"] = [mdate(q, t) for q, t in zip(m.q, m.ts)]
    m = m[m.date.notna()]
    px = pd.read_parquet(paths.HIST / f"{prices}.parquet").sort_values(["token", "ts"])
    nb = pd.read_parquet(paths.HIST / "nbm_klga.parquet")
    nb["valid"] = nb["valid"].astype(str)
    g = {t: d for t, d in px.groupby("token")}
    nbg = {v: d.sort_values("tk") for v, d in nb.groupby("valid")}
    rows = []
    for r in m.itertuples():
        d, f = g.get(r.token), nbg.get(r.date)
        if d is None or f is None:
            continue
        t20 = pd.Timestamp(r.date, tz="UTC") + pd.Timedelta(hours=20)
        prev, first = np.nan, True
        for ts, p in zip(d.ts, d.p):
            lead = (t20 - ts).total_seconds() / 3600
            ff = f[f.tk <= ts]
            if lead > 24 and len(ff):
                x = ff.iloc[-1]
                sig = next(v for k, v in SIG if lead <= k)
                mu = x.txn + BIAS
                pm = norm.cdf((r.hi + 0.5 - mu) / sig) - norm.cdf((r.lo - 0.5 - mu) / sig)
                rows.append({"id": r.id, "ev": r.event, "date": r.date, "ts": ts, "lead": lead, "p": p, "prev": prev, "first": first,
                             "y": float(r.p0 == 1.0), "model": float(pm)})
            prev, first = p, False
    return pd.DataFrame(rows)


def bets(X, theta, half=HALF):
    F = X[(X.p != 0.5) & ~X["first"] & (X.p != X.prev)]
    d = F[(F.model - F.p).abs() > theta].copy()
    yes = d.model > d.p
    d["q"] = np.where(yes, d.p, 1 - d.p)
    d["won"] = np.where(yes, d.y, 1 - d.y) == 1.0
    d["price"] = d.q + half + FEE * d.q * (1 - d.q)
    d["net"] = d.won.astype(float) - d.price
    d["yes"] = yes
    d = d[(d.q > 0.02) & (d.q < 0.98) & (d.price < 1)].sort_values("ts").drop_duplicates("id")
    d["day"] = d.ts.dt.floor("D").dt.tz_convert(None)
    d["frac"] = 0.01
    return d


def h44():
    from .polymacro import simulate
    X = panel()
    F = X[(X.p != 0.5) & ~X["first"] & (X.p != X.prev)]
    bm, bs = float(((F.p - F.y) ** 2).mean()), float(((F.model - F.y) ** 2).mean())
    B = {f"theta{t:.2f}": bets(X, t) for t in THETAS}
    B2 = {f"theta{t:.2f}": bets(X, t, HALF_STRESS) for t in THETAS}
    days = sorted(set().union(*[set(b.day) for b in B.values()]))
    idx = pd.DatetimeIndex(days)
    ppy = len(idx) / max((idx.max() - idx.min()).days / 365.25, 0.5)
    lines = [f"Test data: {X.id.nunique()} markets, {len(F)} filtered snapshots (lead > 24 h), {idx.min():%d %b %Y} → {idx.max():%d %b %Y}. "
             f"Brier: market {bm:.4f}, model {bs:.4f}.", "", "| Config | Bets | Events | Won | Net c/share (1.5 c) | SE | Net c (3 c stress) | Yes / No c |", "|---|---|---|---|---|---|---|---|"]
    results = {}
    for k, b in B.items():
        r, log, eq = simulate(b, days, bank0=200.0, cap_rel=0.20)
        held = pd.Series([float((b.day == x).any()) for x in idx], index=idx)
        results[k] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
        gs = b.groupby("ev").net.apply(lambda x: (x - b.net.mean()).sum())
        se = float(np.sqrt((gs ** 2).sum()) / len(b)) if len(b) else float("nan")
        lines.append(f"| `{k}` | {len(b)} | {b.ev.nunique()} | {b.won.mean():.3f} | {100 * b.net.mean():+.2f} | {100 * se:.2f} | "
                     f"{100 * B2[k].net.mean():+.2f} | {100 * b[b.yes].net.mean():+.1f} / {100 * b[~b.yes].net.mean():+.1f} |")
    r = gate.evaluate("H44_pm_nyc_weather_nbm", results, ppy, holdout_days=120, n_folds=4, horizon=1, notes="\n".join(lines))
    r["brier"] = {"market": bm, "model": bs}
    r["stress_net_c"] = 100 * B2[r["best_cfg"]].net.mean()
    return r
