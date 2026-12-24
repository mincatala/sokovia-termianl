"""Runs the whole pipeline 24/7 in paper mode (started by the terminal's engine, or by hand: python run_paper.py).

  AIS collector                continuous (02)
  Hyperliquid live + paper bot every minute (01 live snapshot → 05 tick)
  Hyperliquid candles/funding  every 15 minutes (01)
  Daily run, 00:03 UTC         yfinance + EIA + Hyperliquid (01) → train and freeze the day's prediction (04)
  Sentinel-1 over Cushing      every 6 hours (03)
  Forward record               every 15 minutes: every frozen prediction scored against its Hyperliquid daily candle

Everything lands in data/processed/oil_quant.duckdb, paper_log.ndjson (hash chain) and oil_state.json (read by the
terminal). Not investment advice."""
import asyncio
import datetime as dt
import importlib
import math
import sys
import time
import traceback

import pandas as pd

from oq_common import connect, journal, log, now_utc, run, update_state

L = log("run_paper")
M1, M2, M3, M4, M5 = (importlib.import_module(n) for n in ("01_market_data", "02_ais_collector", "03_satellite_sar", "04_train_model", "05_hyperliquid_bot"))
VERSION = "1.1"


VALID_N, VALID_P = 60, 0.05   # forward validation: >= 60 signal days, one-sided binomial p <= 0.05 vs a coin, paper P&L > 0


def binom_p(k, n):
    """P(X >= k) for X ~ Binomial(n, 0.5): could the signal-day hit rate be luck?"""
    if n == 0:
        return None
    return float(sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n)


def record(con):
    """Forward record of the frozen predictions (paper validation): only days that have finished."""
    p = con.execute("select model, day, prob_green, signal from predictions order by day").df()
    c = con.execute("select coin, cast(t as date) as day, open, close from hl_candles where interval='1d'").df()
    out = {}
    for model, coin in M5.COINS.items():
        a = p[p.model == model].merge(c[c.coin == coin], on="day", how="inner")
        a = a[pd.to_datetime(a.day) < pd.Timestamp(now_utc().date())]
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
                      "p_binom": binom_p(hits, int(len(sig))),
                      "last": [{"day": str(r.day)[:10], "prob": round(float(r.prob_green), 3), "signal": r.signal,
                                "green": bool(r.close > r.open), "ret": round(float(r.close / r.open - 1), 5)} for r in a.tail(30).itertuples()]}
    update_state(record=out, validation={"n": VALID_N, "p": VALID_P})
    return out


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
    last = None
    while True:
        now = now_utc()
        if last != now.date() and now.time() >= dt.time(0, 3):
            try:
                cur = con.cursor()
                full = run(cur, "select count(*) from yf_daily")[0][0] == 0
                await asyncio.to_thread(M1.run_daily, cur, full)
                await asyncio.to_thread(M4.predict_day, cur)
                last = now.date()
            except Exception as e:
                L.warning("daily: %s\n%s", e, traceback.format_exc())
                update_state(errors={"daily": f"{now:%Y-%m-%d %H:%M} {e}"[:240]})
                await asyncio.sleep(300)
                continue
        await asyncio.sleep(30)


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
    journal("start", f"Pipeline {VERSION} started in {M5.MODE} mode: AIS feeds, Hyperliquid every minute, retrain and freeze at 00:03 UTC, Sentinel-1 every 6 h.")

    def bot_tick():
        cur = con.cursor()
        mids = M1.load_hl_live(cur)
        f = {r[0]: r[1] for r in run(cur, "select coin, funding_rate from hl_live where t = (select max(t) from hl_live)")}
        live.update(mids)
        M5.tick(cur, mids, f)
        update_state(live={k: v for k, v in mids.items()}, heartbeat=now_utc().isoformat(timespec="seconds"))

    def light():
        cur = con.cursor()
        M1.load_hl_candles(cur, "1d", 5)
        M1.load_hl_candles(cur, "1h", 2)
        M1.load_hl_funding(cur)
        record(cur)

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
