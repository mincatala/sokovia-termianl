"""H10: Sokovia's release forecasts against Polymarket's US macro bucket markets, point in time.

Everything a decision uses is known before the decision time `tau` (release at 08:30 New York, taken as 12:30 UTC,
minus h hours):

* Forecast inputs come from the last ALFRED vintage whose `tk` <= tau (CPI, core, food, payrolls, unemployment,
  ADP after Aug 2022), and from weekly series whose `tk` <= tau (gasoline, initial and continuing claims).
* Models are the specifications of collector.mjs `buildForecasts`, re-estimated by OLS at every release on rows
  built the same way at earlier releases, with first prints as targets. Their spread is the RMSE (or the empirical
  quantiles) of their own out-of-sample errors on releases before this one.
* The Polymarket price is the last hourly bucket that ended at or before tau.
* Outcomes are Polymarket's own resolutions, so a rounding or a delayed release is settled the way bettors were paid.

Nothing here is investment advice: it decides whether H10 has an edge, nothing more."""
import math
import re

import numpy as np
import pandas as pd
from scipy import stats as st

from . import paths

MON = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august", "september",
                                    "october", "november", "december"), 1)}
SKIP = (pd.Period("2020-03", "M"), pd.Period("2021-06", "M"))  # pandemic months, as FC_SKIP in collector.mjs
FAM_SID = {"cpi_mom": "CPIAUCSL", "cpi_yoy": "CPIAUCSL", "core_mom": "CPILFESL", "core_yoy": "CPILFESL", "nfp": "PAYEMS", "ur": "UNRATE"}
STEP = {"cpi_mom": 0.1, "cpi_yoy": 0.1, "core_mom": 0.1, "core_yoy": 0.1, "ur": 0.1, "nfp": None}  # published rounding


def _hist(name):
    return pd.read_parquet(paths.HIST / f"{name}.parquet")


# ------------------------------------------------------------------ vintages
class Vintages:
    """ALFRED vintages: for each series, {vintage time known: Series(obs month → value)} (13 obs per vintage)."""

    def __init__(self):
        a = pd.concat([_hist("alfred_releases"), _hist("alfred_more")])
        a["m"] = pd.to_datetime(a.obs, utc=True).dt.tz_localize(None).dt.to_period("M")
        self.v = {}
        for sid, g in a.groupby("sid"):
            vs = []
            for tk, h in g.groupby("tk"):
                vs.append((pd.Timestamp(tk), pd.Timestamp(h.ts.iloc[0]), h.set_index("m").value.sort_index()))
            vs.sort(key=lambda x: x[0])
            self.v[sid] = vs

    def asof(self, sid, tau):
        """The last vintage known at tau (None if none)."""
        best = None
        for tk, ts, s in self.v.get(sid, []):
            if tk <= tau:
                best = s
            else:
                break
        return best

    def releases(self, sid):
        """[(month, release time known, first-print vintage)] for every vintage that added a new month."""
        out, last = [], None
        for tk, ts, s in self.v.get(sid, []):
            m = s.index.max()
            if last is None or m > last:
                if last is not None:
                    out.append((m, tk, s))
                last = m
        return out


def mom(levels):
    """Month-on-month % changes between consecutive months only (a missing month leaves a gap)."""
    s = levels.sort_index()
    prev = s.shift(1)
    gap = pd.Series([b - a if a is not None else None for a, b in zip([None] + list(s.index[:-1]), s.index)], index=s.index)
    ok = gap.map(lambda g: g is not None and getattr(g, "n", g) == 1)
    return ((s / prev - 1) * 100)[ok]


def avg_prev(ch, m, n):
    """Mean of the n monthly values before month m; tolerates one missing month in six (avgPrev in collector.mjs)."""
    v = [ch.get(m - i) for i in range(1, n + 1)]
    v = [x for x in v if x is not None and np.isfinite(x)]
    return float(np.mean(v)) if v and n - len(v) <= n // 6 else None


# ------------------------------------------------------------------ weekly inputs
class Weekly:
    def __init__(self):
        w = _hist("fred_weekly")
        self.s = {sid: g.sort_values("ts") for sid, g in w.groupby("sid")}

    def month_avg(self, sid, m, tau, scale=1.0):
        """Average of the weeks dated in month m that were public at tau (None if none)."""
        g = self.s[sid]
        per = g.ts.dt.tz_localize(None).dt.to_period("M")
        x = g[(per == m) & (g.tk <= tau)].v
        return float(x.mean()) / scale if len(x) else None

    def monthly(self, sid, scale=1.0):
        g = self.s[sid]
        return (g.assign(m=g.ts.dt.tz_localize(None).dt.to_period("M")).groupby("m").v.mean() / scale)


# ------------------------------------------------------------------ model rows, point in time
def _pct(a, b):
    return (a / b - 1) * 100 if a is not None and b else None


class Inputs:
    def __init__(self):
        self.V, self.W = Vintages(), Weekly()
        self.adp_now = self.W.monthly("ADPMNUSNERSA", 1000.0)  # today's vintage, used only before ADP vintages exist

    def gas_mom(self, m, tau):
        a, b = self.W.month_avg("GASREGW", m, tau), self.W.month_avg("GASREGW", m - 1, tau)
        return _pct(a, b)

    def adp(self, m, tau):
        """ADP private payroll change for month m (thousands) as known at tau."""
        s = self.V.asof("ADPMNUSNERSA", tau)
        if s is not None and m in s.index and (m - 1) in s.index:
            return (s[m] - s[m - 1]) / 1000.0
        if pd.Period("2022-08", "M") <= m:  # vintages exist from here: if m is not in them it was not out yet
            return None
        a, b = self.adp_now.get(m), self.adp_now.get(m - 1)
        return a - b if a is not None and b is not None else None

    def features(self, fam, m, tau):
        """(x, naive, extra) for target month m from data known at tau, or None."""
        V = self.V
        if fam in ("cpi_mom", "cpi_yoy"):
            c, k, f = V.asof("CPIAUCSL", tau), V.asof("CPILFESL", tau), V.asof("CPIUFDSL", tau)
            if c is None or k is None or f is None or m in c.index:
                return None
            cm, km, fm = mom(c), mom(k), mom(f)
            x = [avg_prev(km, m, 12), avg_prev(fm, m, 12), self.gas_mom(m, tau)]
            last = c.index.max()
            return x, (cm.get(last) if last == m - 1 else None), {"lev_prev": c.get(m - 1), "lev_12": c.get(m - 12)}
        if fam in ("core_mom", "core_yoy"):
            k = V.asof("CPILFESL", tau)
            if k is None or m in k.index:
                return None
            km = mom(k)
            last = k.index.max()
            return [avg_prev(km, m, 12), avg_prev(km, m, 3)], (km.get(last) if last == m - 1 else None), {"lev_prev": k.get(m - 1), "lev_12": k.get(m - 12)}
        if fam == "nfp":
            p = V.asof("PAYEMS", tau)
            if p is None or m in p.index:
                return None
            d = p.sort_index().diff()
            d = d[[i > 0 and (p.index[i] - p.index[i - 1]).n == 1 for i in range(len(p))]]
            ic0, ic1 = self.W.month_avg("ICSA", m, tau, 1000.0), self.W.month_avg("ICSA", m - 1, tau, 1000.0)
            tr = avg_prev(d, m, 3)
            return [tr, (ic0 - ic1) if ic0 is not None and ic1 is not None else None, self.adp(m, tau)], tr, {}
        if fam == "ur":
            u = V.asof("UNRATE", tau)
            if u is None or m in u.index or (m - 1) not in u.index:
                return None
            cc = _pct(self.W.month_avg("CCSA", m, tau), self.W.month_avg("CCSA", m - 1, tau))
            ic = _pct(self.W.month_avg("ICSA", m, tau), self.W.month_avg("ICSA", m - 1, tau))
            return [cc, ic], 0.0, {"lev_prev": float(u[m - 1])}
        raise KeyError(fam)


def _target(fam, first, m):
    """First print of the model's target for month m from its release vintage (m/m %, change in K, change in rate)."""
    if fam in ("cpi_mom", "cpi_yoy", "core_mom", "core_yoy"):
        return _pct(first.get(m), first.get(m - 1)) if (m - 1) in first.index else None
    if fam == "nfp":
        return first[m] - first[m - 1] if (m - 1) in first.index else None
    if fam == "ur":
        return first[m] - first[m - 1] if (m - 1) in first.index else None


def _published(fam, yhat, extra):
    """Model forecast in the unit the market settles on."""
    if fam in ("cpi_yoy", "core_yoy"):
        lp, l12 = extra.get("lev_prev"), extra.get("lev_12")
        return None if lp is None or l12 is None else (lp * (1 + yhat / 100) / l12 - 1) * 100
    if fam == "ur":
        return extra["lev_prev"] + yhat
    return yhat


def _yoy_scale(fam, extra):
    """d(published)/d(model target): y/y moves about one for one with the month's m/m (index ratio)."""
    if fam in ("cpi_yoy", "core_yoy"):
        lp, l12 = extra.get("lev_prev"), extra.get("lev_12")
        return lp / l12 if lp is not None and l12 else float("nan")
    return 1.0


def pit_forecasts(I, fam, h_hours, since="2009-01"):
    """One row per release of fam's series since `since`: decision time, forecast in published units, its spread,
    and the past out-of-sample errors (all from data known at the decision). Rows before 60 training releases
    or 24 OOS errors have no forecast."""
    sid = FAM_SID[fam]
    rel = [(m, tk, s) for m, tk, s in I.V.releases(sid) if m >= pd.Period(since, "M")]
    rows, out = [], []
    for m, tk, first in rel:
        rel_t = pd.Timestamp(tk.normalize()) + pd.Timedelta(hours=12, minutes=30)  # 08:30 New York, conservative
        tau = rel_t - pd.Timedelta(hours=h_hours)
        ft = I.features(fam, m, tau)
        y = _target(fam, first, m)
        skip = SKIP[0] <= m <= SKIP[1]
        rec = {"m": m, "release": rel_t, "tau": tau, "y": y}
        if ft is not None:
            x, nv, extra = ft
            ok = all(v is not None and np.isfinite(v) for v in x)
            if ok and len(rows) >= 60 and len(out_err := [r["err"] for r in out if r.get("err") is not None]) >= 24:
                X = np.array([[1.0] + r["x"] for r in rows])
                Y = np.array([r["y"] for r in rows])
                b = np.linalg.lstsq(X, Y, rcond=None)[0]
                f = float(np.dot([1.0] + x, b))
                e = np.array(out_err)
                sc = _yoy_scale(fam, extra)
                pub = _published(fam, f, extra)
                rec.update({"f": pub if pub is not None and np.isfinite(sc) else float("nan"), "f_model": f, "se": float(np.sqrt(np.mean(e ** 2))) * sc,
                            "errs": e * sc, "naive": nv, "n_train": len(rows)})
                if y is not None:
                    rec["err"] = y - f
            elif ok and len(rows) >= 60 and y is not None:  # warm-up of the OOS error record
                X = np.array([[1.0] + r["x"] for r in rows])
                b = np.linalg.lstsq(X, np.array([r["y"] for r in rows]), rcond=None)[0]
                rec["err"] = y - float(np.dot([1.0] + x, b))
            if ok and y is not None and np.isfinite(y) and not skip:
                rows.append({"x": list(x), "y": y})
        if skip:
            rec.pop("err", None)
        out.append(rec)
    return pd.DataFrame(out)


# ------------------------------------------------------------------ Polymarket buckets
_NUM = r"[-−–]?\d+(?:\.\d+)?"


def _num(s):
    return float(s.replace("−", "-").replace("–", "-"))


def bucket(fam, g, q):
    """(lo, hi) of a market on the published scale, both inclusive (None = open end). NFP is in thousands."""
    g = (g or "").strip()
    q = q or ""
    if fam != "nfp":
        if not g:  # early single markets: «US inflation >0.2% …», «Annual inflation above 2.5% / under 3% …», «Unemployment rate over 4.2% …»
            mm = re.search(r"(>|above|over|under)\s*(" + _NUM + r")%", q)
            if not mm:
                return None
            v = _num(mm.group(2))
            return (round(v + 0.1, 1), None) if mm.group(1) in (">", "above", "over") else (None, round(v - 0.1, 1))
        mm = re.fullmatch(r"(≤|≥)?\s*(" + _NUM + r")%\s*(\+|or more|or less)?", g)
        if not mm:
            return None
        v = _num(mm.group(2))
        if mm.group(1) == "≤" or mm.group(3) == "or less":
            return (None, v)
        if mm.group(1) == "≥" or mm.group(3) in ("+", "or more"):
            return (v, None)
        return (v, v)
    t = g.lower().replace("−", "-").replace("–", "-").replace(" to ", "-").replace(" ", "")
    if not t:
        return None
    if re.fullmatch(r"<0k?", t):
        return (None, -1.0)
    if mm := re.fullmatch(r"<(-?\d+)k?", t):
        return (None, _num(mm.group(1)) - 1)
    if mm := re.fullmatch(r">(-?\d+)k?", t):
        return (_num(mm.group(1)) + 1, None)
    if mm := re.fullmatch(r"(-?\d+)k?\+", t):
        return (_num(mm.group(1)), None)
    if mm := re.fullmatch(r"(-?\d+)k?-(-?\d+)k?", t):
        a, b = _num(mm.group(1)), _num(mm.group(2))
        return (min(a, b), max(a, b) - 1)  # «100-150k»: 100k up to but not including 150k (the next bucket starts there)
    return None


def prob(fam, lo, hi, f, se, errs=None):
    """P(published value in [lo, hi]) under N(f, se) or the empirical error distribution."""
    half = 0.05 if STEP[fam] else 0.5
    a = -math.inf if lo is None else lo - half
    b = math.inf if hi is None else hi + half
    if errs is not None:
        draws = f + np.asarray(errs)
        p = float(((draws >= a) & (draws < b)).mean())
        n = len(draws)
        return (p * n + 0.5 * (1 / 7)) / (n + 0.5)  # light shrink so a bucket never gets exactly 0 or 1
    return float(st.norm.cdf(b, f, se) - st.norm.cdf(a, f, se))


def month_of(fam, title, q, end):
    """Reference month of a market from its title/question and its end date."""
    txt = f"{title} {q}".lower()
    names = [w for w in re.findall(r"[a-z]+", txt) if w in MON]
    if not names:
        return None
    endp = pd.Timestamp(end).tz_localize(None).to_period("M") if pd.Timestamp(end).tzinfo else pd.Timestamp(end).to_period("M")
    if re.search(r"from \w+ to \w+", txt):  # early «US inflation >x% from Feb to March 2024?»: titles are not reliable,
        return endp - 1                     # the market settles on the CPI released in its end month
    mo = MON[names[0]]
    yr = re.search(r"\b(20\d\d)\b", txt)
    if yr:
        return pd.Period(f"{yr.group(1)}-{mo:02d}", "M")
    for back in range(0, 4):
        p = endp - back
        if p.month == mo and back >= 1:
            return p
    return None


def markets():
    mk = _hist("pm_macro_markets")
    px = _hist("pm_macro_prices")
    mk = mk[mk.yes_won.isin([0.0, 1.0])].copy()
    mk["bucket"] = [bucket(f, g, q) for f, g, q in zip(mk.fam, mk.g, mk.q)]
    mk["m"] = [month_of(f, t, q, e) for f, t, q, e in zip(mk.fam, mk.title, mk.q, mk.end)]
    return mk, {t: g.sort_values("tk") for t, g in px.groupby("token")}


def price_at(pxg, tau, max_age_h=72):
    """Last hourly price whose bucket ended at or before tau (None if none within max_age_h)."""
    if pxg is None:
        return None
    g = pxg[pxg.tk <= tau]
    if not len(g) or (tau - g.tk.iloc[-1]) > pd.Timedelta(hours=max_age_h):
        return None
    return float(g.p.iloc[-1])


# ------------------------------------------------------------------ the bet
def shifted(fc, k):
    """Placebo: every release gets the forecast (f, se, errors) of the release k places later, circularly."""
    fc = fc.copy()
    ok = fc.f.notna().to_numpy()
    idx = np.flatnonzero(ok)
    for c in ("f", "se", "errs"):
        v = fc[c].to_numpy(dtype=object).copy()
        v[idx] = np.roll(v[idx], k)
        fc[c] = v
    fc["f"] = fc.f.astype(float)
    fc["se"] = fc.se.astype(float)
    return fc


def run(cfg, I=None, fc_cache=None, mk=None, pxs=None, bank0=200.0, cost=0.02, kelly=0.25, cap_mkt=0.05, cap_rel=0.15):
    """Simulate one configuration. Returns (per-release-day returns on the bankroll, bet log, calibration rows)."""
    h, edge, dist = cfg["h"], cfg["edge"], cfg["dist"]
    bets, cal = [], []
    for fam in FAM_SID:
        fc = fc_cache[(fam, h)]
        fc = fc[fc.f.notna()] if "f" in fc else fc.iloc[0:0]
        by_m = {r.m: r for r in fc.itertuples()}
        for r in mk[mk.fam == fam].itertuples():
            if r.bucket is None or r.m is None or r.m not in by_m:
                continue
            F = by_m[r.m]
            p = price_at(pxs.get(r.token), F.tau)
            if p is None:
                continue
            lo, hi = r.bucket
            q = prob(fam, lo, hi, F.f, F.se, F.errs if dist == "empirical" else None)
            cal.append({"fam": fam, "m": str(r.m), "token": r.token, "q": q, "p": p, "y": r.yes_won, "day": F.release.normalize()})
            if q - p > edge and p + cost < 1:
                side, c, win_p = "yes", p + cost, q
            elif p - q > edge and (1 - p) + cost < 1:
                side, c, win_p = "no", (1 - p) + cost, 1 - q
            else:
                continue
            k = max(0.0, (win_p - c) / (1 - c)) * kelly  # Kelly fraction for a binary claim bought at c
            won = (r.yes_won == 1.0) if side == "yes" else (r.yes_won == 0.0)
            bets.append({"day": F.release.normalize(), "fam": fam, "m": str(r.m), "q_text": r.q, "side": side, "price": c,
                         "q": q, "p_mkt": p, "frac": min(k, cap_mkt), "won": won, "tau": F.tau})
    bets = pd.DataFrame(bets)
    cal = pd.DataFrame(cal)
    days = sorted(set(cal.day)) if len(cal) else []
    bank, eq, ret = bank0, [], []
    log = []
    for d in days:
        b = bets[bets.day == d] if len(bets) else bets
        fr = b.frac.to_numpy() if len(b) else np.array([])
        if fr.sum() > cap_rel:
            fr = fr * cap_rel / fr.sum()
        stake = fr * bank
        pnl = float(sum(s * ((1 / c - 1) if w else -1) for s, c, w in zip(stake, b.price, b.won))) if len(b) else 0.0
        ret.append(pnl / bank)
        for (i, row), s in zip(b.iterrows(), stake):
            log.append({**row.to_dict(), "stake": round(s, 2), "pnl": round(s * ((1 / row.price - 1) if row.won else -1), 2), "bank_before": round(bank, 2)})
        bank += pnl
        eq.append(bank)
    r = pd.Series(ret, index=pd.DatetimeIndex(days), dtype=float)
    return r, pd.DataFrame(log), cal, pd.Series(eq, index=pd.DatetimeIndex(days), dtype=float)


CONFIGS = [{"h": h, "edge": e, "dist": d} for h in (24, 72) for e in (0.05, 0.10) for d in ("normal", "empirical")]


def cfg_name(c):
    return f"h{c['h']}_edge{c['edge']:.2f}_{c['dist']}"


def prepare():
    I = Inputs()
    fc = {(fam, h): pit_forecasts(I, fam, h) for fam in FAM_SID for h in sorted({c["h"] for c in CONFIGS})}
    mk, pxs = markets()
    return I, fc, mk, pxs


# ------------------------------------------------------------------ H11-H14: one panel, several rules
def panel(fc, mk, pxs, I, h=24):
    """Every resolved bucket market with its price at the decision (release - h), Sokovia's probabilities (all past
    errors, and the last 24 only) and the index levels known then. One row per market."""
    rows = []
    for fam in FAM_SID:
        f = fc[(fam, h)]
        by_m = {r.m: r for r in f[f.f.notna()].itertuples()}
        rel = {r.m: r for r in f.itertuples()}
        for r in mk[mk.fam == fam].itertuples():
            if r.bucket is None or r.m is None or r.m not in rel:
                continue
            R = rel[r.m]
            p = price_at(pxs.get(r.token), R.tau)
            if p is None:
                continue
            lo, hi = r.bucket
            F = by_m.get(r.m)
            q = q24 = np.nan
            if F is not None:
                q = prob(fam, lo, hi, F.f, F.se)
                e = np.asarray(F.errs)[-24:]
                q24 = prob(fam, lo, hi, F.f, float(np.sqrt(np.mean(e ** 2))))
            lev = {}
            if fam in ("cpi_mom", "cpi_yoy", "core_mom", "core_yoy"):
                s = I.V.asof("CPIAUCSL" if fam.startswith("cpi") else "CPILFESL", R.tau)
                lev = {"lev_prev": s.get(r.m - 1) if s is not None else None, "lev_12": s.get(r.m - 12) if s is not None else None}
            rows.append({"fam": fam, "m": r.m, "event": r.event, "token": r.token, "lo": lo, "hi": hi, "p": p, "q": q, "q24": q24,
                         "y": r.yes_won, "day": R.release.normalize(), "tau": R.tau, **lev})
    return pd.DataFrame(rows)


def simulate(bets, days, bank0=200.0, cap_rel=0.15):
    """bets: day, price (paid per share), frac (of bankroll), won. Compounding bankroll by release day."""
    bank, ret, eq, log = bank0, [], [], []
    for d in days:
        b = bets[bets.day == d] if len(bets) else bets
        fr = b.frac.to_numpy(float) if len(b) else np.array([])
        if fr.sum() > cap_rel:
            fr = fr * cap_rel / fr.sum()
        st_ = fr * bank
        pnl = [s * ((1 / c - 1) if w else -1) for s, c, w in zip(st_, b.price, b.won)] if len(b) else []
        for (_, row), s, x in zip(b.iterrows(), st_, pnl):
            log.append({**row.to_dict(), "stake": round(s, 2), "pnl": round(x, 2), "bank_before": round(bank, 2)})
        ret.append(sum(pnl) / bank)
        bank += sum(pnl)
        eq.append(bank)
    idx = pd.DatetimeIndex(days)
    return pd.Series(ret, index=idx), pd.DataFrame(log), pd.Series(eq, index=idx)


def _bet(row, side, frac, cost):
    c = (row.p if side == "yes" else 1 - row.p) + cost
    won = (row.y == 1.0) if side == "yes" else (row.y == 0.0)
    return {"day": row.day, "fam": row.fam, "m": str(row.m), "event": row.event, "side": side, "price": c, "frac": frac, "won": won, "p_mkt": row.p}


def _logit(x):
    x = np.clip(x, 1e-3, 1 - 1e-3)
    return np.log(x / (1 - x))


def rule_blend(P_, edge, pool, cost=0.02, kelly=0.25, cap=0.05, min_days=10):
    """H11: pool of recalibrated Sokovia (q24) and the price; weight from earlier release days only."""
    P_ = P_[P_.q24.notna()].copy()
    days = sorted(P_.day.unique())
    grid = np.linspace(0, 1, 21)
    out, ws = [], {}
    for d in days:
        past = P_[P_.day < d]
        w = 0.0
        if past.day.nunique() >= min_days:
            ll = []
            for g in grid:
                b = g * past.q24 + (1 - g) * past.p if pool == "linear" else 1 / (1 + np.exp(-(g * _logit(past.q24) + (1 - g) * _logit(past.p))))
                b = b.clip(1e-3, 1 - 1e-3)
                ll.append(-(past.y * np.log(b) + (1 - past.y) * np.log(1 - b)).mean())
            w = float(grid[int(np.argmin(ll))])
        ws[d] = w
        for r in P_[P_.day == d].itertuples():
            qb = w * r.q24 + (1 - w) * r.p if pool == "linear" else float(1 / (1 + np.exp(-(w * _logit(r.q24) + (1 - w) * _logit(r.p)))))
            for side, qs, ps in (("yes", qb, r.p), ("no", 1 - qb, 1 - r.p)):
                c = ps + cost
                if qs - ps > edge and c < 1:
                    out.append(_bet(r, side, min(cap, kelly * max(0.0, (qs - c) / (1 - c))), cost))
    return pd.DataFrame(out), ws


def _mom_dist(g):
    """Market m/m distribution: list of (a, b, mass) on the unrounded scale from a set of bucket prices."""
    g = g.sort_values("lo", na_position="first")
    s = g.p.sum()
    out = []
    for r in g.itertuples():
        a = (r.hi - 0.25) if r.lo is None or (isinstance(r.lo, float) and np.isnan(r.lo)) else r.lo - 0.05
        b = (r.lo + 0.25) if r.hi is None or (isinstance(r.hi, float) and np.isnan(r.hi)) else r.hi + 0.05
        out.append((a, b, r.p / s))
    return out


def _mass(dist, a, b):
    return sum(m * max(0.0, min(b, y) - max(a, x)) / (y - x) for x, y, m in dist if y > x)


def rule_mom_yoy(P_, edge, leg, cost=0.02, frac=0.02):
    """H12: price each y/y bucket from the m/m market (leg yoy) or each m/m bucket from the y/y market (leg mom)."""
    out = []
    for base in ("cpi", "core"):
        A, B = P_[P_.fam == f"{base}_mom"], P_[P_.fam == f"{base}_yoy"]
        for m in sorted(set(A.m) & set(B.m)):
            a, b = A[A.m == m], B[B.m == m]
            lp, l12 = b.lev_prev.iloc[0], b.lev_12.iloc[0]
            if lp is None or l12 is None or (isinstance(lp, float) and np.isnan(lp)) or a.day.iloc[0] != b.day.iloc[0]:
                continue
            to_y = lambda x: (lp * (1 + x / 100) / l12 - 1) * 100
            to_m = lambda y: ((1 + y / 100) * l12 / lp - 1) * 100
            src, dst, fwd = (a, b, to_y) if leg == "yoy" else (b, a, to_m)
            dist = [(fwd(x), fwd(y), w) for x, y, w in _mom_dist(src)]
            for r in dst.itertuples():
                lo = -np.inf if r.lo is None or (isinstance(r.lo, float) and np.isnan(r.lo)) else r.lo - 0.05
                hi = np.inf if r.hi is None or (isinstance(r.hi, float) and np.isnan(r.hi)) else r.hi + 0.05
                q = _mass(dist, lo, hi)
                if q - r.p > edge and r.p + cost < 1:
                    out.append(_bet(r, "yes", frac, cost))
                elif r.p - q > edge and 1 - r.p + cost < 1:
                    out.append(_bet(r, "no", frac, cost))
    return pd.DataFrame(out)


def rule_overround(P_, cost, n_listed, frac=0.10):
    """H13: buy the whole set of Yes (sum < 1 - n·cost) or of No (sum > 1 + n·cost). One synthetic bet per event.
    n_listed: markets per event in the catalogue; only events with every bucket priced at the decision count."""
    out = []
    for ev, g in P_.groupby("event"):
        if len(g) < 3 or len(g) != n_listed.get(ev, -1) or g.y.sum() != 1:  # complete sets only
            continue
        n, S = len(g), g.p.sum()
        if S + n * cost < 1:      # pay S + n·cost, receive 1
            c = S + n * cost
            out.append({"day": g.day.iloc[0], "fam": g.fam.iloc[0], "m": str(g.m.iloc[0]), "event": ev, "side": "all_yes", "price": c, "frac": frac, "won": True, "p_mkt": S})
        elif (n - S) + n * cost < n - 1:  # pay n - S + n·cost, receive n - 1
            c = ((n - S) + n * cost) / (n - 1)
            out.append({"day": g.day.iloc[0], "fam": g.fam.iloc[0], "m": str(g.m.iloc[0]), "event": ev, "side": "all_no", "price": c, "frac": frac, "won": True, "p_mkt": S})
    return pd.DataFrame(out)


def rule_longshot(P_, thr, cost=0.02, frac=0.02):
    """H14: buy No on every bucket priced below thr."""
    return pd.DataFrame([_bet(r, "no", frac, cost) for r in P_.itertuples() if r.p < thr and 1 - r.p + cost < 1])


# ------------------------------------------------------------------ H15: FOMC decisions, fed funds futures vs Polymarket
FOMC = [pd.Timestamp(d, tz="UTC") for d in (  # decision days, published by the Fed a year ahead
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18", "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17", "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09")]


def fed_panel(min_post_days=8):
    """One row per Polymarket Fed bucket: futures-implied probability (q), Polymarket price (p) at 12:00 UTC on decision
    day, outcome. Meetings with fewer than min_post_days left in the month are dropped (the front contract can't see them)."""
    mk, px = _hist("pm_fed_markets"), _hist("pm_fed_prices")
    zq, w = _hist("zq_daily").sort_values("tk"), _hist("fred_weekly")
    dff = w[w.sid == "DFF"].sort_values("tk")
    pxs = {t: g.sort_values("tk") for t, g in px.groupby("token")}
    rows = []
    for ev, g in mk.groupby("event"):
        end = pd.Timestamp(g.end.max())
        day = min(FOMC, key=lambda d: abs((d - end).total_seconds()))
        if abs((day - end).days) > 3:
            continue
        tau = day + pd.Timedelta(hours=12)
        N = day.days_in_month
        d = day.day  # the new rate is effective the day after the decision
        if N - d < min_post_days:
            continue
        z = zq[zq.tk <= tau]
        r = dff[dff.tk <= tau]
        if not len(z) or not len(r) or z.ts.iloc[-1].month != day.month:
            continue
        F, r0 = 100 - float(z.c.iloc[-1]), float(r.v.iloc[-1])
        r1 = (F - d / N * r0) / (1 - d / N)
        k = (r1 - r0) / 0.25  # expected change in 25 bp steps
        lo = math.floor(k)
        prob_step = {lo: 1 - (k - lo), lo + 1: k - lo}
        for m in g.itertuples():
            p = price_at(pxs.get(m.token), tau, max_age_h=24)
            if p is None or m.yes_won not in (0.0, 1.0):
                continue
            if abs(m.step) == 2:  # «50+ bp» buckets collect everything at or beyond two steps
                q = sum(v for s_, v in prob_step.items() if (s_ >= 2 if m.step > 0 else s_ <= -2))
            else:
                q = prob_step.get(m.step, 0.0)
            rows.append({"event": ev, "day": day, "g": m.g, "q": min(max(q, 0.005), 0.995), "p": p, "y": m.yes_won,
                         "implied_bp": round((r1 - r0) * 100, 1), "fam": "fed", "m": str(day.date())})
    return pd.DataFrame(rows)


def rule_fed(F_, edge, cost=0.01, kelly=0.25, cap=0.05):
    out = []
    for r in F_.itertuples():
        for side, qs, ps in (("yes", r.q, r.p), ("no", 1 - r.q, 1 - r.p)):
            c = ps + cost
            if qs - ps > edge and c < 1:
                won = (r.y == 1.0) if side == "yes" else (r.y == 0.0)
                out.append({"day": r.day, "fam": "fed", "m": r.m, "event": r.event, "side": side, "price": c,
                            "frac": min(cap, kelly * max(0.0, (qs - c) / (1 - c))), "won": won, "p_mkt": r.p, "g": r.g})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ H16: favourites on markets never used before
def other_panel(max_close_lag_days=3):
    """Every H16 bucket at 12:00 UTC the day before its end date. Markets that closed more than max_close_lag_days after
    their end date are dropped: their end date may not be the day the outcome became known."""
    mk, px = _hist("pm_other_markets"), _hist("pm_other_prices")
    pxs = {t: g.sort_values("tk") for t, g in px.groupby("token")}
    rows = []
    for m in mk.itertuples():
        if m.yes_won not in (0.0, 1.0) or not m.end or pd.isna(pd.Timestamp(m.end)):
            continue
        end = pd.Timestamp(m.end)
        end = end.tz_convert("UTC") if end.tzinfo else end.tz_localize("UTC")
        if m.closed and not pd.isna(pd.Timestamp(str(m.closed).replace(" ", "T").replace("+00", "+00:00"))):
            cl = pd.Timestamp(str(m.closed).replace(" ", "T").replace("+00", "+00:00"))
            cl = cl.tz_convert("UTC") if cl.tzinfo else cl.tz_localize("UTC")
            if cl - end > pd.Timedelta(days=max_close_lag_days) or cl < end - pd.Timedelta(days=2):
                continue
            first = min(end, cl)
        else:
            first = end
        tau = first.normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=12)
        p = price_at(pxs.get(m.token), tau, max_age_h=24)
        if p is None:
            continue
        rows.append({"series": m.series, "event": m.event, "token": m.token, "q_text": m.q, "p": p, "y": m.yes_won,
                     "day": tau.normalize(), "fam": m.series, "m": str(tau.date())})
    return pd.DataFrame(rows)


def rule_favourite(O_, lo, hi=0.97, cost=0.02, frac=0.03):
    out = []
    for r in O_.itertuples():
        if lo <= r.p <= hi and r.p + cost < 1:
            out.append({"day": r.day, "fam": r.series, "m": r.m, "event": r.event, "side": "yes", "price": r.p + cost,
                        "frac": frac, "won": r.y == 1.0, "p_mkt": r.p})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ H17: trade the price, not the outcome
def move_panel():
    """One row per token and 12-hour bucket: price, the moves over the last 1 and 2 buckets, the next bucket's price,
    and whether the next bucket closes at least 24 h before the market's end date. Consecutive buckets only."""
    tabs = []
    for mname, pname in (("pm_macro_markets", "pm_macro_prices"), ("pm_fed_markets", "pm_fed_prices"), ("pm_other_markets", "pm_other_prices")):
        mk, px = _hist(mname), _hist(pname)
        end = {}
        for r in mk.itertuples():
            e = pd.Timestamp(r.end) if r.end else pd.NaT
            if pd.isna(e):
                continue
            end[r.token] = e.tz_convert("UTC") if e.tzinfo else e.tz_localize("UTC")
        px = px[px.token.isin(end)].sort_values(["token", "ts"]).copy()
        px["end"] = px.token.map(end)
        tabs.append(px)
    px = pd.concat(tabs)
    g = px.groupby("token")
    step = pd.Timedelta(hours=12)
    px["p1"] = g.p.shift(1)
    px["p2"] = g.p.shift(2)
    px["pn"] = g.p.shift(-1)
    ok1 = (px.ts - g.ts.shift(1)) == step
    ok2 = ok1 & ((g.ts.shift(1) - g.ts.shift(2)) == step)
    okn = (g.ts.shift(-1) - px.ts) == step
    px["d1"] = (px.p - px.p1).where(ok1)
    px["d2"] = (px.p - px.p2).where(ok2)
    px["pn"] = px.pn.where(okn)
    px["T"] = px.tk  # decision time: this bucket's price has just become final
    px["clean"] = (px["T"] + step) <= (px.end - pd.Timedelta(hours=24))  # the trade is closed a day before the end date
    return px[["token", "T", "p", "d1", "d2", "pn", "clean"]]


def rule_moves(M_, direction, k, thr, cost=0.02, gross=0.20):
    """Per decision time: mean return of the trades opened then, times the gross exposure. Returns a Series by T."""
    d = M_[M_.clean & M_.pn.notna() & M_.p.between(0.05, 0.95)]
    mv = d[f"d{k}"]
    d = d[mv.abs() > thr].copy()
    sgn = np.sign(d[f"d{k}"]) * (1 if direction == "momentum" else -1)
    long_yes = sgn > 0
    entry = np.where(long_yes, d.p, 1 - d.p)
    exitp = np.where(long_yes, d.pn, 1 - d.pn)
    d["ret"] = (exitp - entry - cost) / entry
    return d.groupby("T").ret.mean() * gross, d
