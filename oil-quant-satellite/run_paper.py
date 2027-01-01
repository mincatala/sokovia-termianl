"""Runs the whole pipeline 24/7 in paper mode (started by the terminal's engine, or by hand: python run_paper.py).

  AIS collector                continuous (02)
  Hyperliquid live + paper bot every minute (01 live snapshot → 05 tick)
  Hyperliquid candles/funding  every 15 minutes (01)
  Daily run, 08:40-08:55 ET    yfinance + EIA + Hyperliquid (01) → train and freeze the NY session's bias (04)
  Bot                          only the New York session: entries 09:00-14:00 ET, flat at 15:00 ET, NYMEX days only
  Sentinel-1 over Cushing      every 6 hours (03)
  Forward record               every 15 minutes: every frozen prediction scored on its session (09:00-15:00 ET, HL 1h)

Everything lands in data/processed/oil_quant.duckdb, paper_log.ndjson (hash chain) and oil_state.json (read by the
terminal). Not investment advice."""
import asyncio
import json
import datetime as dt
import importlib
import math
import sys
import time
import traceback

import pandas as pd

from oq_common import (FREEZE_AT, SESSION_END, SESSION_OPEN, connect, et_to_utc, journal, log, now_utc, ny_now, run,
                       in_session, session_day, update_state)

L = log("run_paper")
M1, M2, M3, M4, M5, M6 = (importlib.import_module(n) for n in ("01_market_data", "02_ais_collector", "03_satellite_sar", "04_train_model", "05_hyperliquid_bot", "06_oil_books"))
VERSION = "1.2"


VALID_N, VALID_P = 60, 0.05   # forward validation: >= 60 signal days, one-sided binomial p <= 0.05 vs a coin, paper P&L > 0


def binom_p(k, n):
    """P(X >= k) for X ~ Binomial(n, 0.5): could the signal-day hit rate be luck?"""
    if n == 0:
        return None
    return float(sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)


SESSION_SINCE = pd.Timestamp("2026-12-26 12:00")   # v1.2: predictions frozen after this are for the NY session


def _session_candles(con, coin, days):
    """{day: (open, close)} of the 09:00-15:00 ET session from Hyperliquid 1h candles (open of the 09:00 bar, close of
    the 14:00 bar); a day with any of the six bars missing is left out."""
    if not days:
        return {}
    h = con.execute("select t, open, close from hl_candles where coin=? and interval='1h' and t >= ?",
                    [coin, et_to_utc(min(days), SESSION_OPEN)]).df()
    h = h.set_index("t")
    out = {}
    for d in days:
        t0, t1 = pd.Timestamp(et_to_utc(d, SESSION_OPEN)), pd.Timestamp(et_to_utc(d, SESSION_END))
        b = h[(h.index >= t0) & (h.index < t1)]
        if len(b) == int((t1 - t0) / pd.Timedelta(hours=1)) and t1 <= pd.Timestamp(now_utc().replace(tzinfo=None)):
            out[d] = (float(b.open.iloc[0]), float(b.close.iloc[-1]))
    return out


def record(con):
    """Forward record of the frozen predictions (paper validation): only finished days. From v1.2 a prediction is
    scored on its New York session (09:00-15:00 ET); the earlier ones on their UTC daily candle, as they were made."""
    p = con.execute("select made_at, model, day, prob_green, signal from predictions order by day").df()
    c = con.execute("select coin, cast(t as date) as day, open, close from hl_candles where interval='1d'").df()
    out = {}
    for model, coin in M5.COINS.items():
        pm = p[p.model == model].copy()
        pm["day"] = pd.to_datetime(pm.day).dt.date
        new = pm[pd.to_datetime(pm.made_at) >= SESSION_SINCE]
        old = pm[pd.to_datetime(pm.made_at) < SESSION_SINCE]
        cc = c[c.coin == coin].copy()
        cc["day"] = pd.to_datetime(cc.day).dt.date
        a_old = old.merge(cc[["day", "open", "close"]], on="day", how="inner")
        a_old = a_old[a_old.day < now_utc().date()]
        sess = _session_candles(con, coin, list(new.day))
        a_new = new[new.day.isin(sess)].copy()
        a_new["open"] = [sess[d][0] for d in a_new.day]
        a_new["close"] = [sess[d][1] for d in a_new.day]
        a = pd.concat([a_old, a_new]).sort_values("day")
        if not len(a):
            out[model] = {"days": 0}
            continue
        green = a.close > a.open
        call = a.prob_green > 0.5
        sig = a[a.signal.isin(["LONG", "SHORT"])]
        sg = sig.close > sig.open
        hits = int(((sig.signal == "LONG") == sg).sum()) if len(sig) else 0
        out[model] = {"days": int(len(a)), "dir_hit": float((call == green).mean()), "base_green": float(green.mean()),
                      "signals": int(len(sig)), "sig_hit": float(hits / len(sig)) if len(sig) else None, "sig_hits": hits,
                      "p_binom": binom_p(hits, int(len(sig))), "session_days": int(len(a_new)),
                      "last": [{"day": str(r.day)[:10], "prob": round(float(r.prob_green), 3), "signal": r.signal,
                                "green": bool(r.close > r.open), "ret": round(float(r.close / r.open - 1), 5),
                                "on": "session" if pd.Timestamp(r.made_at) >= SESSION_SINCE else "utc day"} for r in a.tail(30).itertuples()]}
    update_state(record=out, validation={"n": VALID_N, "p": VALID_P})
    return out


EXPORT = M4.DATA / "export"
STORE_TABLES = [("yf_daily", "date"), ("eia_cushing", "week_end"), ("hl_candles", "t"), ("hl_funding", "t"), ("hl_live", "t"),
                ("ais_tanker", "t"), ("sar_cushing", "date"), ("predictions", "day"), ("paper_trades", "entry_t")]


def _chain_check():
    """Re-hash paper_log.ndjson: ok, or the first line that does not match."""
    import hashlib
    if not M4.PAPER_LOG.exists():
        return {"n": 0, "ok": True}
    prev, n = "", 0
    for line in M4.PAPER_LOG.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        n += 1
        row = json.loads(line)
        h = row.pop("h", "")
        body = json.dumps(row, sort_keys=True, separators=(",", ":"), default=str)
        if hashlib.sha256((prev + body).encode()).hexdigest()[:16] != h:
            return {"n": n, "ok": False, "bad": n}
        prev = h
    return {"n": n, "ok": True, "last": prev}


def _spreads(con):
    """Daily Brent−WTI and the 3-2-1 crack (USD/bbl, the model's own formula) from Yahoo futures, last 200 days."""
    try:
        d = con.execute("select date, sym, close from yf_daily where sym in ('CL=F','BZ=F','RB=F','HO=F') and date >= current_date - 290").df()
        if d.empty:
            return None
        w = d.pivot_table(index="date", columns="sym", values="close").sort_index().ffill().dropna().tail(200)
        crack = (2 * w["RB=F"] * 42 + w["HO=F"] * 42 - 3 * w["CL=F"]) / 3
        return {"days": [str(x)[:10] for x in w.index], "bw": [round(float(x), 2) for x in (w["BZ=F"] - w["CL=F"])],
                "crack": [round(float(x), 2) for x in crack]}
    except Exception as e:
        L.info("spreads: %s", e)
        return None


def _hlx(con):
    """Hourly Hyperliquid funding (rate per hour) and open interest (contracts, last reading of each hour) for both oils, 21 days."""
    try:
        out = {}
        for k, c in (("cl", "xyz:CL"), ("br", "xyz:BRENTOIL")):
            f = con.execute("select date_trunc('hour', t) h, avg(funding_rate) r from hl_funding where coin=? and t >= now() - interval 21 day group by 1 order by 1", [c]).fetchall()
            o = con.execute("select date_trunc('hour', t) h, arg_max(open_interest, t) oi, arg_max(funding_rate, t) fr from hl_live where coin=? and t >= now() - interval 21 day group by 1 order by 1", [c]).fetchall()
            out[k] = {"f": [[str(h)[:16], float(r)] for h, r in f if r is not None],
                      "oi": [[str(h)[:16], round(float(v), 1)] for h, v, _ in o if v is not None],
                      "now": (lambda r: {"oi": r[0], "fr": r[1]} if r else None)(con.execute("select open_interest, funding_rate from hl_live where coin=? order by t desc limit 1", [c]).fetchone())}
        return out
    except Exception as e:
        L.info("hlx: %s", e)
        return None


def views(con):
    """What the terminal draws: daily chart (state), hourly chart and full history (files the engine relays on demand),
    PC-off gaps, data store and the hash-chain check."""
    EXPORT.mkdir(parents=True, exist_ok=True)
    r2 = lambda v: None if v is None or v != v else round(float(v), 2)
    if run(con, "select count(*) from hl_candles where coin='xyz:EUR' and interval='1d'")[0][0] < 60:   # first run: the dollar's legs
        M1.load_hl_candles(con, "1d", 200, list(M1.DXY_LEGS))
        M1.load_hl_candles(con, "1h", 22, list(M1.DXY_LEGS))
    # daily chart: both HL oils (OHLC), Yahoo Brent and DXY closes, on one date axis, last 180 days
    hl = con.execute("select coin, cast(t as date) d, open, high, low, close from hl_candles where interval='1d' and t >= now() - interval 200 day").df()

    def hl_dollar(df, kf, keys):
        """Dollar index from Hyperliquid's EUR, JPY and GBP perps with DXY's own weights (missing legs held flat),
        scaled to Yahoo's DXY on the last common day so the level reads like DXY."""
        legs = {c: {kf(r): r.close for r in df[df.coin == c].itertuples()} for c in M1.DXY_LEGS}
        out, last = [], {}
        for t in keys:
            for c in legs:
                if t in legs[c]:
                    last[c] = legs[c][t]
            if "xyz:EUR" in last and "xyz:JPY" in last:
                v = 1.0
                for c, w in M1.DXY_LEGS.items():
                    v *= (last.get(c) or 1.28) ** w   # GBP listed only since May 2026
                out.append(v)
            else:
                out.append(None)
        return out

    yf = con.execute("select sym, date d, close from yf_daily where sym in ('BZ=F','DX-Y.NYB','CL=F') and date >= current_date - 200").df()
    days = sorted({str(d)[:10] for d in hl.d} | {str(d)[:10] for d in yf.d})[-180:]
    def ohlc(coin):
        m = {str(r.d)[:10]: [r2(r.open), r2(r.high), r2(r.low), r2(r.close)] for r in hl[hl.coin == coin].itertuples()}
        return [m.get(d) for d in days]
    def close(sym):
        m = {str(r.d)[:10]: r2(r.close) for r in yf[yf.sym == sym].itertuples()}
        return [m.get(d) for d in days]
    raw = hl_dollar(hl, lambda r: str(r.d)[:10], days)
    yd = close("DX-Y.NYB")
    k = next((y / r for r, y in zip(reversed(raw), reversed(yd)) if r and y), None)
    hl_dx = k is not None and sum(1 for r in raw if r) > 20
    dxy = [round(r * k, 2) if r else None for r in raw] if hl_dx else yd
    chart = {"days": days, "cl": ohlc("xyz:CL"), "br": ohlc("xyz:BRENTOIL"), "bz": close("BZ=F"), "dxy": dxy,
             "dxy_src": "HL dollar (EUR·JPY·GBP perps, DXY weights)" if hl_dx else "DX-Y.NYB (Yahoo)"}
    # hourly, last 30 days (on demand)
    h1 = con.execute("select coin, t, open, high, low, close from hl_candles where interval='1h' and t >= now() - interval 21 day order by t").df()
    hours = sorted({str(t)[:16] for t in h1.t})
    def ohlc1(coin):
        m = {str(r.t)[:16]: [r2(r.open), r2(r.high), r2(r.low), r2(r.close)] for r in h1[h1.coin == coin].itertuples()}
        return [m.get(h) for h in hours]
    r1 = hl_dollar(h1, lambda r: str(r.t)[:16], hours)
    dx = [round(r * k, 3) if (r and k) else None for r in r1]
    h1 = {"t": hours, "cl": ohlc1("xyz:CL"), "br": ohlc1("xyz:BRENTOIL"), "dxy": dx}
    (EXPORT / "chart_1h.json").write_text(json.dumps(h1), encoding="utf-8")
    # PC-off gaps: > 15 min without a live row, last 90 days
    ts = [r[0] for r in run(con, "select distinct date_trunc('minute', t) from hl_live where t >= now() - interval 90 day order by 1")]
    gaps = [[str(a)[:16], str(b)[:16]] for a, b in zip(ts, ts[1:]) if (b - a).total_seconds() > 900][-50:]
    # all trades (state keeps the last 60, the csv everything)
    tr = con.execute("select * from paper_trades order by entry_t").df()
    tr.to_csv(EXPORT / "trades.csv", index=False)
    con.execute("select * from predictions order by day, model").df().to_csv(EXPORT / "predictions.csv", index=False)
    for t in ("sar_cushing", "eia_cushing", "yf_daily"):
        con.execute(f"select * from {t}").df().to_csv(EXPORT / f"{t}.csv", index=False)
    trades = [[t.id, t.mode, t.model, t.coin, str(t.day)[:10], t.side, r2(t.size_bbl), str(t.entry_t)[:16], r2(t.entry), r2(t.sl), r2(t.tp),
               None if t.exit_t != t.exit_t or t.exit_t is None else str(t.exit_t)[:16], r2(t.exit), t.reason,
               r2((t.pnl_usd or 0) - (t.fees_usd or 0) + (t.funding_usd or 0)) if t.exit_t == t.exit_t and t.exit_t is not None else None,
               r2(t.fees_usd), r2(t.funding_usd)] for t in tr.itertuples()]
    store = []
    for t, c in STORE_TABLES:
        n, a, b = run(con, f"select count(*), min({c}), max({c}) from {t}")[0]
        store.append([t, int(n), None if a is None else str(a)[:16], None if b is None else str(b)[:16]])
    update_state(chart=chart, chart1h=h1, gaps=gaps, trades=trades[-60:], trades_n=len(trades), store=store, chain=_chain_check(),
                 export=str(EXPORT), spreads=_spreads(con), hlx=_hlx(con))
    return len(trades)


async def every(sec, fn, name, first=0):
    await asyncio.sleep(first)
    while True:
        t0 = time.time()
        try:
            await asyncio.to_thread(fn)
        except Exception as e:
            L.warning("%s: %s", name, e)
            update_state(errors={name: f"{now_utc():%Y-%m-%d %H:%M} {e}"[:240]})
        await asyncio.sleep(max(5, sec - (time.time() - t0)))


async def daily(con):
    """Once per New York day: refresh the daily data from 08:40 ET, then retrain and freeze the session's bias at
    08:55 ET (before the 09:00 ET open). Started later in the day, it still runs once and shows a preview that
    never counts (04_train_model.freeze_open)."""
    fetched, last = None, None
    while True:
        now = now_utc()
        day, ny = session_day(now), ny_now(now)
        try:
            if fetched != day and ny.time() >= dt.time(8, 40):
                cur = con.cursor()
                full = run(cur, "select count(*) from yf_daily")[0][0] == 0
                await asyncio.to_thread(M1.run_daily, cur, full)
                fetched = day
            if fetched == day and last != day and ny.time() >= dt.time(*FREEZE_AT):
                await asyncio.to_thread(M4.predict_day, con.cursor(), day)
                last = day
        except Exception as e:
            L.warning("daily: %s\n%s", e, traceback.format_exc())
            update_state(errors={"daily": f"{now:%Y-%m-%d %H:%M} {e}"[:240]})
            await asyncio.sleep(60)
            continue
        await asyncio.sleep(20)


async def sar_loop(con):
    """Sentinel-1 every 6 hours, or within a minute of a fresh login (flag left by 03_satellite_sar.py --login)."""
    from oq_common import DATA
    flag, last = DATA / ".sar_now", 0.0
    await asyncio.sleep(120)
    while True:
        if flag.exists() or time.time() - last > 6 * 3600:
            flag.unlink(missing_ok=True)
            last = time.time()
            try:
                await asyncio.to_thread(M3.run_sar, con.cursor())
            except Exception as e:
                update_state(errors={"sar": f"{now_utc():%Y-%m-%d %H:%M} {e}"[:240]})
        await asyncio.sleep(60)


async def main():
    con = connect()
    update_state(pipeline={"version": VERSION, "started": now_utc().isoformat(timespec="seconds"), "python": sys.version.split()[0],
                           "mode": M5.MODE})
    live = {}
    journal("start", f"Pipeline {VERSION} started in {M5.MODE} mode: AIS feeds, Hyperliquid every minute, bias frozen 08:55 ET, only the retail intraday book trades (NY session, VWAP pullback; original and variant retired, OIL_BOOKS turns them back on), Sentinel-1 every 6 h.")

    try:   # PC was off: fetch the missed 1h candles and book what happened meanwhile (stops, targets, variant entries)
        cur = con.cursor()
        gap0 = run(cur, "select max(t) from hl_candles where coin='xyz:CL' and interval='1h'")[0][0]
        if gap0 is not None:
            days = min(30, max(2, (now_utc().replace(tzinfo=None) - pd.Timestamp(gap0)).days + 2))
            M1.load_hl_candles(cur, "1h", days, M1.HL_COINS)
            M1.load_hl_candles(cur, "5m", min(days, 15), ["xyz:CL"])   # the retail book's exits are rebuilt on 5m bars
            M1.load_hl_funding(cur)
            M5.catch_up(cur, pd.Timestamp(gap0))
    except Exception as e:
        L.warning("catch-up: %s", e)
        update_state(errors={"catch_up": f"{now_utc():%Y-%m-%d %H:%M} {e}"[:200]})
    try:
        views(con.cursor())
    except Exception as e:
        L.warning("views: %s", e)

    last_tick = [time.time()]

    def bot_tick():
        cur = con.cursor()
        if time.time() - last_tick[0] > 600:     # woke from sleep: same catch-up as at start
            try:
                M1.load_hl_candles(cur, "1h", 2 + int((time.time() - last_tick[0]) // 86400), M1.HL_COINS)
                M1.load_hl_candles(cur, "5m", min(15, 1 + int((time.time() - last_tick[0]) // 86400)), ["xyz:CL"])
                M5.catch_up(cur, pd.Timestamp(now_utc().replace(tzinfo=None)) - pd.Timedelta(seconds=time.time() - last_tick[0]))
            except Exception as e:
                update_state(errors={"catch_up": f"{now_utc():%Y-%m-%d %H:%M} {e}"[:200]})
        last_tick[0] = time.time()
        mids = M1.load_hl_live(cur)
        f = {r[0]: r[1] for r in run(cur, "select coin, funding_rate from hl_live where t = (select max(t) from hl_live)")}
        live.update(mids)
        if now_utc().minute in (1, 2):           # fresh finished 1h candles for the variant
            M1.load_hl_candles(cur, "1h", 1, M1.HL_COINS)
        M5.tick(cur, mids, f)
        try:
            M5.tick_v2(cur, mids)
        except Exception as e:
            update_state(errors={"variant": f"{now_utc():%Y-%m-%d %H:%M} {e}"[:200]})
        try:   # v3 retail: fresh finished 5m bars of WTI during the session
            if in_session(None, SESSION_END) and now_utc().minute % 5 == 1:
                M1.load_hl_candles(cur, "5m", 1, ["xyz:CL"])
            M5.tick_v3(cur, mids)
        except Exception as e:
            update_state(errors={"retail": f"{now_utc():%Y-%m-%d %H:%M} {e}"[:200]})
        try:   # 1 Jan 2027: paper books «oil-drift» (short drift ×1.5, $10 filter, vol sizing) and «oil-spread» (Brent-WTI reversion)
            M6.tick(cur, mids, f)
        except Exception as e:
            update_state(errors={"books": f"{now_utc():%Y-%m-%d %H:%M} {e}"[:200]})
        update_state(live={k: v for k, v in mids.items()}, heartbeat=now_utc().isoformat(timespec="seconds"))

    def light():
        cur = con.cursor()
        M1.load_hl_candles(cur, "1d", 5)
        M1.load_hl_candles(cur, "1h", 2)
        M1.load_hl_funding(cur)
        record(cur)
        views(cur)

    tasks = [asyncio.create_task(M2.main(con.cursor())), asyncio.create_task(daily(con)),
             asyncio.create_task(every(60, bot_tick, "bot", 20)), asyncio.create_task(every(900, light, "light", 60)),
             asyncio.create_task(sar_loop(con))]
    await asyncio.gather(*tasks)


def watch_parent():
    """Started by the engine (OIL_WATCH_STDIN=1): exit when its pipe closes, so no copy is left running alone."""
    import os
    import threading

    def w():
        try:
            while sys.stdin.read(1024):
                pass
        except Exception:
            pass
        os._exit(0)
    if os.environ.get("OIL_WATCH_STDIN") == "1":
        threading.Thread(target=w, daemon=True).start()


if __name__ == "__main__":
    watch_parent()
    asyncio.run(main())
