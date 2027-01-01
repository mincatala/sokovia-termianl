"""tradier_cap against a fake Tradier (no network, no real token). Run: python -m pytest research/tests/test_tradier_cap.py

Response shapes follow Tradier's market-data API as the engine already reads it (collector.mjs optScan) and its rate-limit
page: quotes.quote (list or one object), expirations.date (list, one string or null), options.option with a greeks object
(ORATS: delta gamma theta vega rho phi bid_iv mid_iv ask_iv smv_vol updated_at), history.day, symbols[].options,
calendar.days.day, headers X-Ratelimit-Available / X-Ratelimit-Expiry (ms), and over quota HTTP 400 with the plain-text
body «Quota Violation: Expires <ms>»."""
import datetime as dt
import http.server
import json
import logging
import math
import os
import sys
import threading
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokoresearch import tradier_cap as tc  # noqa: E402

KEY = "FAKEtok3n-NeverShow-9f8e7d"
UTC = dt.timezone.utc


class FakeClock:
    def __init__(self, t0):
        self.t = float(t0)
        self.slept = 0.0

    def time(self):
        return self.t

    def sleep(self, s):
        if s > 0:
            self.t += s
            self.slept += s


def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, T, iv, call):
    d1 = (math.log(S / K) + 0.5 * iv * iv * T) / (iv * math.sqrt(T))
    delta = _ncdf(d1) if call else _ncdf(d1) - 1
    gamma = math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi) / (S * iv * math.sqrt(T))
    return delta, gamma


def occ(root, exp, cp, K):
    return f"{root}{exp:%y%m%d}{cp}{int(round(K * 1000)):08d}"


class FakeTradier:
    """In-process Tradier: transport(method, url, headers, timeout) → (status, headers, body)."""

    def __init__(self, clock, day, spot=100.0, n_exp=3, iv_call=0.20, iv_put=0.20, oi=lambda K, cp: 1000.0,
                 extra_exp=None, calendar=None):
        self.clock, self.day, self.spot, self.n_exp = clock, day, spot, n_exp
        self.iv_call, self.iv_put, self.oi, self.extra_exp = iv_call, iv_put, oi, extra_exp or {}
        self.calendar = calendar
        self.calls, self.times, self.script = [], [], []  # script: list of (status, body, headers) served first
        self.seen_auth = set()

    def exps(self, sym):
        n = self.extra_exp.get(sym, self.n_exp)
        base = [7, 30, 90, 180, 365] + list(range(400, 400 + 30 * 40, 30))
        return [self.day + dt.timedelta(days=d) for d in base[:n]]

    def chain(self, sym, exp):
        T = (exp - self.day).days / 365
        out = []
        for K in np.arange(80, 121, 5.0):
            for call in (True, False):
                iv = self.iv_call if call else self.iv_put
                d, g = bs(self.spot, K, T, iv, call)
                o = {"symbol": occ(sym, exp, "C" if call else "P", K), "description": "x", "exch": "Z", "type": "option",
                     "last": 1.08, "change": None, "volume": 10 if K == 100 else 0, "open": None, "high": None, "low": None,
                     "close": None, "bid": 1.0, "ask": 1.1, "underlying": sym, "strike": float(K), "change_percentage": None,
                     "average_volume": 0, "last_volume": 1, "trade_date": 1767371400000, "prevclose": 1.0,
                     "bidsize": 5, "bidexch": "C", "bid_date": 1767371400000, "asksize": 7, "askexch": "C", "ask_date": 0,
                     "open_interest": self.oi(K, "C" if call else "P"), "contract_size": 100,
                     "expiration_date": exp.isoformat(), "expiration_type": "standard",
                     "option_type": "call" if call else "put", "root_symbol": sym + ("W" if sym == "SPX" else ""),
                     "greeks": {"delta": d, "gamma": g, "theta": -0.01, "vega": 0.1, "rho": 0.01, "phi": -0.01,
                                "bid_iv": iv - 0.01, "mid_iv": iv, "ask_iv": iv + 0.01, "smv_vol": iv,
                                "updated_at": "2027-01-04 20:00:00", "foo_new": 1.5}}
                out.append(o)
        out[0].pop("greeks")  # a contract without greeks → NaN
        return out

    def __call__(self, method, url, headers, timeout):
        self.times.append(self.clock.time())
        self.seen_auth.add(headers.get("Authorization"))
        u = urllib.parse.urlparse(url)
        path, q = u.path.split("/v1/")[-1], {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        self.calls.append((path, q))
        h = {"x-ratelimit-allowed": "120", "x-ratelimit-available": "100",
             "x-ratelimit-expiry": str(int((self.clock.time() // 60 + 1) * 60 * 1000))}
        if self.script:
            st, body, hh = self.script.pop(0)
            return st, {**h, **hh}, body
        if path == "markets/quotes":
            qs = [{"symbol": s, "last": self.spot, "bid": self.spot - 0.01, "ask": self.spot + 0.01, "prevclose": 99.0}
                  for s in q["symbols"].split(",")]
            return 200, h, json.dumps({"quotes": {"quote": qs[0] if len(qs) == 1 else qs}})
        if path == "markets/options/expirations":
            E = [e.isoformat() for e in self.exps(q["symbol"])]
            E = [(self.day - dt.timedelta(days=1)).isoformat()] + E  # an expired date the capture must skip
            return 200, h, json.dumps({"expirations": {"date": E}})
        if path == "markets/options/chains":
            return 200, h, json.dumps({"options": {"option": self.chain(q["symbol"], dt.date.fromisoformat(q["expiration"]))}})
        if path == "markets/options/lookup":
            syms = [o["symbol"] for e in self.exps(q["underlying"]) for o in self.chain(q["underlying"], e)]
            return 200, h, json.dumps({"symbols": [{"rootSymbol": q["underlying"], "options": syms}]})
        if path == "markets/history":
            if q["symbol"].endswith("00080000"):
                return 200, h, json.dumps({"history": None})
            days = [{"date": "2026-12-30", "open": 1, "high": 1.2, "low": 0.9, "close": 1.1, "volume": 12},
                    {"date": "2026-12-31", "open": 1.1, "high": 1.3, "low": 1.0, "close": 1.2, "volume": 0}]
            days = [d for d in days if d["date"] >= q.get("start", "")]
            return 200, h, json.dumps({"history": {"day": days[0] if len(days) == 1 else days} if days else None})
        if path == "markets/calendar":
            return 200, h, json.dumps({"calendar": {"month": int(q["month"]), "year": int(q["year"]), "days": {"day": self.calendar}}})
        if path == "markets/clock":
            return 200, h, json.dumps({"clock": {"date": self.day.isoformat(), "description": "Market is open from 09:30 to 16:00",
                                                 "state": "open", "timestamp": int(self.clock.time()), "next_change": "16:00",
                                                 "next_state": "postmarket"}})
        return 404, h, "not found"


MON = dt.datetime(2027, 1, 4, 20, 5, tzinfo=UTC)  # Monday 15:05 ET


def mk(tmp_path, t=MON, **kw):
    clock = FakeClock(t.timestamp())
    fake = FakeTradier(clock, tc.ny(t).date(), **kw)
    cl = tc.Client(key=KEY, eng=tmp_path, clock=clock, transport=fake)
    return clock, fake, cl


# ------------------------------------------------------------------------------------------------------ limiter
def test_limiter_never_more_than_30_in_any_minute(tmp_path):
    clock, fake, cl = mk(tmp_path)
    for _ in range(200):
        cl.get("markets/clock")
    ts = np.array(fake.times)
    worst = max(int(((ts >= t) & (ts < t + 60)).sum()) for t in ts)
    assert worst <= 30 and cl.n == 200
    assert ts[-1] - ts[0] >= 199 * 2 - 1e-6  # evenly spaced, 2 s apart


def test_limiter_configurable_and_burst_guard():
    c = FakeClock(0)
    lim = tc.Limiter(10, c)
    t = [lim.acquire() for _ in range(25)]
    assert max(sum(1 for y in t if x <= y < x + 60) for x in t) <= 10


def test_low_available_header_pauses_until_expiry(tmp_path):
    clock, fake, cl = mk(tmp_path)
    exp = clock.time() + 40
    fake.script = [(200, "{}", {"x-ratelimit-available": "5", "x-ratelimit-expiry": str(int(exp * 1000))})]
    cl.get("markets/clock")
    cl.get("markets/clock")
    assert fake.times[1] >= exp


# ------------------------------------------------------------------------------------------------------ errors
def test_quota_violation_400_waits_until_expires(tmp_path):
    clock, fake, cl = mk(tmp_path)
    exp = clock.time() + 45
    fake.script = [(400, f"Quota Violation: Expires {int(exp * 1000)}", {})]
    j = cl.get("markets/clock")
    assert j["clock"]["state"] == "open"
    assert fake.times[1] >= exp and cl.n == 2


def test_other_400_is_an_error_not_a_pause(tmp_path):
    clock, fake, cl = mk(tmp_path)
    fake.script = [(400, "Invalid Parameter: symbol", {})]
    with pytest.raises(tc.TradierError) as e:
        cl.get("markets/clock")
    assert e.value.status == 400 and cl.n == 1


def test_429_and_5xx_retry_then_succeed_401_is_fatal(tmp_path):
    clock, fake, cl = mk(tmp_path)
    fake.script = [(429, "", {}), (503, "busy", {}), (502, "", {})]
    assert cl.get("markets/clock")["clock"]
    assert cl.n == 4 and clock.slept >= 60
    fake.script = [(401, "Invalid Access Token", {})]
    with pytest.raises(tc.TradierError) as e:
        cl.get("markets/clock")
    assert e.value.fatal


def test_gives_up_after_tries(tmp_path):
    clock, fake, cl = mk(tmp_path)
    fake.script = [(500, "x", {})] * 10
    with pytest.raises(tc.TradierError):
        cl.get("markets/clock")
    assert cl.n == cl.tries


def test_plain_text_200_is_an_error(tmp_path):
    clock, fake, cl = mk(tmp_path)
    fake.script = [(200, "<html>maintenance</html>", {})]
    with pytest.raises(tc.TradierError):
        cl.get("markets/clock")


# ------------------------------------------------------------------------------------------------------ the token
def test_token_never_in_messages_logs_or_repr(tmp_path, caplog):
    clock, fake, cl = mk(tmp_path)
    echo = f"Authorization: Bearer {KEY} rejected ({KEY})"
    caplog.set_level(logging.DEBUG, logger="tradier_cap")
    msgs = []
    fake.script = [(500, echo, {})] * cl.tries
    with pytest.raises(tc.TradierError) as e:
        cl.get("markets/clock")
    msgs.append(str(e.value))
    fake.script = [(404, echo, {})]
    with pytest.raises(tc.TradierError) as e:
        cl.get("markets/clock")
    msgs.append(str(e.value))
    fake.script = [(200, "<p>" + echo, {})]
    with pytest.raises(tc.TradierError) as e:
        cl.get("markets/clock")
    msgs.append(str(e.value))

    def boom(*a):
        raise OSError("proxy said: Bearer " + KEY)

    cl2 = tc.Client(key=KEY, eng=tmp_path, clock=clock, transport=boom, tries=2)
    with pytest.raises(tc.TradierError) as e:
        cl2.get("markets/clock")
    msgs.append(str(e.value))
    tc.log.warning("direct log with the token %s", KEY)
    text = "\n".join(msgs + [r.getMessage() for r in caplog.records] + [repr(cl), repr(cl2)])
    assert KEY not in text and "***" in text
    assert fake.seen_auth == {"Bearer " + KEY}  # the header itself does reach the server


def test_key_from_config_or_env(tmp_path, monkeypatch):
    monkeypatch.delenv("TRADIER_KEY", raising=False)
    assert tc.load_key(tmp_path) == ""
    (tmp_path / "config.json").write_text(json.dumps({"tradierKey": KEY, "other": 1}), encoding="utf-8")
    assert tc.load_key(tmp_path) == KEY
    monkeypatch.setenv("TRADIER_KEY", "ENVKEY")
    assert tc.load_key(tmp_path) == "ENVKEY"
    with pytest.raises(tc.TradierError) as e:
        tc.Client(key="", eng=tmp_path / "none").get("markets/clock")
    assert e.value.fatal


# ------------------------------------------------------------------------------------------------------ capture
def test_capture_schema_budget_and_resume(tmp_path):
    clock, fake, cl = mk(tmp_path, extra_exp={"XLK": 20, "SPX": 6})
    st = tc.capture(tmp_path, "cierre", client=cl, subys=["SPY", "SPX", "XLK"])
    day = "2027-01-04"
    out = tmp_path / "db" / "optchain" / day / "cierre"
    # 1 quotes + SPY (1 + 3) + SPX (1 + 6, all expirations) + XLK (1 + 13 of 20)
    assert st["req"] == 1 + 4 + 7 + 14 == cl.n and not st["parcial"]
    assert (out / "_DONE.json").exists()
    exp_q = [q for p, q in fake.calls if p == "markets/options/expirations"]
    assert {q["symbol"]: q.get("includeAllRoots") for q in exp_q} == {"SPY": None, "SPX": "true", "XLK": None}
    t = pq.read_table(out / "SPY.parquet")
    names = t.column_names
    assert names[:len(tc.SCHEMA.names)] == tc.SCHEMA.names and "g_foo_new" in names
    for f in tc.SCHEMA:
        assert t.schema.field(f.name).type == f.type, f.name
    df = t.to_pandas()
    assert len(df) == 3 * 9 * 2 and df.symbol.is_unique
    assert df.expiry.min() >= dt.date(2027, 1, 4)  # the expired date was skipped
    assert (df.spot == 100).all() and set(df.cp) == {"C", "P"} and (df.pasada == "cierre").all()
    no_g = df[df.delta.isna()]
    assert len(no_g) == 3 and no_g.iv.isna().all() and no_g.greeks_updated_at.isna().all()
    assert df.change.isna().all() and df.ask_date.isna().all() and df.trade_date.notna().all()
    assert str(df.ts_captura.dt.tz) == "UTC"
    spx = pd.read_parquet(out / "SPX.parquet")
    assert set(spx["root"]) == {"SPXW"} and spx.expiry.nunique() == 6
    assert pd.read_parquet(out / "XLK.parquet").expiry.nunique() == 13
    log_line = json.loads((tmp_path / "db" / "optchain" / "capture_log.ndjson").read_text().splitlines()[-1])
    assert log_line["req"] == st["req"] and log_line["req_por_suby"]["XLK"] == 14
    # resume: everything is there, only nothing (not even quotes) is requested again
    n = cl.n
    st2 = tc.capture(tmp_path, "cierre", client=cl, subys=["SPY", "SPX", "XLK"])
    assert cl.n == n and st2["ya"] == ["SPY", "SPX", "XLK"]
    assert not list(out.glob("*.tmp*"))


def test_capture_budget_stops_cleanly_and_resumes(tmp_path):
    clock, fake, cl = mk(tmp_path)
    cl.max_req = 6
    st = tc.capture(tmp_path, "cierre", client=cl, subys=["SPY", "QQQ"])
    out = tmp_path / "db" / "optchain" / "2027-01-04" / "cierre"
    assert st["parcial"] and (out / "SPY.parquet").exists() and not (out / "QQQ.parquet").exists()
    assert not (out / "_DONE.json").exists()
    cl.max_req = None
    st = tc.capture(tmp_path, "cierre", client=cl, subys=["SPY", "QQQ"])
    assert st["ok"] == ["QQQ"] and (out / "_DONE.json").exists()


def test_full_universe_request_count(tmp_path):
    clock, fake, cl = mk(tmp_path, n_exp=20, extra_exp={s: 40 for s in tc.UNIV_A})
    st = tc.capture(tmp_path, "cierre", client=cl)
    assert st["req"] == 1 + len(tc.UNIV_A) * 41 + len(tc.UNIV_B) * 14
    assert st["secs"] >= (st["req"] - 1) * 2  # ≤ 30 a minute


def test_lock_blocks_a_second_capture(tmp_path):
    clock, fake, cl = mk(tmp_path)
    with tc.Lock(tmp_path) as lk:
        assert lk.held
        assert tc.capture(tmp_path, "pre", client=cl, subys=["SPY"]) == {"pasada": "pre", "skipped": "locked"}
    assert cl.n == 0
    assert not (tmp_path / "db" / "optchain" / ".lock").exists()


# ------------------------------------------------------------------------------------------------------ schedule
def T(y, m, d, h, mi=0):
    return dt.datetime(y, m, d, h, mi, tzinfo=UTC)


def test_should_run_windows_without_zoneinfo(tmp_path):
    e = tmp_path
    assert tc.should_run(T(2027, 1, 4, 20), e) == "cierre"          # 15:00 EST
    assert tc.should_run(T(2027, 1, 4, 21), e) == "cierre"          # 16:00 EST
    assert tc.should_run(T(2027, 1, 4, 22), e) is None              # 17:00
    assert tc.should_run(T(2027, 1, 4, 13), e) == "pre"             # 08:00 EST
    assert tc.should_run(T(2027, 1, 4, 14), e) == "pre"             # 09:00 EST (window to 09:25)
    assert tc.should_run(T(2027, 1, 4, 14, 30), e) is None          # 09:30 open
    assert tc.should_run(T(2027, 1, 4, 14, 20), e) == "pre"         # 09:20 EST
    assert tc.should_run(T(2027, 1, 4, 18), e) is None              # 13:00, intradia off
    assert tc.should_run(T(2027, 1, 1, 20), e) is None              # New Year's Day
    assert tc.should_run(T(2027, 1, 2, 20), e) is None              # Saturday
    assert tc.should_run(T(2027, 3, 26, 19), e) is None             # Good Friday 2027
    assert tc.should_run(T(2027, 7, 6, 19), e) == "cierre"          # 15:00 EDT
    assert tc.should_run(T(2027, 7, 6, 20), e) == "cierre"          # 16:00 EDT
    assert tc.should_run(T(2027, 3, 15, 19), e) == "cierre"         # after the US switch, before Europe's
    assert tc.should_run(T(2027, 11, 26, 17, 30), e) == "cierre"    # day after Thanksgiving, 12:30 EST (13:00 close)
    assert tc.should_run(T(2027, 11, 26, 20), e) is None
    d = e / "db" / "optchain" / "2027-01-04" / "cierre"
    d.mkdir(parents=True)
    (d / "_DONE.json").write_text("{}")
    assert tc.should_run(T(2027, 1, 4, 21), e) is None              # not repeated
    assert tc.plan(T(2027, 1, 4, 21), e)[1].startswith("cierre 2027-01-04 already done")


def test_should_run_intradia_optional(tmp_path, monkeypatch):
    assert tc.should_run(T(2027, 1, 4, 17), tmp_path) is None
    monkeypatch.setenv("SOKO_TRADIER_INTRADIA", "1")
    assert tc.should_run(T(2027, 1, 4, 17), tmp_path) == "intradia"  # 12:00 EST
    clock, fake, cl = mk(tmp_path, t=T(2027, 1, 4, 17))
    st = tc.capture(tmp_path, "intradia", client=cl)
    assert st["pasada"] == "intradia_12" and set(st["ok"]) == set(tc.INTRADIA)
    assert tc.should_run(T(2027, 1, 4, 17, 30), tmp_path) is None
    assert tc.should_run(T(2027, 1, 4, 18), tmp_path) == "intradia"


def test_should_run_uses_tradier_calendar_and_caches_it(tmp_path):
    cal = [{"date": "2027-01-04", "status": "closed", "description": "Market is closed"},
           {"date": "2027-01-05", "status": "open", "description": "Market is open",
            "premarket": {"start": "07:00", "end": "09:24"}, "open": {"start": "09:30", "end": "13:00"},
            "postmarket": {"start": "13:00", "end": "17:00"}}]
    clock, fake, cl = mk(tmp_path, calendar=cal)
    assert tc.should_run(T(2027, 1, 4, 20), tmp_path, cl) is None
    assert tc.should_run(T(2027, 1, 5, 17), tmp_path, cl) == "cierre"   # 12:00 EST, 13:00 close
    assert tc.should_run(T(2027, 1, 5, 20), tmp_path, cl) is None
    assert [p for p, _ in fake.calls] == ["markets/calendar"]             # one request, then the cache


def test_et_offset_edges():
    assert tc.et_offset(dt.datetime(2027, 3, 14, 6, 59)) == -5 and tc.et_offset(dt.datetime(2027, 3, 14, 7)) == -4
    assert tc.et_offset(dt.datetime(2027, 11, 7, 5, 59)) == -4 and tc.et_offset(dt.datetime(2027, 11, 7, 6)) == -5
    assert dt.date(2027, 6, 18) in tc.nyse_holidays(2027)      # Juneteenth on a Saturday → Friday
    assert dt.date(2021, 12, 31) not in tc.nyse_holidays(2022)  # NYSE does not move a Saturday New Year


# ------------------------------------------------------------------------------------------------------ derived
def _two_days(tmp_path, **kw):
    clock, fake, cl = mk(tmp_path, **kw)
    tc.capture(tmp_path, "cierre", client=cl, subys=["SPY"])
    t2 = T(2027, 1, 5, 13, 30)  # next session 08:30 EST, OI +200 on calls
    clock.t = t2.timestamp()  # same listed contracts (fake.day stays the listing day)
    old = fake.oi
    fake.oi = lambda K, cp: old(K, cp) + (200.0 if cp == "C" else 0.0)
    tc.capture(tmp_path, "pre", client=cl, subys=["SPY"])
    return clock, fake, cl


def test_build_derived_tables(tmp_path):
    _two_days(tmp_path)
    meta = tc.build(tmp_path)
    assert {m["nombre"] for m in meta} == set(tc.TABLAS)
    for m in meta:
        assert m["carpeta"].startswith("6 Opciones/Tradier/") and m["pais"] == "US" and Path(m["parquet"]).exists()
        assert set(m) >= {"nombre", "pais", "clase", "carpeta", "fuente", "freq", "desc", "parquet"}
    R = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_resumen_diario.parquet")
    r = R[R.dia == "2027-01-04"].iloc[0]
    assert len(R) == 1  # the pre snapshot is never a day's base
    assert abs(r.iv_atm_30d - 0.20) < 1e-9 and abs(r.iv_atm_7d - 0.20) < 1e-9 and abs(r.iv_atm_90d - 0.20) < 1e-9
    assert abs(r.skew_25d_30d) < 0.01
    assert r.vol_calls == 30 and r.vol_puts == 30 and r.put_call_vol == 1
    assert r.oi_calls == 27000 and r.put_call_oi == 1
    S = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_superficie_iv.parquet")
    assert set(S.delta_bucket) == set(tc.DELTA_B) and set(S.dte) == set(tc.DTE_B)
    s = S[(S.dte == 30)].set_index("delta_bucket").iv
    assert s.notna().all() and (abs(s - 0.2) < 1e-9).all()
    assert S[S.dte == 365].iv.isna().all()  # past the last listed expiry (90 d): not extrapolated
    F = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_flow.parquet")
    assert len(F) == 6 and (F.volume == 10).all()
    fc, fp = F[F.cp == "C"], F[F.cp == "P"]
    assert (fc.d_oi == 200).all() and (fp.d_oi == 0).all() and (F.oi_next_fuente == "pre").all()
    assert (F.tk_oi_next > F.ts_captura).all()  # ΔOI is known only at the next session's snapshot
    assert (F.lado == "buy").all() and (abs(F.vol_oi - 0.01) < 1e-12).all()


def test_skew_and_gex_by_hand(tmp_path):
    clock, fake, cl = mk(tmp_path, n_exp=2, iv_call=0.18, iv_put=0.26)
    tc.capture(tmp_path, "cierre", client=cl, subys=["QQQ"])
    tc.build(tmp_path)
    r = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_resumen_diario.parquet").iloc[0]
    assert abs(r.skew_25d_30d - 0.08) < 1e-9
    G = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_gex_strike.parquet").set_index("strike")
    df = pd.read_parquet(tmp_path / "db" / "optchain" / "2027-01-04" / "cierre" / "QQQ.parquet")
    k = df[df.strike == 105.0].dropna(subset=["gamma"])
    gc = sum(k[k.cp == "C"].gamma * k[k.cp == "C"].open_interest) * 100 * 100 ** 2 * 0.01
    gp = sum(k[k.cp == "P"].gamma * k[k.cp == "P"].open_interest) * 100 * 100 ** 2 * 0.01
    assert abs(G.loc[105.0, "gex_calls"] - gc) < 1e-6 and abs(G.loc[105.0, "gex_dealer"] - (gp - gc)) < 1e-6
    assert abs(r.gex_dealer_total - G.gex_dealer.sum()) < 1e-6


def test_build_is_cached_and_redone_when_next_day_arrives(tmp_path):
    clock, fake, cl = mk(tmp_path)
    tc.capture(tmp_path, "cierre", client=cl, subys=["SPY"])
    tc.build(tmp_path)
    F = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_flow.parquet")
    assert F.oi_next.isna().all()
    sig = tmp_path / "db" / "optchain" / "_deriv" / "2027-01-04" / "_sig.json"
    m0 = sig.stat().st_mtime_ns
    tc.build(tmp_path)
    assert sig.stat().st_mtime_ns == m0  # nothing changed → cache
    t2 = T(2027, 1, 5, 13, 30)
    clock.t = t2.timestamp()
    tc.capture(tmp_path, "pre", client=cl, subys=["SPY"])
    tc.build(tmp_path)
    F = pd.read_parquet(tmp_path / "db" / "tablas" / "opt_flow.parquet")
    assert F[F.dia == "2027-01-04"].oi_next.notna().all()


def test_cadenas_recientes(tmp_path):
    _two_days(tmp_path)
    c = tc.cadenas_recientes(tmp_path, n=20)
    assert [p for p, _ in c] == ["6 Opciones/Tradier/cadenas/SPY/2027-01-04.csv"]
    assert len(c[0][1]) == 54


# ------------------------------------------------------------------------------------------------------ backfill
def test_backfill_resumes_without_duplicates(tmp_path):
    clock, fake, cl = mk(tmp_path)
    r = tc.backfill_history(tmp_path, ("SPY",), max_req=10, client=cl)
    assert r["req"] == 10  # 1 quotes + 1 lookup + 8 histories
    H = pd.read_parquet(tmp_path / "db" / "optchain" / "history" / "SPY.parquet")
    assert H.solo_vivos.all() and (H.volume > 0).all() and not H.duplicated(["symbol", "date"]).any()
    first = set(H.symbol)
    # nearest the money first
    assert all(abs(tc.parse_occ(s)["strike"] - 100) <= 5 for s in first)
    r = tc.backfill_history(tmp_path, ("SPY",), max_req=200, client=cl)
    H2 = pd.read_parquet(tmp_path / "db" / "optchain" / "history" / "SPY.parquet")
    assert first <= set(H2.symbol) and not H2.duplicated(["symbol", "date"]).any()
    hist_syms = [q["symbol"] for p, q in fake.calls if p == "markets/history"]
    assert len(hist_syms) == len(set(hist_syms))  # a contract tried today is not asked again
    n = cl.n
    tc.backfill_history(tmp_path, ("SPY",), max_req=200, client=cl)
    assert cl.n - n <= 2  # only the quote/lookup, every contract already tried today


def test_backfill_uses_saved_chain_when_there_is_one(tmp_path):
    clock, fake, cl = mk(tmp_path)
    tc.capture(tmp_path, "cierre", client=cl, subys=["SPY"])
    fake.calls.clear()
    tc.backfill_history(tmp_path, ("SPY",), max_req=5, client=cl)
    assert {p for p, _ in fake.calls} == {"markets/history"}


# ------------------------------------------------------------------------------------------------------ real HTTP
class _H(http.server.BaseHTTPRequestHandler):
    hits = []

    def do_GET(self):
        _H.hits.append((self.path, self.headers.get("Authorization")))
        if len(_H.hits) == 1:
            body, st = f"Quota Violation: Expires {int((__import__('time').time() + 1) * 1000)}", 400
        else:
            body, st = json.dumps({"clock": {"state": "closed"}}), 200
        b = body.encode()
        self.send_response(st)
        self.send_header("X-Ratelimit-Available", "110")
        self.send_header("X-Ratelimit-Expiry", "0")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


def test_urllib_transport_against_a_local_server(tmp_path, monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    srv = http.server.HTTPServer(("127.0.0.1", 0), _H)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        cl = tc.Client(key=KEY, eng=tmp_path, base=f"http://127.0.0.1:{srv.server_port}/v1/", per_min=600)
        assert cl.get("markets/clock")["clock"]["state"] == "closed"
        assert len(_H.hits) == 2 and _H.hits[1] == ("/v1/markets/clock", "Bearer " + KEY)
    finally:
        srv.shutdown()


def test_cli_plan_runs_without_key(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tc, "ENGINE", tmp_path)
    assert tc.main(["plan"]) == 0
    assert "pasada" in capsys.readouterr().out
    assert KEY not in (tmp_path / "db" / "optchain" / "tradier_cap.log").read_text(encoding="utf-8")
