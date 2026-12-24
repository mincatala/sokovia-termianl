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
