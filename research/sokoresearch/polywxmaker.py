"""H47: passive bids on cheap Polymarket daily-temperature buckets (all cities).

Every whole UTC hour from 48 h to 12 h before the end of the market's local day, a bucket whose last traded Yes price
is inside a band gets a resting bid for Yes at that price minus delta. The bid fills only if, before the next whole
hour, a taker trades through it (sells Yes below the bid or buys No above 1 - bid). One fill per market. A filled
share pays 1 if the bucket resolves Yes. Maker fee 0, rebates ignored. Data: hist/pm_wx_test_markets (random events,
seed 47, outside 16-25 Dec 2026) and hist/pm_wx_test_trades (data-api v2 taker tape).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import bt, gate, paths

TZ = {
    "amsterdam": "Europe/Amsterdam", "ankara": "Europe/Istanbul", "atlanta": "America/New_York", "austin": "America/Chicago",
    "beijing": "Asia/Shanghai", "buenos-aires": "America/Argentina/Buenos_Aires", "busan": "Asia/Seoul",
    "cape-town": "Africa/Johannesburg", "chengdu": "Asia/Shanghai", "chicago": "America/Chicago", "chongqing": "Asia/Shanghai",
    "dallas": "America/Chicago", "denver": "America/Denver", "guangzhou": "Asia/Shanghai", "helsinki": "Europe/Helsinki",
    "hong-kong": "Asia/Hong_Kong", "houston": "America/Chicago", "istanbul": "Europe/Istanbul", "jakarta": "Asia/Jakarta",
    "jeddah": "Asia/Riyadh", "jinan": "Asia/Shanghai", "karachi": "Asia/Karachi", "kuala-lumpur": "Asia/Kuala_Lumpur",
    "lagos": "Africa/Lagos", "london": "Europe/London", "los-angeles": "America/Los_Angeles", "lucknow": "Asia/Kolkata",
    "madrid": "Europe/Madrid", "manila": "Asia/Manila", "mexico-city": "America/Mexico_City", "miami": "America/New_York",
    "milan": "Europe/Rome", "moscow": "Europe/Moscow", "munich": "Europe/Berlin", "nyc": "America/New_York",
    "panama-city": "America/Panama", "paris": "Europe/Paris", "qingdao": "Asia/Shanghai", "san-francisco": "America/Los_Angeles",
    "sao-paulo": "America/Sao_Paulo", "seattle": "America/Los_Angeles", "seoul": "Asia/Seoul", "shanghai": "Asia/Shanghai",
    "shenzhen": "Asia/Shanghai", "singapore": "Asia/Singapore", "taipei": "Asia/Taipei", "tel-aviv": "Asia/Jerusalem",
    "tokyo": "Asia/Tokyo", "toronto": "America/Toronto", "warsaw": "Europe/Warsaw", "wellington": "Pacific/Auckland",
    "wuhan": "Asia/Shanghai", "zhengzhou": "Asia/Shanghai",
}
BANDS = {"b03_15": (0.03, 0.15), "b15_40": (0.15, 0.40)}
DELTAS = (0.01, 0.03)
LEAD = (12.0, 48.0)  # hours before the end of the local day
SPLIT = pd.Timestamp("2026-08-01")


def panel(markets="pm_wx_test_markets", trades="pm_wx_test_trades"):
    """Markets with local day end (UTC) and outcome; taker trades as Yes-price events."""
    M = pd.read_parquet(paths.HIST / f"{markets}.parquet")
    M = M[M.city.isin(TZ) & M.p0.notna() & M.p0.isin([0.0, 1.0])].copy()
    M["id"] = M.id.astype(str)
    M["dayend"] = [(pd.Timestamp(d) + pd.Timedelta(days=1)).tz_localize(TZ[c]).tz_convert("UTC") for d, c in zip(M.day, M.city)]
    T = pd.read_parquet(paths.HIST / f"{trades}.parquet")
    T["id"] = T.id.astype(str)
    T = T[T.id.isin(M.id)].copy()
    # Yes price of each trade and whether it sells Yes (or buys No) = hits Yes bids
    T["py"] = np.where(T["first"], T.price, 1 - T.price).astype(float)
    T["hits_bid"] = np.where(T["first"], ~T.buy, T.buy)
    T = T.sort_values(["id", "ts", "n"], ascending=[True, True, False])
    return M, T


def fills(M, T, band, delta):
    lo, hi = band
    out = []
    end = M.set_index("id")
    for i, g in T.groupby("id", sort=False):
        m = end.loc[i]
        t0, t1 = m.dayend - pd.Timedelta(hours=LEAD[1]), m.dayend - pd.Timedelta(hours=LEAD[0])
        ts = g.ts.values
        py = g.py.values
        hb = g.hits_bid.values
        hours = pd.date_range(t0.ceil("h"), t1, freq="h")
        for h in hours:
            k = np.searchsorted(ts, h.to_datetime64(), side="left") - 1  # last trade strictly before the hour
            if k < 0:
                continue
            ref = py[k]
            if not (lo <= ref <= hi):
                continue
            b = round(ref - delta, 3)
            if b <= 0:
                continue
            a, z = k + 1, np.searchsorted(ts, (h + pd.Timedelta(hours=1)).to_datetime64(), side="left")
            w = np.where(hb[a:z] & (py[a:z] < b - 1e-9))[0]
            if len(w):
                tf = pd.Timestamp(ts[a + w[0]]).tz_localize("UTC")
                out.append((i, m.event, tf, b, m.p0))
                break
    d = pd.DataFrame(out, columns=["id", "ev", "ts", "q", "y"])
    d["won"] = d.y == 1.0
    d["net"] = d.won.astype(float) - d.q
    d["price"] = d.q
    d["yes"] = True
    d["day"] = d.ts.dt.floor("D").dt.tz_convert(None)
    d["frac"] = 0.01
    return d


def h47():
    from .polymacro import simulate
    M, T = panel()
    B = {f"{bk}_d{int(100 * dl):02d}": fills(M, T, bv, dl) for bk, bv in BANDS.items() for dl in DELTAS}
    days = sorted(set().union(*[set(b.day) for b in B.values()]))
    idx = pd.DatetimeIndex(days)
    ppy = len(idx) / max((idx.max() - idx.min()).days / 365.25, 0.5)
    lines = [f"Test data: {M.id.nunique()} markets, {M.event.nunique()} events, {T.shape[0]} taker trades, "
             f"{idx.min():%d %b %Y} → {idx.max():%d %b %Y}.", "",
             "| Config | Fills | Events | Won | Mean bid | Net c/share | SE (event) | Feb-Jul c | Aug-Dec c |", "|---|---|---|---|---|---|---|---|---|"]
    results = {}
    for k, b in B.items():
        r, log, eq = simulate(b, days, bank0=200.0, cap_rel=0.20)
        held = pd.Series([float((b.day == x).any()) for x in idx], index=idx)
        results[k] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
        gs = b.groupby("ev").net.apply(lambda x: (x - b.net.mean()).sum())
        se = float(np.sqrt((gs ** 2).sum()) / len(b)) if len(b) else float("nan")
        a, z = b[b.day < SPLIT], b[b.day >= SPLIT]
        lines.append(f"| `{k}` | {len(b)} | {b.ev.nunique()} | {b.won.mean():.3f} | {b.q.mean():.3f} | {100 * b.net.mean():+.2f} | "
                     f"{100 * se:.2f} | {100 * a.net.mean():+.2f} | {100 * z.net.mean():+.2f} |")
    r = gate.evaluate("H47_pm_weather_cheap_maker", results, ppy, holdout_days=90, n_folds=4, horizon=1, notes="\n".join(lines))
    best = B[r["best_cfg"]]
    r["halves_c"] = [100 * best[best.day < SPLIT].net.mean(), 100 * best[best.day >= SPLIT].net.mean()]
    return r
