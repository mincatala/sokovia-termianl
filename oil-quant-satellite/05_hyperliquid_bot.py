"""Module 5 · the Hyperliquid bot for xyz:CL and xyz:BRENTOIL, 200 USDC account.

Rules (from the prompt): isolated margin, at most 2x effective leverage on the whole account, fixed size of 2 to 3
barrels, stop loss 1.5 × ATR(14) of the daily candles, take profit at 1:2 (twice the stop distance). It acts on the
day's frozen prediction from 04_train_model.py: > 0.60 long, < 0.40 short, otherwise flat.
v1.2 (Pau, 26 Dec): only the New York session of NYMEX trading days. The bias is frozen at 08:55 ET, entries from
09:00 to 14:00 ET, everything still open is closed at 15:00 ET. No trades on weekends or US holidays.

Modes (OIL_BOT_MODE):
  paper    default. Simulated fills at Hyperliquid's live mid, taker fee and hourly funding charged. No key, no orders.
  testnet  hyperliquid-python-sdk against Hyperliquid testnet. Needs a testnet API wallet that you create and put in
           the environment variable HL_TESTNET_SECRET on your PC yourself (never in this code or in a chat).
There is no mainnet mode. Not investment advice.

Run alone: python 05_hyperliquid_bot.py (one tick with the live mids)."""
import datetime as dt
import math
import os

import pandas as pd

from oq_common import (INSTRUMENTS, SESSION_END, SESSION_LAST, SESSION_OPEN, connect, et_to_utc, in_session, journal, log,
                       now_utc, ny_now, run, session_day, update_state)

L = log("05_hyperliquid_bot")
MODE = os.environ.get("OIL_BOT_MODE", "paper").lower()
ACCOUNT_USDC = 200.0
MAX_LEVERAGE = 2.0
SIZE_MIN, SIZE_MAX = 2, 3          # barrels (1 unit of xyz:CL / xyz:BRENTOIL = 1 barrel)
ATR_N, SL_ATR, TP_R = 14, 1.5, 2.0
TAKER_FEE = 0.00045                # Hyperliquid base-tier taker fee per side (check the market's own fee in the app)
COINS = {m: c for m, (_, c) in INSTRUMENTS.items()}
# Books that may open new trades (26 Dec, Pau: «deja solo el intradiario»). The original (daily model) and the variant
# (bias + 1h) are retired: their open trades still close by their own rules and their history stays, but they open
# nothing new. OIL_BOOKS=original,variant,retail turns them back on.
BOOKS = {b.strip() for b in os.environ.get("OIL_BOOKS", "retail").lower().split(",") if b.strip()}


def atr(con, coin, n=ATR_N):
    d = con.execute("select t, high, low, close from hl_candles where coin=? and interval='1d' order by t", [coin]).df()
    d = d[d.t < pd.Timestamp(now_utc().date())]       # finished candles only
    if len(d) < n + 1:
        return None
    pc = d.close.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return float(tr.rolling(n).mean().iloc[-1])


def open_trades(con, mode=None):
    """Open trades of one book (default: this bot's mode); mode='*' = every book."""
    if mode == "*":
        return con.execute("select * from paper_trades where exit_t is null").df()
    return con.execute("select * from paper_trades where exit_t is null and mode=?", [mode or MODE]).df()


def equity(con):
    r = run(con, "select coalesce(sum(pnl_usd - fees_usd + funding_usd), 0) from paper_trades where exit_t is not null and mode=?", [MODE])
    return ACCOUNT_USDC + float(r[0][0])


def size_for(con, price, slots=1):
    """2-3 barrels while the account's total notional stays within 2x equity, shared fairly between the `slots`
    positions the day needs (WTI and Brent both signalling → 2 barrels each)."""
    used = sum(float(r.size_bbl * r.entry) for r in open_trades(con).itertuples())
    room = min(MAX_LEVERAGE * equity(con) - used, MAX_LEVERAGE * equity(con) / max(slots, 1))
    k = min(SIZE_MAX, int(room // price))
    return k if k >= SIZE_MIN else 0


# ------------------------------------------------------------------ testnet execution (optional)
class Testnet:
    def __init__(self):
        from eth_account import Account
        from hyperliquid.exchange import Exchange
        from hyperliquid.utils import constants
        key = os.environ.get("HL_TESTNET_SECRET")
        if not key:
            raise RuntimeError("HL_TESTNET_SECRET is not set: staying in paper mode")
        self.ex = Exchange(Account.from_key(key), constants.TESTNET_API_URL, perp_dexs=["", "xyz"])

    def open(self, coin, is_buy, size, sl, tp):
        self.ex.update_leverage(int(MAX_LEVERAGE), coin, is_cross=False)       # isolated
        r = self.ex.market_open(coin, is_buy, size)
        for px, kind in ((sl, "sl"), (tp, "tp")):
            self.ex.order(coin, not is_buy, size, px, {"trigger": {"triggerPx": px, "isMarket": True, "tpsl": kind}}, reduce_only=True)
        return r

    def close(self, coin):
        return self.ex.market_close(coin)


_TESTNET = None
_TN_SEEN = 0


def testnet_status():
    """Account value of the testnet address (public info call, no key). Every 5 minutes at most."""
    global _TN_SEEN
    import time
    addr = os.environ.get("HL_TESTNET_ADDR", "").strip()
    if MODE != "testnet" or time.time() - _TN_SEEN < 300:
        return None
    _TN_SEEN = time.time()
    out = {"addr": (addr[:6] + "…" + addr[-4:]) if addr else None, "at": now_utc().isoformat(timespec="seconds")}
    try:
        import requests
        if not addr:
            raise RuntimeError("add your testnet account address in Sources")
        val, mar = 0.0, 0.0
        for dex in ("", "xyz"):
            r = requests.post("https://api.hyperliquid-testnet.xyz/info", json={"type": "clearinghouseState", "user": addr, **({"dex": dex} if dex else {})}, timeout=20)
            r.raise_for_status()
            ms = (r.json() or {}).get("marginSummary") or {}
            val += float(ms.get("accountValue") or 0)
            mar += float(ms.get("totalMarginUsed") or 0)
        out.update(value=round(val, 2), margin=round(mar, 2), error=None)
        if not os.environ.get("HL_TESTNET_SECRET"):
            out["error"] = "no testnet key in Sources: orders stay paper"
    except Exception as e:
        out["error"] = str(e)[:160]
    update_state(bot={"testnet": out})
    return out


def venue():
    global _TESTNET
    if MODE != "testnet":
        return None
    if _TESTNET is None:
        try:
            _TESTNET = Testnet()
        except Exception as e:
            update_state(bot={"testnet_error": str(e)[:200]})
            return None
    return _TESTNET


# ------------------------------------------------------------------ the tick
def _close(con, t, px, reason, at=None, funding=None):
    sign = 1 if t.side == "LONG" else -1
    pnl = sign * (px - t.entry) * t.size_bbl
    fees = t.fees_usd + px * t.size_bbl * TAKER_FEE
    fund = t.funding_usd if funding is None else funding
    run(con, "update paper_trades set exit_t=?, exit=?, reason=?, pnl_usd=?, fees_usd=?, funding_usd=? where id=?",
        [at if at is not None else now_utc().replace(tzinfo=None), px, reason, pnl, fees, fund, t.id])
    v = venue() if t.mode == MODE else None
    if v:
        try:
            v.close(t.coin)
        except Exception as e:
            L.warning("testnet close %s: %s", t.coin, e)
    from importlib import import_module
    import_module("04_train_model").chain_append({"kind": "exit", "id": t.id, "model": t.model, "px": px, "reason": reason,
                                                  "pnl_usd": round(pnl, 4), "fees_usd": round(fees, 4), "mode": t.mode})
    L.info("%s %s closed at %.3f (%s) pnl %.2f", t.model, t.side, px, reason, pnl)
    tag = "" if t.mode == MODE else " [variant]"
    journal("exit", f"{t.model.upper()}{tag} {t.side} closed at {px:.2f} ({reason}): {pnl - fees + fund:+.2f} USDC after fees.", model=t.model, pnl=pnl - fees + fund)


def session_end(day):
    """Naive UTC moment a trade of that New York day must be flat (15:00 ET)."""
    return et_to_utc(pd.Timestamp(day).date(), SESSION_END)


def tick(con, mids, funding=None):
    """Called every minute with {coin: mid}. Opens the session's trade (09:00-14:00 ET), watches stop / target,
    closes at 15:00 ET, charges funding once an hour. Returns a summary for the state file."""
    now = now_utc()
    today = session_day(now)
    nown = now.replace(tzinfo=None)
    for t in open_trades(con, "*").itertuples():     # same exit rules for every book
        px = mids.get(t.coin)
        if px is None:
            continue
        hit = None
        if t.side == "LONG":
            hit = "stop" if px <= t.sl else "target" if px >= t.tp else None
        else:
            hit = "stop" if px >= t.sl else "target" if px <= t.tp else None
        if hit:   # stop = market order: past the level (a jump between ticks) it fills at the price seen; target = limit at its level
            _close(con, t, (min(px, t.sl) if t.side == "LONG" else max(px, t.sl)) if hit == "stop" else t.tp, hit)
        elif nown >= session_end(t.day):
            _close(con, t, px, "session end")
        elif funding and funding.get(t.coin) is not None and now.minute == 0:
            sign = 1 if t.side == "LONG" else -1
            run(con, "update paper_trades set funding_usd = funding_usd - ? where id=?", [sign * funding[t.coin] * px * t.size_bbl, t.id])

    if not in_session(now) or "original" not in BOOKS:
        return summary(con, mids)
    sig = {m: run(con, "select signal from predictions where model=? and day=?", [m, str(today)]) for m in COINS}
    slots = len(open_trades(con)) + sum(1 for m, r in sig.items() if r and r[0][0] in ("LONG", "SHORT")
                                        and not run(con, "select 1 from paper_trades where model=? and day=? and mode=?", [m, str(today), MODE]))
    for model, coin in COINS.items():
        p = run(con, "select signal, prob_green from predictions where model=? and day=?", [model, str(today)])
        if not p or p[0][0] not in ("LONG", "SHORT"):
            continue
        if run(con, "select 1 from paper_trades where model=? and day=? and mode=?", [model, str(today), MODE]):
            continue
        px, a = mids.get(coin), atr(con, coin)
        if px is None or a is None:
            continue
        size = size_for(con, px, slots)
        if not size:
            L.info("%s: no room under 2x for %s", model, coin)
            continue
        side = p[0][0]
        sign = 1 if side == "LONG" else -1
        sl = px - sign * SL_ATR * a
        tp = px + sign * SL_ATR * a * TP_R
        tid = f"{MODE}-{model}-{today}"
        run(con, "insert into paper_trades values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [tid, MODE, model, coin, str(today), side, size, now.replace(tzinfo=None), px, sl, tp, a, px * size / MAX_LEVERAGE,
             None, None, None, None, px * size * TAKER_FEE, 0.0])
        v = venue()
        if v:
            try:
                v.open(coin, side == "LONG", size, round(sl, 2), round(tp, 2))
            except Exception as e:
                L.warning("testnet open %s: %s", coin, e)
                update_state(bot={"testnet_error": str(e)[:200]})
        from importlib import import_module
        import_module("04_train_model").chain_append({"kind": "entry", "id": tid, "model": model, "coin": coin, "side": side, "size_bbl": size,
                                                      "px": px, "sl": sl, "tp": tp, "atr": a, "prob": p[0][1], "mode": MODE})
        L.info("%s %s %s x%d at %.3f sl %.3f tp %.3f", model, side, coin, size, px, sl, tp)
        journal("entry", f"{model.upper()} {side} {size} bbl {coin} at {px:.2f} · stop {sl:.2f} (1.5×ATR {a:.2f}) · target {tp:.2f} (1:2). Paper.", model=model)
    return summary(con, mids)


# ------------------------------------------------------------------ variant: daily bias + 1h technical entries (paper only)
V2 = "v2-bias-tech"
V2_RULES = {"bias_long": 0.55, "bias_short": 0.45, "ema": 20, "rsi": 14, "atr": 14, "sl_atr": 1.5, "tp_r": 2.0, "size": 2,
            "max_per_day": 3, "session": "entries 09:00-14:00 ET, flat 15:00 ET, NYMEX days"}
_V2_BAR = {}


def _ind(d):
    c = d.close
    ema = c.ewm(span=V2_RULES["ema"], adjust=False).mean()
    dlt = c.diff()
    up = dlt.clip(lower=0).ewm(alpha=1 / V2_RULES["rsi"], adjust=False).mean()
    dn = (-dlt.clip(upper=0)).ewm(alpha=1 / V2_RULES["rsi"], adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn.replace(0, 1e-12))
    pc = c.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return ema, rsi, tr.rolling(V2_RULES["atr"]).mean()


def tick_v2(con, mids):
    """Fixed rules, written before any result: the day's frozen probability sets the bias (above 55 % long only,
    below 45 % short only); a finished 1h candle that crosses its EMA20 in the bias direction with RSI14 on that side
    of 50 opens 2 barrels, stop 1.5 × ATR14(1h), target 1:2. One open trade per market, at most 3 a day, entries only
    09:00-14:00 ET, out at 15:00 ET like the original (v1.2). Paper only, its own book (mode v2-bias-tech)."""
    now = now_utc()
    today = session_day(now)
    if not in_session(now) or "variant" not in BOOKS:
        return
    for model, coin in COINS.items():
        p = run(con, "select prob_green from predictions where model=? and day=?", [model, str(today)])
        if not p:
            continue
        prob = float(p[0][0])
        bias = "LONG" if prob > V2_RULES["bias_long"] else "SHORT" if prob < V2_RULES["bias_short"] else None
        if not bias or (open_trades(con, V2).model == model).any():
            continue
        if run(con, "select count(*) from paper_trades where mode=? and model=? and day=?", [V2, model, str(today)])[0][0] >= V2_RULES["max_per_day"]:
            continue
        d = con.execute("select t, open, high, low, close from hl_candles where coin=? and interval='1h' order by t desc limit 80", [coin]).df()[::-1]
        d = d[d.t + pd.Timedelta(hours=1) <= pd.Timestamp(now.replace(tzinfo=None))]   # finished bars only
        if len(d) < 30:
            continue
        bar = str(d.t.iloc[-1])
        if _V2_BAR.get(model) == bar:
            continue
        _V2_BAR[model] = bar
        ema, rsi, a = _ind(d.reset_index(drop=True))
        c0, c1, e0, e1, r1, a1 = d.close.iloc[-2], d.close.iloc[-1], ema.iloc[-2], ema.iloc[-1], rsi.iloc[-1], a.iloc[-1]
        go = (bias == "SHORT" and c0 >= e0 and c1 < e1 and r1 < 50) or (bias == "LONG" and c0 <= e0 and c1 > e1 and r1 > 50)
        px = mids.get(coin)
        if not go or px is None or a1 != a1:
            continue
        sign = 1 if bias == "LONG" else -1
        size = V2_RULES["size"]
        sl = px - sign * V2_RULES["sl_atr"] * a1
        tp = px + sign * V2_RULES["sl_atr"] * a1 * V2_RULES["tp_r"]
        tid = f"{V2}-{model}-{bar[:13]}"
        run(con, "insert or ignore into paper_trades values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [tid, V2, model, coin, str(today), bias, size, now.replace(tzinfo=None), px, sl, tp, float(a1), px * size / MAX_LEVERAGE,
             None, None, None, None, px * size * TAKER_FEE, 0.0])
        from importlib import import_module
        import_module("04_train_model").chain_append({"kind": "entry", "id": tid, "model": model, "coin": coin, "side": bias, "size_bbl": size,
                                                      "px": px, "sl": sl, "tp": tp, "atr1h": float(a1), "prob": prob, "mode": V2})
        journal("entry", f"{model.upper()} [variant] {bias} {size} bbl at {px:.2f}: bias {prob:.0%} + 1h close crossed EMA20 ({e1:.2f}), RSI {r1:.0f} · stop {sl:.2f} · target {tp:.2f}. Paper.", model=model)
    summary_v2(con, mids)


# ------------------------------------------------------------------ v3 «retail»: daily trend side + VWAP pullback in the NY session (paper only)
V3 = "v3-retail"
V3_RULES = {"coin": "xyz:CL", "sma": 50, "atr": 14, "entry_from": "09:30", "entry_until": "13:00", "eia_blackout": "Wed 10:00-11:00 ET",
            "stretch_atr": 1.5, "stop_atr": 0.18, "target_atr": 0.18, "risk_pct": 0.5, "max_per_day": 1, "flat": "15:00 ET",
            # 30 Dec (Pau): stop and target from the excursions, no ratios. 351 entries of this rule on CL=F 1h 2024-26:
            # stop = the adverse excursion that 80 % of the trades that closed green never exceeded (0.18 × daily ATR),
            # target = the favourable excursion that half of all trades reached (0.18 × daily ATR). Trades before this keep theirs.
            "excursions": {"sample": "CL=F 1h 2024-08..2026-12, n 351", "mae_green_p80": 0.18, "mfe_p50": 0.18,
                           "mae_p50": 0.18, "mae_p90": 0.52, "mfe_p90": 0.51}}
_V3_BAR = {}


def v3_side(con):
    """Yesterday's CL=F close against its 50-day average: above → longs only, below → shorts only."""
    d = con.execute("select date, close from yf_daily where sym='CL=F' order by date").df()
    d = d[pd.to_datetime(d.date) < pd.Timestamp(session_day())]
    if len(d) < V3_RULES["sma"]:
        return None, None, None
    c = d.close.astype(float)
    sma = float(c.tail(V3_RULES["sma"]).mean())
    return ("LONG" if c.iloc[-1] > sma else "SHORT"), float(c.iloc[-1]), sma


def _session_5m(con, coin, day):
    t0, t1 = et_to_utc(day, SESSION_OPEN), et_to_utc(day, SESSION_END)
    d = con.execute("select t, open, high, low, close, volume from hl_candles where coin=? and interval='5m' and t >= ? and t < ? order by t",
                    [coin, t0, t1]).df()
    return d[d.t + pd.Timedelta(minutes=5) <= pd.Timestamp(now_utc().replace(tzinfo=None))].reset_index(drop=True)   # finished bars


def tick_v3(con, mids):
    """The retail plan, fixed before any live result (backtest on CL=F 1h 2024-26 in the thread: no edge after costs,
    about −12 bp a trade; it is a risk discipline to measure, not a tested signal).
      side     yesterday's CL=F close vs its 50-day average (trend: longs only above, shorts only below)
      when     09:30-13:00 ET on NYMEX days; nothing 10:00-11:00 ET on Wednesdays (EIA at 10:30); nothing once the day
               has moved more than 1.5 × ATR14 (daily) from the 09:00 ET open
      entry    a finished 5m bar that touches the session VWAP (from 09:00 ET) after the bar before closed on the trend
               side: buy (sell) at the live mid
      risk     stop 0.18 × ATR14 daily (from the excursions, see V3_RULES); size = 0.5 % of the book's equity ÷ stop distance (0.001 bbl steps, at most 2x)
      exit     stop, target 0.18 × ATR (half the trades reach it), or 15:00 ET; one trade a day, WTI only (Brent would be the same bet)."""
    now = now_utc()
    day = session_day(now)
    coin = V3_RULES["coin"]
    st = {"rules": V3_RULES}
    side, last, sma = v3_side(con)
    st.update(side=side, last_close=last, sma50=sma)
    n = ny_now(now)
    hm = n.hour * 60 + n.minute
    open_ = in_session(now) and 9 * 60 + 30 <= hm < 13 * 60
    if n.weekday() == 2 and 10 * 60 <= hm < 11 * 60:
        open_, st["why"] = False, "EIA hour"
    px, a = mids.get(coin), atr(con, coin, V3_RULES["atr"])
    st.update(atr=a)
    if not open_ or side is None or px is None or a is None:
        st.setdefault("why", "outside 09:30-13:00 ET" if side else "no trend side yet")
        return summary_book(con, V3, mids, extra=st)
    if (open_trades(con, V3).model == "wti").any() or \
            run(con, "select count(*) from paper_trades where mode=? and day=?", [V3, str(day)])[0][0] >= V3_RULES["max_per_day"]:
        st["why"] = "today's trade already taken"
        return summary_book(con, V3, mids, extra=st)
    b = _session_5m(con, coin, day)
    if len(b) < 3:
        st["why"] = "waiting for 5m bars"
        return summary_book(con, V3, mids, extra=st)
    o9 = float(b.open.iloc[0])
    if abs(px - o9) > V3_RULES["stretch_atr"] * a:
        st["why"] = "day already moved > 1.5 ATR"
        return summary_book(con, V3, mids, extra=st)
    tp_ = (b.high + b.low + b.close) / 3
    vw = (tp_ * b.volume).cumsum() / b.volume.cumsum().replace(0, float("nan"))
    st["vwap"] = None if pd.isna(vw.iloc[-1]) else float(vw.iloc[-1])
    bar = str(b.t.iloc[-1])
    if _V3_BAR.get(coin) == bar:
        return summary_book(con, V3, mids, extra=st)
    _V3_BAR[coin] = bar
    v_prev, c_prev, lo, hi = vw.iloc[-2], b.close.iloc[-2], b.low.iloc[-1], b.high.iloc[-1]
    if pd.isna(v_prev) or not (lo <= v_prev <= hi) or not ((side == "LONG" and c_prev > v_prev) or (side == "SHORT" and c_prev < v_prev)):
        st["why"] = "waiting for a pullback to VWAP"
        return summary_book(con, V3, mids, extra=st)
    sign = 1 if side == "LONG" else -1
    dist = V3_RULES["stop_atr"] * a
    eq = book_equity(con, V3)
    size = math.floor(eq * V3_RULES["risk_pct"] / 100 / dist * 1000) / 1000
    size = min(size, math.floor(MAX_LEVERAGE * eq / px * 1000) / 1000)
    if size <= 0:
        st["why"] = "size rounds to zero"
        return summary_book(con, V3, mids, extra=st)
    sl, tp = px - sign * dist, px + sign * V3_RULES["target_atr"] * a
    tid = f"{V3}-wti-{day}"
    run(con, "insert or ignore into paper_trades values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [tid, V3, "wti", coin, str(day), side, size, now.replace(tzinfo=None), px, sl, tp, a, px * size / MAX_LEVERAGE,
         None, None, None, None, px * size * TAKER_FEE, 0.0])
    from importlib import import_module
    import_module("04_train_model").chain_append({"kind": "entry", "id": tid, "model": "wti", "coin": coin, "side": side, "size_bbl": size,
                                                  "px": px, "sl": sl, "tp": tp, "atr": a, "vwap": float(v_prev), "sma50": sma, "mode": V3})
    journal("entry", f"WTI [retail] {side} {size:g} bbl at {px:.2f}: trend {'above' if sign > 0 else 'below'} the 50-day average "
            f"({last:.2f} vs {sma:.2f}) + pullback to VWAP {v_prev:.2f} · stop {sl:.2f} ({V3_RULES['stop_atr']}×ATR {a:.2f}: 80 % of green trades never went further against) · target {tp:.2f} ({V3_RULES['target_atr']}×ATR: half the trades got this far) · risk 0.5 % · out by 15:00 ET. Paper.", model="wti")
    st["why"] = "entered"
    return summary_book(con, V3, mids, extra=st)


def book_equity(con, mode):
    r = run(con, "select coalesce(sum(pnl_usd - fees_usd + funding_usd), 0) from paper_trades where exit_t is not null and mode=?", [mode])
    return ACCOUNT_USDC + float(r[0][0])


def summary_book(con, mode, mids=None, extra=None):
    """State block of a paper book (bot_v3 for the retail plan)."""
    tr = con.execute("select * from paper_trades where mode=? order by entry_t", [mode]).df()
    done = tr[tr.exit_t.notna()]
    net = (done.pnl_usd - done.fees_usd + done.funding_usd) if len(done) else pd.Series(dtype=float)
    risk = (done.entry - done.sl).abs() * done.size_bbl if len(done) else pd.Series(dtype=float)
    opn = [{"model": t.model, "coin": t.coin, "side": t.side, "size": t.size_bbl, "entry": t.entry, "sl": t.sl, "tp": t.tp,
            "px": (mids or {}).get(t.coin), "upnl": None if (mids or {}).get(t.coin) is None else (1 if t.side == "LONG" else -1) * ((mids or {})[t.coin] - t.entry) * t.size_bbl}
           for t in tr[tr.exit_t.isna()].itertuples()]
    curve = [[str(t.exit_t)[:16], round(ACCOUNT_USDC + float(c), 2)] for t, c in zip(done.itertuples(), net.cumsum())] if len(done) else []
    s = {"mode": mode, "equity": round(book_equity(con, mode), 2), "start": ACCOUNT_USDC, "n": int(len(done)),
         "wins": int((net > 0).sum()) if len(net) else 0, "avg_r": round(float((net / risk.replace(0, float("nan"))).mean()), 2) if len(net) else None,
         "open": opn, "curve": curve[-400:], "tick": now_utc().isoformat(timespec="seconds"), **(extra or {})}
    update_state(**{"bot_v3" if mode == V3 else f"bot_{mode}": s})
    return s


# ------------------------------------------------------------------ catch-up after the PC was off (or asleep)
REPLAY = " · replayed"      # suffix on the reason of every exit rebuilt from 1h candles


def _bars(con, coin, since, interval="1h"):
    d = con.execute("select t, open, high, low, close from hl_candles where coin=? and interval=? and t >= ? order by t",
                    [coin, interval, since]).df()
    step = pd.Timedelta(minutes=5) if interval == "5m" else pd.Timedelta(hours=1)
    return d[d.t + step <= pd.Timestamp(now_utc().replace(tzinfo=None))].reset_index(drop=True)   # finished bars


def _fund(con, coin, side, size, px, t0, t1):
    """Funding a position paid between t0 and t1, from the recorded hourly rates (longs pay positive funding)."""
    r = run(con, "select coalesce(sum(funding_rate), 0) from hl_funding where coin=? and t > ? and t <= ?", [coin, t0, t1])[0][0]
    return -(1 if side == "LONG" else -1) * float(r) * px * size


def _walk(t, bars, step=pd.Timedelta(hours=1)):
    """First exit of an open trade on finished bars (1h, or 5m for the retail book) after its entry: stop / target
    touched by the bar's low-high (both in one bar → the stop, the conservative reading; a bar that opens past the stop
    fills at its open), or session end at the open of the 15:00 ET bar."""
    L = t.side == "LONG"
    end = pd.Timestamp(session_end(t.day))
    for b in bars.itertuples():
        if b.t + step <= pd.Timestamp(t.entry_t):
            continue
        if b.t >= end:
            return b.t, float(b.open), "session end"
        st = b.low <= t.sl if L else b.high >= t.sl
        tg = b.high >= t.tp if L else b.low <= t.tp
        if st:
            gap = (b.open < t.sl) if L else (b.open > t.sl)
            return b.t + step - pd.Timedelta(minutes=1), float(b.open if gap and b.t > pd.Timestamp(t.entry_t) else t.sl), "stop"
        if tg:
            return b.t + step - pd.Timedelta(minutes=1), float(t.tp), "target"
    return None


def catch_up(con, since=None):
    """Run after a gap (PC off or asleep). 1) Every book's open trades are walked bar by bar on Hyperliquid's 1h
    candles, so a stop, target or day end that happened while the PC was off is booked at its own time and level, not
    at today's price. 2) The variant's rules are replayed on the missed bars: same bias (only days whose probability
    was frozen at 08:55 ET; a day whose freeze was missed has no bias and no trades), same cross, entry at the next
    bar's open. Rebuilt exits and entries say «replayed» in the reason and the diary. Returns how many it booked."""
    from importlib import import_module
    chain = import_module("04_train_model").chain_append
    now = pd.Timestamp(now_utc().replace(tzinfo=None))
    since = pd.Timestamp(since) if since is not None else now - pd.Timedelta(days=7)
    since = max(since, now - pd.Timedelta(days=30))
    n, msgs = 0, []
    # 1) open trades of every book
    for t in open_trades(con, "*").itertuples():
        b5 = _bars(con, t.coin, pd.Timestamp(t.entry_t) - pd.Timedelta(minutes=5), "5m") if t.mode == V3 else None
        x = _walk(t, b5, pd.Timedelta(minutes=5)) if b5 is not None and len(b5) and b5.t.iloc[0] <= pd.Timestamp(t.entry_t) else \
            _walk(t, _bars(con, t.coin, pd.Timestamp(t.entry_t) - pd.Timedelta(hours=1)))   # retail: 5m bars when they cover the trade
        if x:
            at, px, why = x
            _close(con, t, px, why + REPLAY, at=at.to_pydatetime(), funding=t.funding_usd + _fund(con, t.coin, t.side, t.size_bbl, px, max(pd.Timestamp(t.entry_t), since), at))
            n += 1
    # 2) variant entries on the missed bars (only while the variant book is on)
    for model, coin in (COINS.items() if "variant" in BOOKS else ()):
        d = _bars(con, coin, since - pd.Timedelta(hours=100))
        if len(d) < 32:
            continue
        opn = open_trades(con, V2)
        cur = next(iter(opn[opn.model == model].itertuples()), None)
        for i in range(30, len(d) - 1):
            b, nx = d.iloc[i], d.iloc[i + 1]
            if b.t < since - pd.Timedelta(hours=1):
                continue
            if cur is not None:                                   # exits on this bar first
                x = _walk(cur, d.iloc[i:i + 1])
                if x:
                    at, px, why = x
                    _close(con, cur, px, why + REPLAY, at=at.to_pydatetime(), funding=_fund(con, coin, cur.side, cur.size_bbl, px, cur.entry_t, at))
                    n, cur = n + 1, None
            if cur is not None:
                continue
            tc = b.t + pd.Timedelta(hours=1)                      # the moment the bar closed = the live decision time
            if not in_session(tc.to_pydatetime()):
                continue
            day = str(session_day(tc.to_pydatetime()))
            p = run(con, "select prob_green from predictions where model=? and day=?", [model, day])
            if not p:
                continue
            prob = float(p[0][0])
            bias = "LONG" if prob > V2_RULES["bias_long"] else "SHORT" if prob < V2_RULES["bias_short"] else None
            if not bias or run(con, "select count(*) from paper_trades where mode=? and model=? and day=?", [V2, model, day])[0][0] >= V2_RULES["max_per_day"]:
                continue
            w = d.iloc[max(0, i - 79):i + 1].reset_index(drop=True)
            ema, rsi, a = _ind(w)
            c0, c1, e0, e1, r1, a1 = w.close.iloc[-2], w.close.iloc[-1], ema.iloc[-2], ema.iloc[-1], rsi.iloc[-1], a.iloc[-1]
            go = (bias == "SHORT" and c0 >= e0 and c1 < e1 and r1 < 50) or (bias == "LONG" and c0 <= e0 and c1 > e1 and r1 > 50)
            if not go or a1 != a1:
                continue
            tid = f"{V2}-{model}-{str(b.t)[:13]}"
            if run(con, "select 1 from paper_trades where mode=? and model=? and (id=? or (entry_t <= ? and (exit_t is null or exit_t > ?)))",
                   [V2, model, tid, nx.t.to_pydatetime(), nx.t.to_pydatetime()]):
                continue                                          # already booked, or another variant trade was still open then
            px, sign, size = float(nx.open), 1 if bias == "LONG" else -1, V2_RULES["size"]
            sl, tp = px - sign * V2_RULES["sl_atr"] * a1, px + sign * V2_RULES["sl_atr"] * a1 * V2_RULES["tp_r"]
            run(con, "insert into paper_trades values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [tid, V2, model, coin, day, bias, size, nx.t.to_pydatetime(), px, sl, tp, float(a1), px * size / MAX_LEVERAGE,
                 None, None, None, None, px * size * TAKER_FEE, 0.0])
            chain({"kind": "entry", "id": tid, "model": model, "coin": coin, "side": bias, "size_bbl": size, "px": px, "sl": sl, "tp": tp,
                   "atr1h": float(a1), "prob": prob, "mode": V2, "replayed": True})
            journal("entry", f"{model.upper()} [variant · replayed] {bias} {size} bbl at {px:.2f} ({nx.t:%d %b %H:%M} UTC, PC was off): bias {prob:.0%} + 1h close crossed EMA20 ({e1:.2f}), RSI {r1:.0f} · stop {sl:.2f} · target {tp:.2f}.", model=model)
            n += 1
            cur = next(iter(open_trades(con, V2).query("id == @tid").itertuples()), None)
        if len(d):
            _V2_BAR[model] = str(d.t.iloc[-2])   # the live tick still judges the last finished bar
    from oq_common import trading_day
    have = {str(x[0]) for x in run(con, "select day from predictions where model='wti' and day >= ?", [since.date()])}
    missed = [str(d.date()) for d in pd.date_range(since.normalize(), now.normalize() - pd.Timedelta(days=1))
              if trading_day(d.date()) and str(d.date()) not in have]
    update_state(catch_up={"at": now_utc().isoformat(timespec="seconds"), "since": str(since)[:16], "booked": n, "no_bias_days": missed[-10:]})
    if n:
        journal("replay", f"PC back after a gap since {since:%d %b %H:%M} UTC: {n} trade event(s) rebuilt from Hyperliquid 1h candles (marked «replayed»)."
                + (f" No frozen bias on {', '.join(missed[-5:])}: no variant trades those days." if missed else ""))
    summary_v2(con)
    return n


def summary_v2(con, mids=None):
    tr = con.execute("select * from paper_trades where mode=? order by entry_t", [V2]).df()
    done = tr[tr.exit_t.notna()]
    net = (done.pnl_usd - done.fees_usd + done.funding_usd) if len(done) else pd.Series(dtype=float)
    opn = [{"model": t.model, "coin": t.coin, "side": t.side, "size": t.size_bbl, "entry": t.entry, "sl": t.sl, "tp": t.tp,
            "px": (mids or {}).get(t.coin), "upnl": None if (mids or {}).get(t.coin) is None else (1 if t.side == "LONG" else -1) * ((mids or {})[t.coin] - t.entry) * t.size_bbl}
           for t in tr[tr.exit_t.isna()].itertuples()]
    eq = ACCOUNT_USDC + (float(net.sum()) if len(net) else 0.0)
    curve = [[str(t.exit_t)[:16], round(ACCOUNT_USDC + float(c), 2)] for t, c in zip(done.itertuples(), net.cumsum())] if len(done) else []
    rp = int(tr.reason.fillna("").str.endswith(REPLAY).sum()) if len(tr) else 0
    update_state(bot_v2={"mode": V2, "equity": round(eq, 2), "start": ACCOUNT_USDC, "n": int(len(done)), "wins": int((net > 0).sum()) if len(net) else 0, "replayed": rp,
                         "open": opn, "curve": curve[-400:], "rules": V2_RULES, "tick": now_utc().isoformat(timespec="seconds")})


def summary(con, mids=None):
    testnet_status()
    tr = con.execute("select * from paper_trades where mode=? order by entry_t", [MODE]).df()
    done = tr[tr.exit_t.notna()]
    net = (done.pnl_usd - done.fees_usd + done.funding_usd) if len(done) else pd.Series(dtype=float)
    opn = []
    for t in tr[tr.exit_t.isna()].itertuples():
        px = (mids or {}).get(t.coin)
        sign = 1 if t.side == "LONG" else -1
        opn.append({"model": t.model, "coin": t.coin, "side": t.side, "size": t.size_bbl, "entry": t.entry, "sl": t.sl, "tp": t.tp,
                    "px": px, "upnl": None if px is None else sign * (px - t.entry) * t.size_bbl, "since": str(t.entry_t)})
    eq = ACCOUNT_USDC + float(net.sum()) if len(net) else ACCOUNT_USDC
    curve = [[str(t.exit_t)[:16], round(ACCOUNT_USDC + float(c), 2)] for t, c in zip(done.itertuples(), net.cumsum())] if len(done) else []
    trades = [{"model": t.model, "day": str(t.day)[:10], "side": t.side, "size": t.size_bbl, "entry": t.entry, "exit": t.exit,
               "reason": t.reason, "net": round(float(t.pnl_usd - t.fees_usd + t.funding_usd), 2)} for t in done.itertuples()][-60:]
    s = {"mode": MODE, "equity": round(eq, 2), "start": ACCOUNT_USDC, "n": int(len(done)), "wins": int((net > 0).sum()) if len(net) else 0,
         "open": opn, "curve": curve[-400:], "trades": trades, "rules": {"lev": MAX_LEVERAGE, "size": [SIZE_MIN, SIZE_MAX], "sl_atr": SL_ATR, "tp_r": TP_R,
         "fee": TAKER_FEE}, "tick": now_utc().isoformat(timespec="seconds")}
    update_state(bot=s)
    return s


if __name__ == "__main__":
    from importlib import import_module
    c = connect()
    mids = import_module("01_market_data").load_hl_live(c)
    print(tick(c, mids))
