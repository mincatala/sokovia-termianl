"""H45: Polymarket crypto strike / range markets scored on the real trade tape (hypotheses/H45_pm_crypto_tape.toml).

What changed against H43 (void): every signal and every fill comes from trades that really happened.
- Signal at a trade (time t): the model's probability against the price that trade revealed, with spot from
  Binance 1-minute closes known at t and the market's own last traded price.
- Fill: the next price revealed for our outcome by a real taker buy (or a sell of the other outcome) at least
  60 s after the signal and within 30 min, up to that trade's size, never above the signal price + 1 c.
  Fee 0.07 q(1-q). No midpoints anywhere.
- Model (fixed on 2025, frozen for 2026): HAR forecast of hourly variance from 1-minute returns, the empirical
  distribution of standardised returns (fat tails, skew) instead of a normal, and a logistic blend of the model
  with the market's last price (the market knows things the model does not).
Not investment advice."""
import numpy as np
import pandas as pd

from . import paths
from .polycrypto import ASSET, strikes

FEE = 0.07
DELAY_S, WINDOW_S, LIMIT_C = 60, 1800, 0.01
TAU_H = (6, 168)
H_BUCKETS = np.array([6, 12, 24, 48, 96, 168])
CAP_USD = 10.0


# ------------------------------------------------------------------ spot and volatility
def _secs(ts):
    """UTC seconds of a tz-aware datetime Series, whatever its stored unit."""
    return ((pd.to_datetime(ts, utc=True) - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy("int64")


def spot():
    K = pd.read_parquet(paths.HIST / "binance_spot_1m.parquet")
    out = {}
    for s, d in K.groupby("sym"):
        d = d.drop_duplicates("ts").sort_values("ts")
        out[s] = (_secs(d.ts), d.c.to_numpy("float64"))
    return out


def hourly_rv(S):
    """Hourly realised variance from 1-minute log returns: {asset: Series indexed by hour end (UTC seconds)}."""
    out = {}
    for a, (t, c) in S.items():
        r = np.diff(np.log(c))
        h = (t[1:] - 1) // 3600 * 3600 + 3600
        rv = pd.Series(r ** 2).groupby(h).sum()
        n = pd.Series(1, index=range(len(h))).groupby(h).sum()
        out[a] = rv[n.reindex(rv.index).to_numpy() >= 50]
    return out


def har_features(rv):
    """Mean hourly variance over the last 1, 24 and 168 complete hours, indexed by hour end."""
    full = rv.reindex(np.arange(rv.index.min(), rv.index.max() + 1, 3600))
    f = pd.DataFrame({"h1": full, "h24": full.rolling(24, min_periods=18).mean(), "h168": full.rolling(168, min_periods=120).mean()})
    return f


def har_fit(RV, until):
    """Per horizon bucket H: OLS of the mean hourly variance over the next H hours on (1, h1, h24, h168), pooled over
    assets after dividing by each asset's h168 (scale free), on hours ending before `until` (UTC seconds)."""
    coefs = {}
    for H in H_BUCKETS:
        Xs, ys = [], []
        for a, rv in RV.items():
            f = har_features(rv)
            full = f.h1
            fut = full[::-1].rolling(int(H), min_periods=int(0.75 * H)).mean()[::-1].shift(-1)
            d = pd.concat([f, fut.rename("y")], axis=1).dropna()
            d = d[(d.index + H * 3600) < until]
            sc = d.h168
            Xs.append(np.c_[np.ones(len(d)), (d.h1 / sc).clip(upper=20), (d.h24 / sc).clip(upper=10)])
            ys.append((d.y / sc).clip(upper=20).to_numpy())
        X, y = np.vstack(Xs), np.concatenate(ys)
        coefs[int(H)] = np.linalg.lstsq(X, y, rcond=None)[0]
    return coefs


def har_var(f_row, H, coefs):
    """Forecast of mean hourly variance over the next H hours (interpolated between buckets in log H)."""
    h1, h24, h168 = f_row
    x = np.array([1.0, min(h1 / h168, 20), min(h24 / h168, 10)])
    v = np.array([max(coefs[int(b)] @ x, 0.05) for b in H_BUCKETS]) * h168
    return float(np.exp(np.interp(np.log(H), np.log(H_BUCKETS), np.log(v))))


def z_table(S, RV, coefs, until, step_h=6):
    """Empirical standardised returns z = log(S_{t+H}/S_t) / sqrt(H * var_hat) per horizon bucket, pooled over assets,
    from hours ending before `until` (sampled every `step_h` hours). Returns {H: sorted z}."""
    out = {int(H): [] for H in H_BUCKETS}
    for a, (t, c) in S.items():
        f = har_features(RV[a]).dropna()
        f = f[f.index < until]
        f = f.iloc[::step_h]
        for H in H_BUCKETS:
            end = f.index + H * 3600
            ok = end < until
            i0 = np.searchsorted(t, f.index[ok], side="right") - 1
            i1 = np.searchsorted(t, end[ok], side="right") - 1
            lr = np.log(c[i1] / c[i0])
            v = np.array([har_var(r, H, coefs) for r in f[ok].to_numpy()])
            out[int(H)].append(lr / np.sqrt(H * v))
    return {H: np.sort(np.concatenate(z)) for H, z in out.items()}


def zcdf(Z, H, z):
    """Empirical CDF at z for horizon H (nearest bucket in log H), with the extreme tails kept finite."""
    b = int(H_BUCKETS[np.argmin(np.abs(np.log(H_BUCKETS) - np.log(H)))])
    zs = Z[b]
    return (np.searchsorted(zs, z, side="right") + 0.5) / (len(zs) + 1)


# ------------------------------------------------------------------ tape panel
def logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def tape(markets, trades):
    """Markets with strikes and their trades, as one frame per market: t (s), price of the FIRST outcome implied by the
    trade (pf), and the ask that trade revealed: for the first outcome (ask_f) or the second (ask_s), with its size."""
    m = pd.read_parquet(paths.HIST / f"{markets}.parquet")
    m["asset"] = m.series.str.split("-").str[0].map(ASSET)
    st = m.q.map(strikes)
    m = m[st.notna() & m.asset.notna()].copy()
    st = m.q.map(strikes)
    m["lo"] = [s[0] for s in st]
    m["hi"] = [s[1] for s in st]
    m["T"] = _secs(pd.to_datetime(m.end, utc=True, format="mixed"))
    m["id"] = m.id.astype(str)
    tr = pd.read_parquet(paths.HIST / f"{trades}.parquet", columns=["id", "ts", "first", "buy", "price", "size", "n"])
    tr["id"] = tr.id.astype(str)
    tr = tr[tr.id.isin(set(m.id)) & (tr.price > 0) & (tr.price < 1)]
    tr["t"] = _secs(tr.ts)
    tr = tr.sort_values(["id", "t", "n"], ascending=[True, True, False])
    p = tr.price.to_numpy("float64")
    f = tr["first"].to_numpy()
    b = tr.buy.to_numpy()
    tr["pf"] = np.where(f, p, 1 - p)
    # a taker BUY of token X at p reveals an ask p for X; a taker SELL of X at p reveals a bid p on X, i.e. an ask
    # 1-p for the other outcome (complementary orders are matched)
    tr["side_first"] = np.where(b, f, ~f)          # outcome whose ask was revealed
    tr["ask"] = np.where(b, p, 1 - p)
    tr["usd"] = tr["ask"] * tr["size"]
    return m.set_index("id"), tr


def har_var_vec(F, H, coefs):
    """har_var for arrays: F = (n, 3) of h1, h24, h168; H = (n,) hours."""
    h1, h24, h168 = F[:, 0], F[:, 1], F[:, 2]
    X = np.c_[np.ones(len(F)), np.minimum(h1 / h168, 20), np.minimum(h24 / h168, 10)]
    V = np.stack([np.maximum(X @ coefs[int(b)], 0.05) * h168 for b in H_BUCKETS], axis=1)
    lh, lb = np.log(H), np.log(H_BUCKETS)
    j = np.clip(np.searchsorted(lb, lh) - 1, 0, len(lb) - 2)
    w = np.clip((lh - lb[j]) / (lb[j + 1] - lb[j]), 0, 1)
    lv = np.log(V)
    return np.exp(lv[np.arange(len(F)), j] * (1 - w) + lv[np.arange(len(F)), j + 1] * w)


def zcdf_vec(Z, H, z):
    b = H_BUCKETS[np.argmin(np.abs(np.log(H_BUCKETS)[None, :] - np.log(H)[:, None]), axis=1)]
    out = np.empty(len(z))
    for bb in np.unique(b):
        k = b == bb
        zs = Z[int(bb)]
        out[k] = (np.searchsorted(zs, z[k], side="right") + 0.5) / (len(zs) + 1)
    out[np.isposinf(z)] = 1.0
    out[np.isneginf(z)] = 0.0
    return out


def events(m, tr, S, RV, coefs, Z):
    """Every trade 6-168 h before resolution with the model computed from information known at that trade: spot =
    last 1-minute close at or before it (at most 3 min old), HAR features from the last complete hour. Also carries
    the market's previous traded price of the first outcome (pf_prev), the ask this trade revealed and its side."""
    d = tr.join(m[["asset", "lo", "hi", "T", "p0"]], on="id")
    d["tau"] = (d["T"] - d.t) / 3600
    d = d[(d.tau >= TAU_H[0]) & (d.tau <= TAU_H[1])].copy()
    d["pf_prev"] = d.groupby("id").pf.shift(1)
    d = d[d.pf_prev.notna()]
    out = []
    for a, g in d.groupby("asset"):
        t_s, c_s = S[a]
        i = np.searchsorted(t_s, g.t.to_numpy(), side="right") - 1
        ok = (i >= 0) & (g.t.to_numpy() - t_s[np.maximum(i, 0)] <= 180)
        f = har_features(RV[a])
        hk = (g.t.to_numpy() // 3600) * 3600
        Fx = f.reindex(hk).to_numpy()
        ok &= ~np.isnan(Fx).any(axis=1)
        g, i, Fx = g[ok].copy(), i[ok], Fx[ok]
        tau = g.tau.to_numpy()
        sd = np.sqrt(tau * har_var_vec(Fx, tau, coefs))
        s0 = c_s[i]
        lo, hi = g.lo.to_numpy(), g.hi.to_numpy()
        with np.errstate(divide="ignore"):
            zl = np.where(lo <= 0, -np.inf, np.log(np.maximum(lo, 1e-12) / s0) / sd)
            zh = np.where(np.isinf(hi), np.inf, np.log(np.minimum(hi, 1e300) / s0) / sd)
        g["model"] = np.clip(zcdf_vec(Z, tau, zh) - zcdf_vec(Z, tau, zl), 0.001, 0.999)
        g["S"] = s0
        out.append(g)
    E = pd.concat(out)
    E["y"] = (E.p0 == 1.0).astype(float)
    return E[["id", "asset", "t", "n", "tau", "pf", "pf_prev", "side_first", "ask", "usd", "model", "y", "T", "S"]].reset_index(drop=True)


def blend_fit(E):
    """Logistic regression y ~ 1 + logit(model) + logit(previous traded price) + logit(model) * short (tau < 24 h)."""
    import statsmodels.api as sm
    X = blend_X(E)
    w = 1.0 / E.groupby("id").id.transform("size")                   # each market weighs the same
    fit = sm.GLM(E.y.to_numpy(), X, family=sm.families.Binomial(), freq_weights=w.to_numpy() * len(E.id.unique()) / w.sum()).fit()
    return fit.params


def blend_X(E):
    lm, lp = logit(E.model.to_numpy()), logit(E.pf_prev.to_numpy())
    sh = (E.tau.to_numpy() < 24).astype(float)
    return np.c_[np.ones(len(E)), lm, lp, lm * sh]


def blend(E, beta):
    return 1 / (1 + np.exp(-(blend_X(E) @ beta)))


# ------------------------------------------------------------------ strategy on the tape
def fills(E, tr, theta, cap=CAP_USD, delay=DELAY_S, window=WINDOW_S, limit=LIMIT_C, first_touch=False, every_s=None):
    """Signal at a trade that revealed an ask for outcome X: P_X - ask - fee > theta, with P from information known
    before that trade. First signal per market. Fill at the asks of X revealed by later real trades in
    [t + delay, t + window] (first_touch: the signal trade itself and later), at most signal ask + limit, until `cap`
    dollars; unfilled signals are dropped. every_s: instead of one signal per market, the first signal in each
    `every_s`-second slot of each market (repeated entries, each with its own fill)."""
    E = E.copy()
    E["Pq"] = np.where(E.side_first, E.P, 1 - E.P)
    E["q"] = E.ask
    E["edge"] = E.Pq - E.q - FEE * E.q * (1 - E.q)
    S = E[(E.edge > theta) & (E.q > 0.02) & (E.q < 0.98)].sort_values(["t", "n"], ascending=[True, False])
    S = S.drop_duplicates("id") if every_s is None else S.assign(slot=S.t // every_s).drop_duplicates(["id", "slot"])
    g = {k: d for k, d in tr[tr.id.isin(set(S.id))].groupby("id")}
    out = []
    for r in S.itertuples():
        d = g[r.id]
        if first_touch:
            w = d[((d.t > r.t) | ((d.t == r.t) & (d.n <= r.n))) & (d.t <= r.t + window)]
        else:
            w = d[(d.t >= r.t + delay) & (d.t <= r.t + window)]
        w = w[(w.side_first == r.side_first) & (w.ask <= r.q + limit)]
        usd = sh = 0.0
        for a, u in zip(w.ask.to_numpy(), w.usd.to_numpy()):
            take = min(u, cap - usd)
            usd += take
            sh += take / a
            if usd >= cap - 1e-9:
                break
        if usd < cap - 1e-9:
            continue
        px = usd / sh
        won = (r.y == 1.0) == r.side_first
        out.append({"id": r.id, "asset": r.asset, "t": r.t, "tau": r.tau, "q": r.q, "px": px, "P": r.Pq, "won": won,
                    "net": float(won) - px - FEE * px * (1 - px), "T": r.T})
    B = pd.DataFrame(out, columns=["id", "asset", "t", "tau", "q", "px", "P", "won", "net", "T"])
    B.attrs["signals"] = len(S)
    return B


def build(year):
    """Everything for one sample. 2025 = discovery (model fitted in sample, for design only); 2026 = test, with the HAR,
    z table and blend frozen from 2025."""
    S = spot()
    RV = hourly_rv(S)
    cut = int(pd.Timestamp("2025-12-10", tz="UTC").timestamp())
    coefs = har_fit(RV, cut)
    Z = z_table(S, RV, coefs, cut)
    mk, tk = ("pm_crypto_markets", "pm_crypto_trades") if year == 2025 else ("pm_crypto26_markets", "pm_crypto26_trades")
    m, tr = tape(mk, tk)
    E = events(m, tr, S, RV, coefs, Z)
    return m, tr, E, coefs, Z


# ------------------------------------------------------------------ implied volatility from Deribit option trades
SMILE_STEP, SMILE_LOOK = 900, 7200


def smile_grid(opt, step=SMILE_STEP, look=SMILE_LOOK):
    """Every `step` seconds and expiry: weighted quadratic fit of implied vol on log-moneyness ln(K / index) from the
    option trades of the last `look` seconds (known at the grid time). Fewer than 3 strikes or 6 trades → flat at the
    amount-weighted median. Returns {(sym, g): (expiries s, coefs (n,3), m range (n,2), index)}."""
    out = {}
    for sym, d in opt.groupby("sym"):
        d = d.dropna(subset=["iv"]).sort_values("ts")
        t = _secs(d.ts)
        x = _secs(d.expiry)
        k, iv, idx, amt = d.k.to_numpy(), d.iv.to_numpy() / 100, d.idx.to_numpy(), d.amt.to_numpy()
        for g in range((t.min() // step + 1) * step, t.max() + 1, step):
            i0, i1 = np.searchsorted(t, g - look, "right"), np.searchsorted(t, g, "right")
            if i1 - i0 < 5:
                continue
            ix = idx[i1 - 1]
            xs, cs, rs = [], [], []
            for xe in np.unique(x[i0:i1]):
                if xe <= g + 1800:
                    continue
                s = slice(i0, i1)
                sel = x[s] == xe
                kk, vv, ww = k[s][sel], iv[s][sel], np.sqrt(amt[s][sel])
                m = np.log(kk / ix)
                ok = (vv > 0.05) & (vv < 5)
                m, vv, ww = m[ok], vv[ok], ww[ok]
                if len(vv) == 0:
                    continue
                if len(np.unique(kk[ok])) >= 3 and len(vv) >= 6:
                    A = np.c_[np.ones(len(m)), m, m ** 2] * ww[:, None]
                    c = np.linalg.lstsq(A, vv * ww, rcond=None)[0]
                    if c[2] < 0:     # a concave smile is noise: refit linear
                        c = np.r_[np.linalg.lstsq(A[:, :2], vv * ww, rcond=None)[0], 0.0]
                    rs.append((m.min(), m.max()))
                else:
                    c = np.array([np.median(vv), 0.0, 0.0])
                    rs.append((0.0, 0.0))
                xs.append(xe)
                cs.append(c)
            if xs:
                out[(sym, g)] = (np.array(xs), np.array(cs), np.array(rs), ix)
    return out


def _iv_at(c, r, m):
    mm = np.clip(m, r[0], r[1]) if r[1] > r[0] else 0.0 * m
    return np.maximum(c[0] + c[1] * mm + c[2] * mm ** 2, 0.05)


def rn_prob_above(G, sym, t, T, K, S0):
    """Risk-neutral P(S_T > K) from the Deribit smile known at the last grid time <= t: total variance interpolated in
    calendar time between the expiries around T, digital by finite difference of Black prices (smile included).
    K is an array; returns nan if no smile."""
    from scipy.stats import norm
    g = (t // SMILE_STEP) * SMILE_STEP
    v = G.get((sym, g))
    if v is None:
        return np.full(len(K), np.nan)
    xs, cs, rs, ix = v
    F = S0
    tauT = (T - t) / (365.25 * 86400)

    def w_at(KK):
        m = np.log(KK / ix)
        lo = np.where(xs <= T)[0]
        hi = np.where(xs >= T)[0]
        if len(hi) == 0:
            j = len(xs) - 1
            return _iv_at(cs[j], rs[j], m) ** 2 * tauT
        j2 = hi[np.argmin(xs[hi])]
        w2 = _iv_at(cs[j2], rs[j2], m) ** 2 * (xs[j2] - t) / (365.25 * 86400)
        if len(lo) == 0:
            return w2 * (T - t) / (xs[j2] - t)
        j1 = lo[np.argmax(xs[lo])]
        w1 = _iv_at(cs[j1], rs[j1], m) ** 2 * (xs[j1] - t) / (365.25 * 86400)
        a = (T - xs[j1]) / max(xs[j2] - xs[j1], 1)
        return np.maximum(w1 + a * (w2 - w1), 1e-8)

    def call(KK):
        w = w_at(KK)
        sw = np.sqrt(w)
        d1 = (np.log(F / KK) + 0.5 * w) / sw
        return F * norm.cdf(d1) - KK * norm.cdf(d1 - sw)

    h = 0.001 * F
    return np.clip(-(call(K + h) - call(K - h)) / (2 * h), 0.0, 1.0)


def add_rn(E, m, G):
    """Risk-neutral probability of each event's first outcome (BTC and ETH only; nan elsewhere or with no smile)."""
    E = E.copy()
    E["rn"] = np.nan
    mm = m[["lo", "hi"]]
    idx = np.where(E.asset.isin(["BTC", "ETH"]))[0]
    lo = mm.lo.reindex(E.id.iloc[idx]).to_numpy()
    hi = mm.hi.reindex(E.id.iloc[idx]).to_numpy()
    out = np.full(len(idx), np.nan)
    a, t, T, S0 = E.asset.to_numpy()[idx], E.t.to_numpy()[idx], E["T"].to_numpy()[idx], E.S.to_numpy()[idx]
    for j in range(len(idx)):
        Ks = []
        if lo[j] > 0:
            Ks.append(lo[j])
        if np.isfinite(hi[j]):
            Ks.append(hi[j])
        p = rn_prob_above(G, a[j], t[j], T[j], np.array(Ks, dtype=float), S0[j])
        if np.isnan(p).any():
            continue
        pa_lo = p[0] if lo[j] > 0 else 1.0
        pa_hi = p[-1] if np.isfinite(hi[j]) else 0.0
        out[j] = pa_lo - pa_hi
    E.loc[E.index[idx], "rn"] = np.clip(out, 0.001, 0.999)
    return E
