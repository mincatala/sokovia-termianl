"""Module 6 · two paper books validated on WTI 5m 2012-2026 (thread «Validar l'estratègia del petroli WTI», 1 Jan 2027).
Paper only: simulated fills at Hyperliquid's live mid, no key, no orders. Not investment advice.

DRIFT · short intraday drift, band ×1.5 with the $10-strike filter, vol sizing (mode "oil-drift")
  open     open of the 09:00 ET 5m bar of xyz:CL
  band     1.5 × mean |move from the open| at the same time of day over the previous 20 sessions (at least 15)
  signal   first finished 5m bar 09:25-13:50 ET whose close is below open × (1 − band), the day did not gap up
           (09:00 open ≤ previous session's 14:25 bar close)
  filter   no entry if a multiple of $10 lies less than 1.5 % below the price (pinning / take-profit support)
  weight   2× if a multiple of $10 lies less than 1.5 % above (just broke a round number: stop cascade, Osler 2003)
           × vol sizing = median band of past signals ÷ today's band, clipped 0.33-3 (1 until 10 past signals)
  size     0.5 × book equity × weight in notional, at most 2× equity
  exit     14:30 ET (close of the 14:25 bar), no stop
  backtest (Kaggle 5m, 2.4 bp round trip) Sharpe 1.16 (2012-19 1.29 / 2020-26 1.06), 44 trades a year. It failed the DSR over
           every trial of that night: this book is the forward test. Stop rule: after 60 trades, Sharpe < 0.3 or mean ≤ 0 → discard.

SPREAD · Brent-WTI reversion (mode "oil-spread")
  signal   z = (log(BZ/CL) − its 20-day mean) ÷ its 20-day sd on Yahoo CL=F / BZ=F settlement-time prices, checked at 14:31 ET
  entry    |z| > 2 → against the spread: z > 2 short xyz:BRENTOIL + long xyz:CL (z < −2 the opposite), 1× equity per leg
  exit     |z| < 0.5 or after 5 sessions, at 14:31 ET; never open when a roll day (CL last trading day −3…+1, last 3 business
           days of the month for Brent) falls in the next 5 sessions
  backtest (Yahoo daily 2008-2026, 2.4 bp per leg) 76 trades, +42 bp net, 71 % hit, placebo p 0.003, 4 trades a year.

Both books manage their own exits and funding (05's tick skips them: see SELF_MANAGED there)."""
import datetime as dt
import math

import numpy as np
import pandas as pd
import requests

from oq_common import connect, et_offset, et_to_utc, journal, log, now_utc, ny_now, run, session_day, trading_day, update_state

L = log("06_oil_books")
DRIFT, SPREAD = "oil-drift", "oil-spread"
ACCOUNT_USDC = 200.0
MAX_LEVERAGE = 2.0
FEE = 0.00012          # per side: xyz:CL taker 0.009 % (growth mode) + ~0.3 bp half spread, fills are at the mid
CL, BZ = "xyz:CL", "xyz:BRENTOIL"
SLOTS = list(range(9 * 60 + 30, 14 * 60, 5))   # decision minutes 09:30…13:55 ET (close of the bar before)
RULES = {DRIFT: {"band": 1.5, "look": 20, "min_look": 15, "filter10_pct": 1.5, "c1_weight": 2, "vol_clip": [0.33, 3],
                 "notional": 0.5, "exit": "14:30 ET", "fee_side": FEE},
         SPREAD: {"z_in": 2.0, "z_out": 0.5, "look": 20, "max_days": 5, "leg_notional": 1.0, "check": "14:31 ET", "fee_side": FEE}}
PAST_SIGNALS_MIN = 10

SCHEMA = """
CREATE TABLE IF NOT EXISTS oil_drift_prof (day DATE, slot INTEGER, mv DOUBLE, src VARCHAR, PRIMARY KEY (day, slot));
CREATE TABLE IF NOT EXISTS oil_books (id VARCHAR PRIMARY KEY, mode VARCHAR, leg VARCHAR, coin VARCHAR, day DATE, side VARCHAR,
    size_bbl DOUBLE, entry_t TIMESTAMP, entry DOUBLE, exit_t TIMESTAMP, exit DOUBLE, reason VARCHAR, pnl_usd DOUBLE,
    fees_usd DOUBLE, funding_usd DOUBLE, tags VARCHAR);
"""
C1425 = 14 * 60 + 30     # slot key that stores the 14:25 bar close (relative to the open) for the next day's gap


def init(con):
    for s in SCHEMA.strip().split(";"):
        if s.strip():
            con.execute(s)


# ------------------------------------------------------------------ calendar helpers
def _bd(d, n):
    return (pd.Timestamp(d) + pd.offsets.BDay(n)).date()


def cl_ltd(y, m):
    """NYMEX CL last trading day: 3 business days before the 25th (4 if the 25th is not a business day)."""
    d25 = pd.Timestamp(y, m, 25)
    return (d25 - pd.offsets.BDay(3 if d25.weekday() < 5 else 4)).date()


def lo_expiry(y, m):
    return _bd(cl_ltd(y, m), -3)


def roll_day(d):
    d = pd.Timestamp(d)
    for y, m in ((d.year, d.month), ((d + pd.offsets.MonthBegin(1)).year, (d + pd.offsets.MonthBegin(1)).month)):
        ltd = pd.Timestamp(cl_ltd(y, m))
        if ltd - pd.offsets.BDay(3) <= d <= ltd + pd.offsets.BDay(1):
            return True
    return d >= pd.Timestamp(d + pd.offsets.BMonthEnd(0)) - pd.offsets.BDay(2)


def dte(d):
    d = pd.Timestamp(d)
    for k in range(3):
        m = d + pd.DateOffset(months=k)
        e = pd.Timestamp(lo_expiry(m.year, m.month))
        if e >= d:
            return len(pd.bdate_range(d, e)) - 1
    return None


# ------------------------------------------------------------------ data
def _yahoo(sym, interval, days):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", headers={"User-Agent": "Mozilla/5.0"}, timeout=20,
                     params={"period1": int(now_utc().timestamp()) - days * 86400, "period2": int(now_utc().timestamp()) + 86400, "interval": interval})
    r.raise_for_status()
    j = r.json()["chart"]["result"][0]
    q = j["indicators"]["quote"][0]
    idx = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    return pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=idx).dropna()


def _moves(bars):
    """{slot: close/open09 − 1} for one session from 5m bars indexed by their start in ET (naive)."""
    if bars.empty:
        return {}
    o9 = bars[bars.index.strftime("%H:%M") == "09:00"]
    if o9.empty:
        return {}
    o = float(o9.open.iloc[0])
    out = {}
    by = {t.hour * 60 + t.minute: float(c) for t, c in zip(bars.index, bars.close)}
    for s in SLOTS + [C1425]:
        c = by.get(s - 5)
        if c is not None:
            out[s] = c / o - 1
    out[0] = o          # slot 0 keeps the 09:00 open price itself
    return out


def _store(con, day, mv, src):
    for s, v in mv.items():
        run(con, "insert or replace into oil_drift_prof values (?,?,?,?)", [str(day), int(s), float(v), src])


def hl_session(con, day):
    t0, t1 = et_to_utc(day, (9, 0)), et_to_utc(day, (14, 30))
    d = con.execute("select t, open, high, low, close from hl_candles where coin=? and interval='5m' and t >= ? and t < ? order by t",
                    [CL, t0, t1]).df()
    if d.empty:
        return d
    d = d[d.t + pd.Timedelta(minutes=5) <= pd.Timestamp(now_utc().replace(tzinfo=None))]
    off = dt.timedelta(hours=et_offset(t0))
    d.index = pd.DatetimeIndex(d.t) + off      # UTC → naive ET (the offset of that session; DST changes at 02:00)
    return d


def bootstrap(con):
    """Fill the drift profile: past sessions from Hyperliquid 5m in the database, the rest from Yahoo CL=F 5m (60 days)."""
    init(con)
    have = {r[0] for r in run(con, "select distinct day from oil_drift_prof")}
    days = [d.date() for d in pd.bdate_range(session_day() - dt.timedelta(days=60), session_day() - dt.timedelta(days=1)) if trading_day(d.date())]
    todo = [d for d in days if d not in have]
    for d in list(todo):
        mv = _moves(hl_session(con, d))
        if len(mv) > 40:
            _store(con, d, mv, "hl")
            todo.remove(d)
    if todo:
        try:
            y = _yahoo("CL=F", "5m", 59)
            for d in todo:
                mv = _moves(y[y.index.normalize() == pd.Timestamp(d)])
                if len(mv) > 40:
                    _store(con, d, mv, "yahoo")
        except Exception as e:
            L.warning("drift bootstrap from Yahoo: %s", e)


def profile(con, day):
    p = con.execute("select day, slot, mv from oil_drift_prof where day < ? and slot between ? and ? order by day",
                    [str(day), SLOTS[0], SLOTS[-1]]).df()
    if p.empty:
        return None, 0
    w = p.pivot(index="day", columns="slot", values="mv").tail(RULES[DRIFT]["look"])
    return w.abs().mean() * RULES[DRIFT]["band"], len(w)


# ------------------------------------------------------------------ book plumbing
def equity(con, mode):
    r = run(con, "select coalesce(sum(pnl_usd - fees_usd + funding_usd), 0) from oil_books where exit_t is not null and mode=?", [mode])
    return ACCOUNT_USDC + float(r[0][0])


def open_legs(con, mode):
    return con.execute("select * from oil_books where exit_t is null and mode=? order by entry_t", [mode]).df()


def _open(con, mode, leg, coin, side, size, px, tags, day):
    now = now_utc().replace(tzinfo=None)
    tid = f"{mode}-{leg}-{now:%Y%m%d%H%M}"
    run(con, "insert or ignore into oil_books values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [tid, mode, leg, coin, str(day), side, size, now, px, None, None, None, None, px * size * FEE, 0.0, tags])
    return tid


def _close(con, t, px, reason):
    sign = 1 if t.side == "LONG" else -1
    pnl = sign * (px - t.entry) * t.size_bbl
    fees = t.fees_usd + px * t.size_bbl * FEE
    run(con, "update oil_books set exit_t=?, exit=?, reason=?, pnl_usd=?, fees_usd=? where id=?",
        [now_utc().replace(tzinfo=None), px, reason, pnl, fees, t.id])
    return pnl - fees + t.funding_usd


def funding(con, fund, mids):
    """Hourly funding on every open leg of both books (positive rate: longs pay)."""
    if not fund or now_utc().minute != 0:
        return
    for mode in (DRIFT, SPREAD):
        for t in open_legs(con, mode).itertuples():
            r, px = fund.get(t.coin), mids.get(t.coin)
            if r is not None and px is not None:
                run(con, "update oil_books set funding_usd = funding_usd - ? where id=?", [(1 if t.side == "LONG" else -1) * r * px * t.size_bbl, t.id])


def _bbl(notional, px):
    return math.floor(notional / px * 1000) / 1000


# ------------------------------------------------------------------ DRIFT
_SEEN = {}


def past_signal_bands(con, day):
    """Band at the first signal of each stored past session (the vol-sizing reference)."""
    p = con.execute("select day, slot, mv from oil_drift_prof where day < ? order by day", [str(day)]).df()
    if p.empty:
        return []
    w = p.pivot(index="day", columns="slot", values="mv")
    sl = [s for s in SLOTS if s in w.columns]
    band = w[sl].abs().rolling(RULES[DRIFT]["look"], min_periods=RULES[DRIFT]["min_look"]).mean().shift() * RULES[DRIFT]["band"]
    gap = (w[0] / (w[0].shift() * (1 + w[C1425].shift())) - 1) if (0 in w and C1425 in w) else pd.Series(0, index=w.index)
    out = []
    for d in w.index:
        hit = (w.loc[d, sl] < -band.loc[d]) & (gap.get(d, 0) <= 0)
        if hit.any():
            out.append(float(band.loc[d, hit.idxmax()]))
    return out[-250:]


def tick_drift(con, mids):
    st = {"rules": RULES[DRIFT]}
    now = now_utc()
    n = ny_now(now)
    day = session_day(now)
    hm = n.hour * 60 + n.minute
    legs = open_legs(con, DRIFT)
    for t in legs.itertuples():     # exit 14:30 ET (or at once if the PC missed it)
        tday = pd.Timestamp(t.day).date()
        if (hm >= C1425 or tday < day) and mids.get(t.coin) is not None:
            net = _close(con, t, mids[t.coin], "14:30 ET" if tday == day else "late exit (PC was off at 14:30)")
            journal("exit", f"WTI [drift ×1.5] SHORT closed at {mids[t.coin]:.2f}: {net:+.2f} USDC after fees and funding. Paper.", model="wti", pnl=net)
    if hm >= C1425 and trading_day(day) and not _SEEN.get(("prof", day)):   # record today's moves for tomorrow's band and gap
        mv = _moves(hl_session(con, day))
        if len(mv) > 40:
            _store(con, day, mv, "hl")
            _SEEN[("prof", day)] = True
    if not trading_day(day) or not (SLOTS[0] <= hm < 14 * 60 + 5):
        st["why"] = "outside 09:30-14:00 ET"
        return summary(con, DRIFT, mids, st)
    if run(con, "select 1 from oil_books where mode=? and day=?", [DRIFT, str(day)]):
        st["why"] = "today's signal already taken"
        return summary(con, DRIFT, mids, st)
    band, nprof = profile(con, day)
    st["sessions_in_band"] = nprof
    if band is None or nprof < RULES[DRIFT]["min_look"]:
        st["why"] = f"band needs {RULES[DRIFT]['min_look']} past sessions, has {nprof}"
        return summary(con, DRIFT, mids, st)
    b = hl_session(con, day)
    mv = _moves(b)
    if 0 not in mv:
        st["why"] = "waiting for the 09:00 bar"
        return summary(con, DRIFT, mids, st)
    o9 = mv[0]
    prev = con.execute("select day, slot, mv from oil_drift_prof where day < ? and slot in (0, ?) order by day desc limit 2", [str(day), C1425]).df()
    pv = prev[prev.day == prev.day.max()].set_index("slot").mv if len(prev) else pd.Series(dtype=float)
    gap = float(o9 / (pv[0] * (1 + pv[C1425])) - 1) if (0 in pv and C1425 in pv) else None
    st.update(open09=o9, gap=gap)
    if gap is not None and gap > 0:
        st["why"] = f"gapped up {gap * 100:+.2f} %: no shorts today"
        return summary(con, DRIFT, mids, st)
    done = [s for s in SLOTS if s in mv and s <= hm]
    if not done:
        st["why"] = "waiting for 09:30"
        return summary(con, DRIFT, mids, st)
    s = done[-1]
    st.update(slot=f"{s // 60}:{s % 60:02d}", move=mv[s], band=float(band.get(s, np.nan)))
    if _SEEN.get(("bar", day)) == s:
        return summary(con, DRIFT, mids, st)
    _SEEN[("bar", day)] = s
    if not (mv[s] < -band.get(s, np.inf)):
        st["why"] = f"move {mv[s] * 100:+.2f} % vs band −{band.get(s, np.nan) * 100:.2f} %"
        return summary(con, DRIFT, mids, st)
    px = mids.get(CL)
    if px is None:
        st["why"] = "no mid"
        return summary(con, DRIFT, mids, st)
    below10 = (px - math.floor(px / 10) * 10) / px * 100
    above10 = (math.ceil(px / 10) * 10 - px) / px * 100
    tags = {"band_pct": round(float(band[s]) * 100, 3), "move_pct": round(float(mv[s]) * 100, 3), "dist10_below_pct": round(below10, 2),
            "dist10_above_pct": round(above10, 2), "dte_lo": dte(day), "gap_pct": None if gap is None else round(float(gap) * 100, 3)}
    if below10 < RULES[DRIFT]["filter10_pct"]:
        journal("skip", f"WTI [drift ×1.5] signal at {s // 60}:{s % 60:02d} skipped: ${math.floor(px / 10) * 10:.0f} is {below10:.2f} % below (pinning filter). Paper.", model="wti", **tags)
        run(con, "insert or ignore into oil_books values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [f"{DRIFT}-skip-{day}", DRIFT, "skip", CL, str(day), "NONE", 0.0, now.replace(tzinfo=None), px, now.replace(tzinfo=None), px,
             "filtered ($10 below)", 0.0, 0.0, 0.0, str(tags)])
        st["why"] = "signal filtered ($10 strike below)"
        return summary(con, DRIFT, mids, st)
    past = past_signal_bands(con, day)
    vt = float(np.clip(np.median(past) / band[s], *RULES[DRIFT]["vol_clip"])) if len(past) >= PAST_SIGNALS_MIN else 1.0
    w = (RULES[DRIFT]["c1_weight"] if above10 < RULES[DRIFT]["filter10_pct"] else 1) * vt
    eq = equity(con, DRIFT)
    size = _bbl(min(RULES[DRIFT]["notional"] * w, MAX_LEVERAGE) * eq, px)
    tags.update(weight=round(w, 3), vol_w=round(vt, 3), past_signals=len(past))
    if size <= 0:
        st["why"] = "size rounds to zero"
        return summary(con, DRIFT, mids, st)
    _open(con, DRIFT, "wti", CL, "SHORT", size, px, str(tags), day)
    journal("entry", f"WTI [drift ×1.5] SHORT {size:g} bbl at {px:.2f}: {mv[s] * 100:+.2f} % from the 09:00 open ({o9:.2f}) broke the band "
            f"−{band[s] * 100:.2f} % at {s // 60}:{s % 60:02d} · weight {w:.2f} (vol {vt:.2f}{', 2× just below a $10 level' if above10 < 1.5 else ''}) · out at 14:30 ET, no stop. Paper.",
            model="wti", **tags)
    st["why"] = "entered"
    return summary(con, DRIFT, mids, st)


# ------------------------------------------------------------------ SPREAD
def spread_z():
    cl, bz = _yahoo("CL=F", "1d", 60).close, _yahoo("BZ=F", "1d", 60).close
    cl.index, bz.index = cl.index.normalize(), bz.index.normalize()
    df = pd.concat([cl, bz], axis=1, keys=["cl", "bz"]).dropna()
    s = np.log(df.bz / df.cl)
    look = RULES[SPREAD]["look"]
    if len(s) < look + 1:
        return None, None, None
    mu, sd = s.iloc[-look - 1:-1].mean(), s.iloc[-look - 1:-1].std()
    return float((s.iloc[-1] - mu) / sd), s.index[-1].date(), float(s.iloc[-1])


def tick_spread(con, mids):
    st = {"rules": RULES[SPREAD]}
    now = now_utc()
    n = ny_now(now)
    day = session_day(now)
    hm = n.hour * 60 + n.minute
    if not trading_day(day) or hm < 14 * 60 + 31 or _SEEN.get(("spread", day)):
        st["why"] = "checks once a day at 14:31 ET"
        return summary(con, SPREAD, mids, st)
    z, zday, s = spread_z()
    _SEEN[("spread", day)] = True
    st.update(z=z, z_day=str(zday), spread=s)
    if z is None or zday != day:
        st["why"] = "no Yahoo price for today yet"
        _SEEN[("spread", day)] = False if hm < 15 * 60 + 30 else True    # retry until 15:30 ET
        return summary(con, SPREAD, mids, st)
    legs = open_legs(con, SPREAD)
    if len(legs):
        held = len([d for d in pd.bdate_range(pd.Timestamp(legs.day.iloc[0]).normalize(), pd.Timestamp(day)) if trading_day(d.date())]) - 1
        if abs(z) < RULES[SPREAD]["z_out"] or held >= RULES[SPREAD]["max_days"]:
            tot = sum(_close(con, t, mids[t.coin], "z back" if abs(z) < RULES[SPREAD]["z_out"] else f"{held} sessions") for t in legs.itertuples() if mids.get(t.coin))
            journal("exit", f"BRENT-WTI [spread] closed at z {z:+.2f} after {held} session(s): {tot:+.2f} USDC after fees and funding. Paper.", model="spread", pnl=tot)
            st["why"] = "closed"
        else:
            st["why"] = f"holding, z {z:+.2f}, {held} session(s)"
        return summary(con, SPREAD, mids, st)
    if abs(z) <= RULES[SPREAD]["z_in"]:
        st["why"] = f"z {z:+.2f} inside ±{RULES[SPREAD]['z_in']}"
        return summary(con, SPREAD, mids, st)
    nxt = [d.date() for d in pd.bdate_range(pd.Timestamp(day), periods=8) if trading_day(d.date())][:RULES[SPREAD]["max_days"] + 1]
    if any(roll_day(d) for d in nxt):
        journal("skip", f"BRENT-WTI [spread] z {z:+.2f} but a roll day falls in the next 5 sessions: no trade. Paper.", model="spread")
        st["why"] = "roll window"
        return summary(con, SPREAD, mids, st)
    if mids.get(CL) is None or mids.get(BZ) is None:
        st["why"] = "no mids"
        return summary(con, SPREAD, mids, st)
    eq = equity(con, SPREAD)
    bz_side, cl_side = ("SHORT", "LONG") if z > 0 else ("LONG", "SHORT")
    tags = str({"z": round(z, 3), "spread": round(s, 5)})
    for leg, coin, side in (("brent", BZ, bz_side), ("wti", CL, cl_side)):
        _open(con, SPREAD, leg, coin, side, _bbl(RULES[SPREAD]["leg_notional"] * eq, mids[coin]), mids[coin], tags, day)
    journal("entry", f"BRENT-WTI [spread] z {z:+.2f}: {bz_side} Brent at {mids[BZ]:.2f} + {cl_side} WTI at {mids[CL]:.2f}, 1× equity each leg · out when |z| < 0.5 or after 5 sessions. Paper.", model="spread")
    st["why"] = "entered"
    return summary(con, SPREAD, mids, st)


# ------------------------------------------------------------------ state
def summary(con, mode, mids=None, extra=None):
    tr = con.execute("select * from oil_books where mode=? and leg <> 'skip' order by entry_t", [mode]).df()
    done = tr[tr.exit_t.notna()]
    net = (done.pnl_usd - done.fees_usd + done.funding_usd) if len(done) else pd.Series(dtype=float)
    if mode == SPREAD and len(done):      # one trade = both legs of the same entry
        net = net.groupby(done.entry_t.values).sum()
    opn = [{"leg": t.leg, "coin": t.coin, "side": t.side, "size": t.size_bbl, "entry": t.entry, "px": (mids or {}).get(t.coin)}
           for t in tr[tr.exit_t.isna()].itertuples()]
    clean = {k: (None if isinstance(v, float) and not math.isfinite(v) else v) for k, v in (extra or {}).items()}
    s = {"mode": mode, "equity": round(equity(con, mode), 2), "start": ACCOUNT_USDC, "n": int(len(net)), "wins": int((net > 0).sum()),
         "mean_usd": round(float(net.mean()), 3) if len(net) else None, "open": opn, "tick": now_utc().isoformat(timespec="seconds"),
         "stop_rule": "60 trades: Sharpe < 0.3 or mean ≤ 0 → discard", **clean}
    update_state(**{f"book_{mode.replace('-', '_')}": s})
    return s


_BOOT = {}


def tick(con, mids, fund=None):
    """Called every minute by run_paper.py with the live mids and funding rates."""
    if not _BOOT.get("done"):
        bootstrap(con)
        _BOOT["done"] = True
    funding(con, fund, mids)
    out = {}
    for name, fn in ((DRIFT, tick_drift), (SPREAD, tick_spread)):
        try:
            out[name] = fn(con, mids)
        except Exception as e:
            L.warning("%s: %s", name, e)
            update_state(errors={name: f"{now_utc():%Y-%m-%d %H:%M} {e}"[:200]})
    return out


if __name__ == "__main__":
    c = connect()
    init(c)
    bootstrap(c)
    print(profile(c, session_day())[1], "sessions in the drift profile;", "spread z:", spread_z())
