"""H43: Polymarket crypto strike / range markets against a zero-drift lognormal model on Binance realised vol
(hypotheses/H43_pm_crypto_vol_model.toml). Discovery was on pm_crypto_* (2025); the test uses pm_crypto26_* only.
Not investment advice."""
import re

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import bt, gate, paths

ASSET = {"bitcoin": "BTC", "btc": "BTC", "ethereum": "ETH", "eth": "ETH", "solana": "SOL", "sol": "SOL", "xrp": "XRP"}
NUM = r"\$?([\d,]+(?:\.\d+)?k?)"
FEE, HALF, HALF_STRESS = 0.07, 0.01, 0.02
THETAS = (0.05, 0.08)


def _num(x):
    x = x.replace(",", "").replace("$", "").lower()
    return float(x.rstrip("k")) * (1000 if x.endswith("k") else 1)


def strikes(q):
    """(lo, hi) of the named outcome from the question text, or None."""
    ql = q.lower().replace("pt", ".")
    r = re.search(r"between " + NUM + r" and " + NUM, ql)
    if r:
        a, b = _num(r.group(1)), _num(r.group(2))
        return (min(a, b), max(a, b))
    r = re.search(r"(?:above|greater than|more than|over) " + NUM, ql)
    if r:
        return (_num(r.group(1)), np.inf)
    r = re.search(r"(?:less than|below|under) " + NUM, ql)
    if r:
        return (0.0, _num(r.group(1)))
    return None


def panel(markets="pm_crypto26_markets", prices="pm_crypto26_prices"):
    """One row per market x 12-hour price point: price at its timestamp, spot and realised vol known then, model."""
    K = pd.read_parquet(paths.HIST / "binance_spot_1h.parquet")
    K = {s: d.drop_duplicates("ts").set_index("ts").c.sort_index() for s, d in K.groupby("sym")}
    m = pd.read_parquet(paths.HIST / f"{markets}.parquet")
    m["asset"] = m.series.str.split("-").str[0].map(ASSET)
    m = m[m.asset.isin(K)].copy()
    st = m.q.map(strikes)
    m = m[st.notna()].copy()
    m["lo"] = [s[0] for s in st[st.notna()]]
    m["hi"] = [s[1] for s in st[st.notna()]]
    m["T"] = pd.to_datetime(m.end, utc=True, format="mixed")
    px = pd.read_parquet(paths.HIST / f"{prices}.parquet").sort_values(["token", "ts"])
    g = {t: d for t, d in px.groupby("token")}
    rows = []
    for r in m.itertuples():
        d = g.get(r.token)
        if d is None:
            continue
        k = K[r.asset]
        lr = np.log(k).diff()
        for j, (ts, p) in enumerate(zip(d.ts, d.p)):
            tau = (r.T - ts).total_seconds() / 3600
            if tau < 12 or tau > 96:
                continue
            i = k.index.searchsorted(ts, side="right") - 1      # last hourly close known at the price's timestamp
            if i < 24 * 30 or ts - k.index[i] > pd.Timedelta(hours=2):   # no stale spot (monthly zips end last month)
                continue
            rows.append({"id": r.id, "asset": r.asset, "ev": f"{r.asset}{r.T}", "ts": ts, "T": r.T, "tau": tau, "p": p,
                         "prev": d.p.iloc[j - 1] if j else np.nan, "first": j == 0, "y": float(r.p0 == 1.0), "S": k.iloc[i],
                         "lo": r.lo, "hi": r.hi, "v7": lr.iloc[i - 24 * 7 + 1:i + 1].std(), "v30": lr.iloc[i - 24 * 30 + 1:i + 1].std()})
    X = pd.DataFrame(rows)

    def prob(v):
        s = X[v] * np.sqrt(X.tau)
        z = lambda K_: np.where(np.isinf(K_), np.inf, np.log(np.maximum(K_, 1e-9) / X.S) / s)  # noqa: E731
        return norm.cdf(z(X.hi)) - norm.cdf(z(X.lo))

    X["model"] = 0.5 * prob("v7") + 0.5 * prob("v30")
    return X


def bets(X, theta, half=HALF):
    F = X[(X.p != 0.5) & ~X["first"] & (X.p != X.prev) & X.model.notna()]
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


def h43():
    from .polymacro import simulate
    X = panel()
    F = X[(X.p != 0.5) & ~X["first"] & (X.p != X.prev) & X.model.notna()]
    brier_m, brier_s = float(((F.p - F.y) ** 2).mean()), float(((F.model - F.y) ** 2).mean())
    B = {f"theta{t:.2f}": bets(X, t) for t in THETAS}
    B2 = {f"theta{t:.2f}": bets(X, t, HALF_STRESS) for t in THETAS}
    days = sorted(set().union(*[set(b.day) for b in B.values()]))
    idx = pd.DatetimeIndex(days)
    ppy = len(idx) / max((idx.max() - idx.min()).days / 365.25, 0.5)
    lines = [f"Test data: {X.id.nunique()} markets resolving after 10 Dec 2025, {len(F)} filtered snapshots, "
             f"{idx.min():%d %b %Y} → {idx.max():%d %b %Y}. Brier on filtered snapshots: market {brier_m:.4f}, model {brier_s:.4f}.", "",
             "| Config | Bets | Events | Won | Net c/share (1 c) | SE (event-clustered) | Net c (2 c stress) | Yes / No side c |", "|---|---|---|---|---|---|---|---|"]
    results = {}
    for k, b in B.items():
        r, log, eq = simulate(b, days, bank0=200.0, cap_rel=0.20)
        held = pd.Series([float((b.day == x).any()) for x in idx], index=idx)
        results[k] = bt.Result(r, r, r * 0, r * 0, held, ppy, held)
        gs = b.groupby("ev").net.apply(lambda x: (x - b.net.mean()).sum())
        se = float(np.sqrt((gs ** 2).sum()) / len(b)) if len(b) else float("nan")
        lines.append(f"| `{k}` | {len(b)} | {b.ev.nunique()} | {b.won.mean():.3f} | {100 * b.net.mean():+.2f} | {100 * se:.2f} | "
                     f"{100 * B2[k].net.mean():+.2f} | {100 * b[b.yes].net.mean():+.1f} / {100 * b[~b.yes].net.mean():+.1f} |")
    lines += ["", "One bet per market (first qualifying snapshot); positions resolve 12-96 h after the snapshot day, so daily "
              "returns overlap a little. Fee 0.07 q(1-q) on every bet."]
    r = gate.evaluate("H43_pm_crypto_vol_model", results, ppy, holdout_days=180, n_folds=4, horizon=1, notes="\n".join(lines))
    r["brier"] = {"market": brier_m, "model": brier_s}
    r["stress_net_c"] = 100 * B2[r["best_cfg"]].net.mean()
    return r
