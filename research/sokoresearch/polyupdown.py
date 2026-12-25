"""Polymarket «Up or Down» 5-minute crypto markets (BTC, ETH, SOL, XRP), scored on the real trade tape.

Fair value of Up at time t inside the window [t0, t0 + 300 s]: P(S_end >= S_start) with Binance 1-second closes as a
proxy for the Chainlink stream that resolves the market: Phi(x / (sigma sqrt(tau))), x = ln(S_t / S_t0), sigma the
per-second volatility of the last 30 minutes, tau the seconds left. Before t0 the fair value is 0.5 (plus whatever the
previous windows say, which is the question of stage 1). Not investment advice."""
import numpy as np
import pandas as pd
from scipy.stats import norm

from . import paths

FEE = 0.07
WIN = 300


def secs(ts):
    return ((pd.to_datetime(ts, utc=True) - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy("int64")


def spot1s(asset, months=None):
    """(t, c, v, tb) arrays from hist/binance_1s/<asset>_<YYYY-MM>.parquet, sorted, t = close second."""
    fs = sorted((paths.HIST / "binance_1s").glob(f"{asset}_*.parquet"))
    if months is not None:
        fs = [f for f in fs if f.stem.split("_")[1] in months]
    d = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("t").sort_values("t")
    return d.t.to_numpy(), d.c.to_numpy("float64"), d.v.to_numpy("float64"), d.tb.to_numpy("float64")


def tape(markets, trades):
    """Trades of the sample with the window of their market: t, pu (price of Up implied by the trade), side_up (outcome
    whose ask the trade revealed), ask, usd, and the market's t0, asset, up (outcome)."""
    U = pd.read_parquet(paths.HIST / "pm_updown5.parquet")[["id", "asset", "start", "up", "fees", "volume"]]
    m = pd.read_parquet(paths.HIST / f"{markets}.parquet")[["id"]].merge(U, on="id")
    m["t0"] = secs(m.start)
    tr = pd.read_parquet(paths.HIST / f"{trades}.parquet", columns=["id", "ts", "first", "buy", "price", "size", "n"])
    tr = tr[(tr.price > 0) & (tr.price < 1)].merge(m[["id", "asset", "t0", "up", "fees"]], on="id")
    tr["t"] = secs(tr.ts)
    tr = tr.sort_values(["id", "t", "n"], ascending=[True, True, False]).reset_index(drop=True)
    p, f, b = tr.price.to_numpy("float64"), tr["first"].to_numpy(), tr.buy.to_numpy()
    tr["pu"] = np.where(f, p, 1 - p)
    tr["side_up"] = np.where(b, f, ~f)
    tr["ask"] = np.where(b, p, 1 - p)
    tr["usd"] = tr.ask * tr["size"]
    tr["el"] = tr.t - tr.t0                     # seconds since the window opened (negative = before)
    return m, tr


def fair(tr, S, vol_look=1800):
    """Fair P(Up) at each trade from Binance closes known at the trade (last close <= t): x, sigma per second over the
    previous `vol_look` seconds, tau = seconds left. Before the window: 0.5. After the end: nan."""
    out = np.full(len(tr), np.nan)
    xs = np.full(len(tr), np.nan)
    sg = np.full(len(tr), np.nan)
    for a, g in tr.groupby("asset"):
        t, c, _, _ = S[a]
        lc = np.log(c)
        cum = np.r_[0, np.cumsum(np.diff(lc) ** 2)]
        tt, t0 = g.t.to_numpy(), g.t0.to_numpy()
        i = np.searchsorted(t, tt, "right") - 1
        i0 = np.searchsorted(t, t0, "right") - 1
        j = np.searchsorted(t, tt - vol_look, "right") - 1
        ok = (i >= 0) & (j >= 0) & (t[np.maximum(i, 0)] >= tt - 5) & (t[np.maximum(i0, 0)] >= t0 - 5)
        var = (cum[np.maximum(i, 0)] - cum[np.maximum(j, 0)]) / np.maximum(i - j, 1)
        tau = (t0 + WIN - tt).astype(float)
        x = lc[np.maximum(i, 0)] - lc[np.maximum(i0, 0)]
        s = np.sqrt(np.maximum(var, 1e-12))
        p = np.where(tt < t0, 0.5, norm.cdf(x / (s * np.sqrt(np.maximum(tau, 0.5)))))
        p = np.where(tau <= 0, np.nan, p)
        p = np.where(ok, p, np.nan)
        out[g.index] = p
        xs[g.index] = np.where(tt < t0, 0, x)
        sg[g.index] = s
    tr = tr.copy()
    tr["fair"], tr["x"], tr["sig"] = out, xs, sg
    return tr


# ------------------------------------------------------------------ 60-second TWAP era (from 7 Aug 2026)
TWAP_FROM = "2026-08-07"
BASIS_SD = 0.75e-4      # noise of the Chainlink / Binance ratio estimated from the previous hour (sd of the miss)


def window_frame(asset, S):
    """One row per window of `asset`: t0, ptb, final, up, Binance 60 s TWAP at the window end, the Chainlink/Binance
    log basis of that window (known at its end), its estimate from the previous 12 windows (known at t0) and the
    per-second volatility of the 30 minutes before t0."""
    U = pd.read_parquet(paths.HIST / "pm_updown5.parquet")
    g = U[(U.asset == asset) & U.up.notna()].sort_values("start").reset_index(drop=True)
    g["t0"] = secs(g.start)
    t, c, _, _ = S
    cs = np.r_[0, np.cumsum(c)]

    def twap(ts):
        i, j = np.searchsorted(t, ts, "right"), np.searchsorted(t, ts - 60, "right")
        return np.where(i - j >= 50, (cs[i] - cs[j]) / np.maximum(i - j, 1), np.nan)

    g["tw1"] = twap(g.t0.to_numpy() + WIN)
    g["basis"] = np.log(g.final / g.tw1)
    g["basis_est"] = g.basis.shift(1).rolling(12, min_periods=6).median()
    lc = np.log(c)
    cum = np.r_[0, np.cumsum(np.diff(lc) ** 2)]
    i0 = np.searchsorted(t, g.t0.to_numpy(), "right") - 1
    j = np.maximum(i0 - 1800, 0)
    g["s1"] = np.sqrt((cum[np.maximum(i0, 0)] - cum[j]) / np.maximum(i0 - j, 1))
    return g.set_index("id")


def fair_twap(tr, W, S):
    """Fair P(Up) at each in-window trade (0 <= seconds since open < 300) of one asset in the TWAP era, from Binance
    closes known at least 1 s before the trade: the final 60 s TWAP vs the price to beat, with the part of the final
    average already observed when fewer than 60 s are left. nan outside the window or without inputs."""
    t, c, _, _ = S
    lc = np.log(c)
    cs = np.r_[0, np.cumsum(lc)]
    w = W.reindex(tr.id)
    tt = tr.t.to_numpy() - 1
    t0 = w.t0.to_numpy()
    T = t0 + WIN
    tau = (T - tt).astype(float)
    i = np.searchsorted(t, tt, "right") - 1
    ok = (i >= 0) & (t[np.maximum(i, 0)] >= tt - 3) & (tr.el.to_numpy() >= 0) & (tau > 0.5)
    ls = lc[np.maximum(i, 0)]
    s = w.s1.to_numpy()
    # observed part of the final average: closes in (T-60, tt]
    ja = np.searchsorted(t, T - 60, "right")
    n_obs = np.maximum(i + 1 - ja, 0)
    A = np.where(n_obs > 0, (cs[np.maximum(i + 1, 0)] - cs[np.minimum(ja, i + 1)]) / np.maximum(n_obs, 1), 0.0)
    long_ = tau >= 60
    mean = np.where(long_, ls, (n_obs * A + (60 - n_obs) * ls) / 60)
    var = np.where(long_, s ** 2 * np.maximum(tau - 40, 1), ((60 - n_obs) / 60) ** 2 * s ** 2 * np.maximum(tau, 1) / 3)
    z = (mean + w.basis_est.to_numpy() - np.log(w.ptb.to_numpy())) / np.sqrt(var + BASIS_SD ** 2)
    p = norm.cdf(z)
    p = np.where(ok & np.isfinite(z), p, np.nan)
    return p, tau
