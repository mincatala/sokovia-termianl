"""Tradier option chains for backtests: own snapshots, live-contract history and derived tables (A3, junta «datos-pc»).

Separate from collector.mjs on purpose (the artifact is not touched). It shares Pau's Tradier token with the engine's
options scanner, so it is gentle: a global limiter of <= 30 requests a minute (the scanner uses <= 60, Tradier allows
120 per token), it reads X-Ratelimit-Available / X-Ratelimit-Expiry, and it treats HTTP 400 «Quota Violation: Expires
<ms>» (Tradier's over-quota answer, not a 429) as a pause until that moment.

The token is read on the PC from <engine>/config.json field `tradierKey` (or the environment variable TRADIER_KEY). It is
never printed, logged or put into an exception: every message goes through `_mask`.

    python -m sokoresearch.tradier_cap capture cierre|pre|intradia [SPY,QQQ,...]
    python -m sokoresearch.tradier_cap auto                  # from the hourly task: runs the pass that is due, if any
    python -m sokoresearch.tradier_cap backfill [SPY QQQ] [--max-req 600]
    python -m sokoresearch.tradier_cap build                 # derived tables → <engine>/db/tablas/opt_*.parquet
    python -m sokoresearch.tradier_cap plan                  # what `auto` would do now, without calling Tradier

Files (all under <engine>/db/optchain/, never in the repo):
    <day>/<pasada>/<SUBY>.parquet     one row per contract and snapshot (day = New York date; pasada cierre | pre |
                                      intradia_<HH>); written atomically; a pass that stops half way resumes by underlying
    <day>/<pasada>/_DONE.json         the pass finished (requests, rows, failures)
    history/<SUBY>.parquet            daily OHLCV of contracts that were alive when backfilled (Tradier has no history of
                                      expired contracts: survivorship bias, column solo_vivos = True)
    capture_log.ndjson                one line per pass: requests, rows, failures, seconds
    ajustes.json (optional)           {"rate_per_min": 30, "reserve": 20, "intradia": false, "max_req": 1500}
    .lock                             only one capture / backfill at a time

Point in time: ts_captura is the time the snapshot was taken (UTC). Tradier's open_interest is the previous session's
(OCC updates it overnight), so the OI added on day t is only known from the next session's snapshot (pass `pre`, 08:00-09:25
ET). Greeks and IVs come from ORATS and update about once an hour from ~10:15 ET: greeks_updated_at says how old they are.
"""
import datetime as dt
import json
import logging
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

try:
    from . import paths as _paths
    ENGINE = _paths.ENGINE
except Exception:  # run as a plain script
    ENGINE = Path(os.environ.get("SOKO_ENGINE") or Path.home() / ".terminal-geomacro")

BASE = os.environ.get("TRADIER_BASE", "https://api.tradier.com/v1/")

UNIV_A = ["SPY", "QQQ", "IWM", "SPX", "NDX", "VIX"]          # every expiration
UNIV_B = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "XLRE", "XLC", "SMH", "TLT", "IEF", "HYG",
          "LQD", "GLD", "SLV", "USO", "UNG", "EEM", "FXI", "EWZ", "EWJ", "KRE", "ARKK"]   # <= 13 nearest expirations
B_MAX_EXP = 13
ALL_ROOTS = {"SPX", "NDX", "VIX"}                             # SPXW, NDXP, VIXW share the underlying
INTRADIA = ["SPY", "QQQ", "SPX"]                             # optional hourly pass, 5 nearest expirations
INTRADIA_EXP = 5
PASADAS = ("cierre", "pre", "intradia")

DEFAULTS = {"rate_per_min": 30, "reserve": 20, "intradia": False, "max_req": 1500, "timeout": 20, "tries": 5}

log = logging.getLogger("tradier_cap")


# --------------------------------------------------------------------------------------------------------------------
# secrets: read, never shown
_SECRETS = set()


def _mask(s):
    """Remove the token (and any Bearer header) from a text before it is logged or raised."""
    s = str(s)
    for k in _SECRETS:
        if k:
            s = s.replace(k, "***")
    return re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+", r"\1***", s)


class _MaskFilter(logging.Filter):
    def filter(self, record):
        record.msg = _mask(record.getMessage())
        record.args = ()
        return True


log.addFilter(_MaskFilter())


def load_key(eng=ENGINE):
    """TRADIER_KEY from the environment, else tradierKey from <engine>/config.json. Returns '' when there is none."""
    k = os.environ.get("TRADIER_KEY", "").strip()
    if not k:
        try:
            k = str(json.loads((Path(eng) / "config.json").read_text(encoding="utf-8-sig")).get("tradierKey") or "").strip()
        except Exception:
            k = ""
    if k:
        _SECRETS.add(k)
    return k


class TradierError(Exception):
    def __init__(self, msg, status=None, fatal=False):
        super().__init__(_mask(msg))
        self.status, self.fatal = status, fatal


class QuotaExhausted(TradierError):
    """The pass's own request budget is used up (not Tradier's quota)."""


# --------------------------------------------------------------------------------------------------------------------
# clock and transport (both injectable, so the tests use a fake clock and a fake server)
class Clock:
    def time(self):
        return time.time()

    def sleep(self, s):
        if s > 0:
            time.sleep(s)


def _urllib_transport(method, url, headers, timeout):
    req = urllib.request.Request(url, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            pass
        return e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, body


class Limiter:
    """At most `per_min` requests in any 60-second window: a token bucket of capacity 1 refilled every 60/per_min s
    (so requests are evenly spaced) plus a sliding-window log as a hard guard. `pause_until` holds everything."""

    def __init__(self, per_min=30, clock=None):
        self.per_min, self.clock = max(1, int(per_min)), clock or Clock()
        self.gap = 60.0 / self.per_min
        self.sent = []
        self.next_ok = 0.0
        self.pause_until = 0.0

    def acquire(self):
        while True:
            now = self.clock.time()
            self.sent = [t for t in self.sent if t > now - 60.0]
            wait = max(self.next_ok - now, self.pause_until - now, 0.0)
            if len(self.sent) >= self.per_min:
                wait = max(wait, self.sent[0] + 60.0 - now + 1e-6)
            if wait <= 0:
                self.sent.append(now)
                self.next_ok = now + self.gap
                return now
            self.clock.sleep(wait)

    def pause(self, until):
        self.pause_until = max(self.pause_until, until)


_QUOTA = re.compile(r"quota\s+violation", re.I)
_EXPIRES = re.compile(r"expires\D{0,5}(\d{10,13})", re.I)


class Client:
    """GET-only client for Tradier market data. Counts its requests (self.n) and can be capped (self.max_req)."""

    def __init__(self, key=None, eng=ENGINE, per_min=None, reserve=None, clock=None, transport=None, base=None,
                 timeout=None, tries=None, max_req=None):
        cfg = ajustes(eng)
        self._key = key if key is not None else load_key(eng)
        if self._key:
            _SECRETS.add(self._key)
        self.clock = clock or Clock()
        self.lim = Limiter(per_min or cfg["rate_per_min"], self.clock)
        self.reserve = cfg["reserve"] if reserve is None else reserve
        self.transport = transport or _urllib_transport
        self.base = (base or BASE).rstrip("/") + "/"
        self.timeout, self.tries = timeout or cfg["timeout"], tries or cfg["tries"]
        self.max_req, self.n, self.last_headers = max_req, 0, {}

    def __repr__(self):
        return f"<tradier_cap.Client n={self.n} key={'set' if self._key else 'missing'}>"

    def get(self, path, **params):
        if not self._key:
            raise TradierError("no Tradier token (tradierKey in config.json or TRADIER_KEY)", fatal=True)
        q = urllib.parse.urlencode({k: (str(v).lower() if isinstance(v, bool) else v) for k, v in params.items() if v is not None})
        url = self.base + path.lstrip("/") + ("?" + q if q else "")
        hdr = {"Authorization": "Bearer " + self._key, "Accept": "application/json", "User-Agent": "sokovia-research/1.0"}
        last = "?"
        for a in range(self.tries):
            if self.max_req is not None and self.n >= self.max_req:
                raise QuotaExhausted(f"request budget of {self.max_req} used")
            self.lim.acquire()
            self.n += 1
            try:
                st, h, body = self.transport("GET", url, hdr, self.timeout)
            except Exception as e:  # timeout, DNS, reset: never carries the header, but mask anyway
                last = f"{type(e).__name__}: {_mask(e)}"
                log.warning("tradier %s network error (%s), retry %d", path, last, a + 1)
                self.clock.sleep(min(60, 3 * 2 ** a))
                continue
            self.last_headers = h
            now = self.clock.time()
            try:
                av, ex = float(h.get("x-ratelimit-available", "nan")), float(h.get("x-ratelimit-expiry", "nan")) / 1000
            except ValueError:
                av, ex = math.nan, math.nan
            if av == av and ex == ex and av < self.reserve and ex > now:
                log.info("tradier X-Ratelimit-Available %d < %d: pause %.0f s", av, self.reserve, ex - now + 1)
                self.lim.pause(ex + 1)
            if st == 200:
                if re.match(r"^\s*<", body or ""):
                    raise TradierError(f"{path}: not JSON ({_mask(body[:60])})", st)
                try:
                    return json.loads(body) if body.strip() else {}
                except ValueError:
                    raise TradierError(f"{path}: not JSON ({_mask(body[:60])})", st) from None
            if st == 400 and _QUOTA.search(body or ""):
                m = _EXPIRES.search(body)
                until = (int(m.group(1)) / (1000 if len(m.group(1)) == 13 else 1)) if m else now + 65
                until = min(max(until, now + 1), now + 600)
                log.warning("tradier quota violation: pause %.0f s", until - now + 1)
                self.lim.pause(until + 1)
                last = "400 Quota Violation"
                continue
            if st in (401, 403):
                raise TradierError(f"HTTP {st} {path} (token rejected or no market-data access)", st, fatal=True)
            if st == 429:
                until = ex if ex == ex and ex > now else now + 65
                log.warning("tradier 429: pause %.0f s", until - now + 1)
                self.lim.pause(until + 1)
                last = "429"
                continue
            if st >= 500:
                last = f"HTTP {st}"
                log.warning("tradier %s HTTP %d, retry %d", path, st, a + 1)
                self.clock.sleep(min(120, 5 * 2 ** a))
                continue
            raise TradierError(f"HTTP {st} {path}: {_mask((body or '')[:120])}", st)
        raise TradierError(f"{path}: gave up after {self.tries} tries ({last})")


def _arr(x):
    """Tradier returns a list, a single object, null or the string "null" for the same field."""
    return [] if x is None or x == "null" else x if isinstance(x, list) else [x]


def _d(x):
    return x if isinstance(x, dict) else {}


# --------------------------------------------------------------------------------------------------------------------
# settings, folders, lock
def ajustes(eng=ENGINE):
    c = dict(DEFAULTS)
    try:
        c.update(json.loads((Path(eng) / "db" / "optchain" / "ajustes.json").read_text(encoding="utf-8-sig")))
    except Exception:
        pass
    if os.environ.get("SOKO_TRADIER_INTRADIA"):
        c["intradia"] = os.environ["SOKO_TRADIER_INTRADIA"] not in ("0", "false", "")
    return c


def root(eng=ENGINE):
    return Path(eng) / "db" / "optchain"


class Lock:
    """<engine>/db/optchain/.lock, created exclusively. A lock older than `stale` seconds is taken over (a crash)."""

    def __init__(self, eng=ENGINE, stale=3 * 3600):
        self.p, self.stale, self.held = root(eng) / ".lock", stale, False

    def __enter__(self):
        self.p.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, json.dumps({"pid": os.getpid(), "t": time.time()}).encode())
                os.close(fd)
                self.held = True
                return self
            except FileExistsError:
                try:
                    age = time.time() - self.p.stat().st_mtime
                except FileNotFoundError:
                    continue
                if age > self.stale:
                    try:
                        self.p.unlink()
                    except OSError:
                        pass
                    continue
                return self
        return self

    def __exit__(self, *a):
        if self.held:
            try:
                self.p.unlink()
            except OSError:
                pass


def _write_parquet(df, path, schema=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    t = pa.Table.from_pandas(df, schema=schema, preserve_index=False)
    pq.write_table(t, tmp, compression="zstd")
    os.replace(tmp, path)


def _write_json(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


# --------------------------------------------------------------------------------------------------------------------
# New York time without zoneinfo (Windows may lack tzdata). Same rules as oil-quant-satellite/oq_common.py.
def _nth(year, month, weekday, n):
    if n > 0:
        d = dt.date(year, month, 1)
        d += dt.timedelta(days=(weekday - d.weekday()) % 7)
        return d + dt.timedelta(weeks=n - 1)
    d = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def et_offset(t_utc):
    """-4 from the 2nd Sunday of March 02:00 to the 1st Sunday of November 02:00 New York time, else -5."""
    t = t_utc.replace(tzinfo=None)
    start = dt.datetime.combine(_nth(t.year, 3, 6, 2), dt.time(7))
    end = dt.datetime.combine(_nth(t.year, 11, 6, 1), dt.time(6))
    return -4 if start <= t < end else -5


def ny(t_utc):
    t = t_utc.astimezone(dt.timezone.utc).replace(tzinfo=None) if t_utc.tzinfo else t_utc
    return t + dt.timedelta(hours=et_offset(t))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    return dt.date(y, (h + l_ - 7 * m + 114) // 31, (h + l_ - 7 * m + 114) % 31 + 1)


def _obs(d):
    return d - dt.timedelta(days=1) if d.weekday() == 5 else d + dt.timedelta(days=1) if d.weekday() == 6 else d


def nyse_holidays(y):
    """NYSE full closures (rules, used when Tradier's calendar is not available). New Year's on a Saturday is not
    moved to Friday 31 Dec."""
    h = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - dt.timedelta(days=2), _nth(y, 5, 0, -1),
         _obs(dt.date(y, 7, 4)), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4), _obs(dt.date(y, 12, 25))}
    if dt.date(y, 1, 1).weekday() != 5:
        h.add(_obs(dt.date(y, 1, 1)))
    if y >= 2022:
        h.add(_obs(dt.date(y, 6, 19)))
    return h


def _early_close(d):
    """13:00 ET closes by rule: 3 July (if a weekday and not the holiday), day after Thanksgiving, 24 December."""
    return d == _nth(d.year, 11, 3, 4) + dt.timedelta(days=1) or (d.month, d.day) in ((12, 24), (7, 3))


def _rule_day(d):
    if d.weekday() >= 5 or d in nyse_holidays(d.year):
        return {"open": False}
    return {"open": True, "close": (13, 0) if _early_close(d) else (16, 0)}


def market_day(d, eng=ENGINE, client=None):
    """{'open': bool, 'close': (h, m)} for a New York date. Tradier markets/calendar (cached per month in
    db/optchain/_calendar/<YYYY-MM>.json, one request a month) when a client is given, else the NYSE rules."""
    f = root(eng) / "_calendar" / f"{d:%Y-%m}.json"
    cal = None
    if f.exists():
        try:
            cal = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            cal = None
    if cal is None and client is not None:
        try:
            j = client.get("markets/calendar", month=d.month, year=d.year)
            cal = {}
            for x in _arr(_d(_d(j.get("calendar")).get("days")).get("day")):
                o = _d(x.get("open"))
                cal[x.get("date")] = {"status": x.get("status"), "end": o.get("end")}
            if cal:
                _write_json(cal, f)
        except TradierError as e:
            log.warning("calendar not available (%s): NYSE rules", e)
            cal = None
    x = (cal or {}).get(d.isoformat())
    if not x:
        return _rule_day(d)
    if x.get("status") != "open":
        return {"open": False}
    try:
        h, m = (int(v) for v in str(x.get("end") or "16:00").split(":")[:2])
    except ValueError:
        h, m = 16, 0
    return {"open": True, "close": (h, m)}


def next_trading_day(d, eng=ENGINE):
    d += dt.timedelta(days=1)
    while not market_day(d, eng)["open"]:
        d += dt.timedelta(days=1)
    return d


# --------------------------------------------------------------------------------------------------------------------
# which pass is due
def _done(eng, day, pasada):
    return (root(eng) / day / pasada / "_DONE.json").exists()


def plan(now_utc=None, eng=ENGINE, client=None):
    """(pasada or None, reason). The hourly task runs on the hour in Madrid, so each window holds one or two slots.
    cierre: 15:00-16:30 ET (close-60 .. close+30 on early-close days); pre: 08:00-09:25 ET; intradia (off by default,
    ajustes.json "intradia": true): on the hour 11:00-14:00 ET, folder intradia_<HH>. A pass done today is not repeated."""
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    t = ny(now_utc)
    d, hm = t.date(), t.hour * 60 + t.minute
    md = market_day(d, eng, client)
    if not md["open"]:
        return None, f"{d} is not a trading day in New York"
    day = d.isoformat()
    close = md["close"][0] * 60 + md["close"][1]
    if close - 60 <= hm <= close + 30:
        return (None, f"cierre {day} already done") if _done(eng, day, "cierre") else ("cierre", f"close window ({t:%H:%M} ET)")
    if 8 * 60 <= hm <= 9 * 60 + 25:
        return (None, f"pre {day} already done") if _done(eng, day, "pre") else ("pre", f"pre-open window ({t:%H:%M} ET)")
    if ajustes(eng)["intradia"] and 11 * 60 <= hm < 14 * 60 + 30 and hm < close - 60:
        p = f"intradia_{t.hour:02d}"
        return (None, f"{p} {day} already done") if _done(eng, day, p) else ("intradia", f"hourly pass ({t:%H:%M} ET)")
    return None, f"nothing due at {t:%H:%M} ET"


def should_run(now_utc=None, eng=ENGINE, client=None):
    return plan(now_utc, eng, client)[0]


# --------------------------------------------------------------------------------------------------------------------
# snapshot schema
_F = pa.float64()
_TS = pa.timestamp("ms", tz="UTC")
SCHEMA = pa.schema([
    ("ts_captura", _TS), ("dia", pa.string()), ("pasada", pa.string()), ("underlying", pa.string()), ("spot", _F),
    ("symbol", pa.string()), ("root", pa.string()), ("expiry", pa.date32()), ("dte", pa.int32()),
    ("expiration_type", pa.string()), ("strike", _F), ("cp", pa.string()),
    ("bid", _F), ("ask", _F), ("last", _F), ("bidsize", _F), ("asksize", _F), ("volume", _F), ("open_interest", _F),
    ("change", _F), ("change_percentage", _F), ("open", _F), ("high", _F), ("low", _F), ("close", _F),
    ("prevclose", _F), ("last_volume", _F), ("contract_size", _F),
    ("trade_date", _TS), ("bid_date", _TS), ("ask_date", _TS),
    ("iv", _F), ("bid_iv", _F), ("ask_iv", _F), ("smv_vol", _F),
    ("delta", _F), ("gamma", _F), ("theta", _F), ("vega", _F), ("rho", _F), ("phi", _F),
    ("greeks_updated_at", pa.string()), ("src", pa.string()),
])
_NUM = [f.name for f in SCHEMA if f.type == _F and f.name not in ("spot", "strike")]
_GREEK = {"mid_iv": "iv", "bid_iv": "bid_iv", "ask_iv": "ask_iv", "smv_vol": "smv_vol", "delta": "delta", "gamma": "gamma",
          "theta": "theta", "vega": "vega", "rho": "rho", "phi": "phi", "updated_at": "greeks_updated_at"}
_OPT_NUM = ["bid", "ask", "last", "bidsize", "asksize", "volume", "open_interest", "change", "change_percentage", "open",
            "high", "low", "close", "prevclose", "last_volume", "contract_size"]


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else math.nan
    except (TypeError, ValueError):
        return math.nan


def _ms(x):
    v = _f(x)
    return pd.Timestamp(int(v), unit="ms", tz="UTC") if v == v and v > 0 else pd.NaT


def option_rows(opts, underlying, spot, ts, day, pasada):
    """Tradier option dicts → rows of SCHEMA. Missing fields are NaN; greek keys Tradier adds later go to g_<key>."""
    d0 = dt.date.fromisoformat(day)
    rows = []
    for o in opts:
        try:
            exp = dt.date.fromisoformat(str(o.get("expiration_date"))[:10])
        except ValueError:
            continue
        r = {"ts_captura": ts, "dia": day, "pasada": pasada, "underlying": underlying, "spot": spot,
             "symbol": o.get("symbol"), "root": o.get("root_symbol") or underlying, "expiry": exp, "dte": (exp - d0).days,
             "expiration_type": o.get("expiration_type"), "strike": _f(o.get("strike")),
             "cp": {"call": "C", "put": "P"}.get(str(o.get("option_type")).lower()),
             "trade_date": _ms(o.get("trade_date")), "bid_date": _ms(o.get("bid_date")), "ask_date": _ms(o.get("ask_date")),
             "greeks_updated_at": None, "src": "tradier"}
        for k in _OPT_NUM:
            r[k] = _f(o.get(k))
        g = _d(o.get("greeks"))
        for k, v in g.items():
            c = _GREEK.get(k)
            if c == "greeks_updated_at":
                r[c] = None if v is None else str(v)
            elif c:
                r[c] = _f(v)
            else:
                r["g_" + re.sub(r"\W", "_", str(k))] = _f(v) if not isinstance(v, str) else v
        rows.append(r)
    return rows


def rows_frame(rows):
    """DataFrame + pyarrow schema (SCHEMA plus any g_* extras) so every file has the same types."""
    df = pd.DataFrame(rows)
    fields = list(SCHEMA)
    for c in df.columns:
        if c not in SCHEMA.names:
            fields.append(pa.field(c, pa.string() if df[c].map(lambda v: isinstance(v, str)).any() else _F))
    for f in fields:
        if f.name not in df.columns:
            df[f.name] = None
    sch = pa.schema(fields)
    for f in sch:
        if f.type == _F:
            df[f.name] = pd.to_numeric(df[f.name], errors="coerce").astype("float64")
    return df[[f.name for f in sch]], sch


# --------------------------------------------------------------------------------------------------------------------
# capture
def universe(pasada, subys=None):
    """[(underlying, max expirations or None, includeAllRoots)]"""
    if subys:
        return [(s, None if s in UNIV_A else B_MAX_EXP, s in ALL_ROOTS) for s in subys]
    if pasada == "intradia":
        return [(s, INTRADIA_EXP, s in ALL_ROOTS) for s in INTRADIA]
    return [(s, None, s in ALL_ROOTS) for s in UNIV_A] + [(s, B_MAX_EXP, False) for s in UNIV_B]


def _quotes(client, syms):
    out = {}
    for i in range(0, len(syms), 100):
        j = client.get("markets/quotes", symbols=",".join(syms[i:i + 100]), greeks="false")
        for q in _arr(_d(j.get("quotes")).get("quote")):
            if q and q.get("symbol"):
                out[q["symbol"]] = q
    return out


def _spot(q):
    if not q:
        return math.nan
    last = _f(q.get("last"))
    if last > 0:
        return last
    b, a = _f(q.get("bid")), _f(q.get("ask"))
    return (b + a) / 2 if b > 0 and a >= b else _f(q.get("prevclose"))


def capture(eng=ENGINE, pasada="cierre", client=None, subys=None, now_utc=None):
    """One snapshot pass. Returns its stats (also appended to capture_log.ndjson)."""
    if pasada not in PASADAS:
        raise ValueError(f"pasada must be one of {PASADAS}")
    eng = Path(eng)
    cfg = ajustes(eng)
    with Lock(eng) as lk:
        if not lk.held:
            log.info("another capture holds %s: skipped", lk.p)
            return {"pasada": pasada, "skipped": "locked"}
        client = client or Client(eng=eng, max_req=cfg["max_req"])
        now_utc = now_utc or dt.datetime.fromtimestamp(client.clock.time(), dt.timezone.utc)
        t_ny = ny(now_utc)
        day = t_ny.date().isoformat()
        folder = f"intradia_{t_ny.hour:02d}" if pasada == "intradia" else pasada
        out = root(eng) / day / folder
        n0, t0 = client.n, client.clock.time()
        U = universe(pasada, subys)
        st = {"tk": now_utc.isoformat(), "dia": day, "pasada": folder, "ok": [], "ya": [], "fallidos": {}, "filas": 0, "req_por_suby": {}}
        todo = [u for u in U if not (out / f"{u[0]}.parquet").exists()]
        st["ya"] = [u[0] for u in U if u not in todo]
        try:
            Q = _quotes(client, [u[0] for u in todo]) if todo else {}
        except TradierError as e:
            if e.fatal:
                raise
            log.warning("quotes failed (%s): spot from the chain's underlying is not available", e)
            Q = {}
        st["req_por_suby"]["_quotes"] = client.n - n0
        parcial = False
        for s, nmax, allr in todo:
            k0 = client.n
            try:
                j = client.get("markets/options/expirations", symbol=s, includeAllRoots=allr or None, strikes="false")
                E = sorted({str(x)[:10] for x in _arr(_d(j.get("expirations")).get("date")) if str(x)[:10] >= day})
                if nmax:
                    E = E[:nmax]
                ts = pd.Timestamp(client.clock.time(), unit="s", tz="UTC").floor("ms")
                spot = _spot(Q.get(s))
                rows = []
                for e in E:
                    ch = client.get("markets/options/chains", symbol=s, expiration=e, greeks="true")
                    rows += option_rows(_arr(_d(ch.get("options")).get("option")), s, spot, ts, day, folder)
                if rows:
                    df, sch = rows_frame(rows)
                    df = df.drop_duplicates("symbol", keep="last")
                    _write_parquet(df, out / f"{s}.parquet", sch)
                    st["filas"] += len(df)
                st["ok"].append(s)
            except QuotaExhausted:
                parcial = True
                st["fallidos"][s] = "request budget used up"
                log.warning("budget of %s requests used: pass %s stops at %s", client.max_req, folder, s)
                break
            except TradierError as e:
                if e.fatal:
                    raise
                st["fallidos"][s] = str(e)
                log.warning("%s %s: %s", folder, s, e)
            finally:
                st["req_por_suby"][s] = client.n - k0
        st["req"] = client.n - n0
        st["secs"] = round(client.clock.time() - t0, 1)
        st["parcial"] = parcial or bool(st["fallidos"])
        if not st["parcial"]:
            _write_json(st, out / "_DONE.json")
        with open(root(eng) / "capture_log.ndjson", "a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in st.items() if k != "req_por_suby"} | {"req_por_suby": st["req_por_suby"]}, default=str) + "\n")
        log.info("pass %s %s: %d requests, %d rows, %d underlyings, failed %s", folder, day, st["req"], st["filas"],
                 len(st["ok"]), list(st["fallidos"]) or "none")
        return st


# --------------------------------------------------------------------------------------------------------------------
# backfill of live contracts
_OCC = re.compile(r"^([A-Z]{1,6})(\d{6})([CP])(\d{8})$")


def parse_occ(sym):
    m = _OCC.match(sym or "")
    if not m:
        return None
    return {"root": m.group(1), "expiry": dt.datetime.strptime(m.group(2), "%y%m%d").date(), "cp": m.group(3),
            "strike": int(m.group(4)) / 1000}


HIST_COLS = ["underlying", "symbol", "expiry", "strike", "cp", "date", "open", "high", "low", "close", "volume",
             "tk_backfill", "solo_vivos"]


def _latest_chain(eng, s):
    fs = sorted(root(eng).glob(f"????-??-??/*/{s}.parquet"))
    return pd.read_parquet(fs[-1], columns=["symbol", "strike", "spot", "expiry"]) if fs else None


def backfill_history(eng=ENGINE, subys=("SPY", "QQQ"), max_req=600, client=None, mny=0.30, start="2015-01-01"):
    """Daily OHLCV (markets/history) of the contracts alive today, |K/S-1| <= mny, nearest the money first.
    Resumes: contracts already stored are refreshed only after their last stored day; a contract tried today is skipped.
    Only contracts alive at backfill time exist at Tradier (no expired history): solo_vivos = True in every row."""
    eng = Path(eng)
    with Lock(eng) as lk:
        if not lk.held:
            return {"skipped": "locked"}
        client = client or Client(eng=eng)
        client.max_req = (client.n + max_req) if max_req else None
        hd = root(eng) / "history"
        hd.mkdir(parents=True, exist_ok=True)
        stf = hd / "_state.json"
        state = json.loads(stf.read_text(encoding="utf-8")) if stf.exists() else {}
        today = ny(dt.datetime.fromtimestamp(client.clock.time(), dt.timezone.utc)).date().isoformat()
        res = {"req": 0, "contratos": {}, "filas": {}}
        n0 = client.n
        Q = None
        for s in subys:
            per = hd / f"{s}.parquet"
            old = pd.read_parquet(per) if per.exists() else pd.DataFrame(columns=HIST_COLS)
            tried = state.setdefault(s, {})
            ch = _latest_chain(eng, s)
            try:
                if ch is not None and len(ch) and ch["spot"].notna().any():
                    spot, syms = float(ch["spot"].dropna().iloc[0]), list(ch["symbol"])
                else:
                    if Q is None:
                        Q = _quotes(client, list(subys))
                    spot = _spot(Q.get(s))
                    j = client.get("markets/options/lookup", underlying=s)
                    syms = [o for r in _arr(j.get("symbols")) for o in _arr(r.get("options"))]
            except QuotaExhausted:
                break
            cand = []
            for sym in syms:
                p = parse_occ(sym)
                if p and p["expiry"].isoformat() >= today and spot == spot and abs(p["strike"] / spot - 1) <= mny:
                    cand.append((abs(p["strike"] / spot - 1), sym, p))
            last = old.groupby("symbol")["date"].max().to_dict() if len(old) else {}
            # never stored first (by moneyness), then the stalest stored ones
            cand.sort(key=lambda c: (c[1] in last, str(last.get(c[1], "")), c[0]))
            new = []
            for _, sym, p in cand:
                if tried.get(sym) == today:
                    continue
                st0 = (pd.Timestamp(last[sym]) + pd.Timedelta(days=1)).date().isoformat() if sym in last else start
                if st0 > today:
                    continue
                try:
                    j = client.get("markets/history", symbol=sym, interval="daily", start=st0, end=today)
                except QuotaExhausted:
                    break
                except TradierError as e:
                    if e.fatal:
                        raise
                    log.warning("history %s: %s", sym, e)
                    continue
                tried[sym] = today
                tk = pd.Timestamp(client.clock.time(), unit="s", tz="UTC").floor("ms")
                for d in _arr(_d(j.get("history")).get("day")):
                    v = _f(d.get("volume"))
                    if not v > 0:
                        continue  # a day without trades carries a stale close
                    new.append({"underlying": s, "symbol": sym, "expiry": p["expiry"], "strike": p["strike"], "cp": p["cp"],
                                "date": pd.Timestamp(d.get("date")).date(), "open": _f(d.get("open")), "high": _f(d.get("high")),
                                "low": _f(d.get("low")), "close": _f(d.get("close")), "volume": v, "tk_backfill": tk,
                                "solo_vivos": True})
            if new:
                df = pd.concat([old, pd.DataFrame(new, columns=HIST_COLS)], ignore_index=True) if len(old) else pd.DataFrame(new, columns=HIST_COLS)
                df = df.drop_duplicates(["symbol", "date"], keep="first").sort_values(["symbol", "date"])
                _write_parquet(df, per)
                res["filas"][s] = len(df)
            res["contratos"][s] = int(pd.Series([r["symbol"] for r in new]).nunique()) if new else 0
            _write_json(state, stf)
            if client.max_req is not None and client.n >= client.max_req:
                break
        res["req"] = client.n - n0
        log.info("backfill: %d requests, %s", res["req"], res["contratos"])
        return res


# --------------------------------------------------------------------------------------------------------------------
# derived tables
DTE_B = [7, 14, 30, 60, 90, 180, 365]
DELTA_B = {"10P": -0.10, "25P": -0.25, "ATM": None, "25C": 0.25, "10C": 0.10}
_READ = ["ts_captura", "dia", "pasada", "underlying", "spot", "symbol", "expiry", "dte", "strike", "cp", "bid", "ask", "last",
         "volume", "open_interest", "iv", "smv_vol", "delta", "gamma", "greeks_updated_at"]


def _snapshots(eng):
    """{day: {folder: [files]}}"""
    out = {}
    for f in root(eng).glob("????-??-??/*/*.parquet"):
        out.setdefault(f.parent.parent.name, {}).setdefault(f.parent.name, []).append(f)
    return out


def _read(files, cols=_READ):
    parts = []
    for f in sorted(files):
        t = pq.read_table(f)
        parts.append(t.select([c for c in cols if c in t.column_names]).to_pandas())
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=cols)


def _base_pass(folders):
    """The snapshot that stands for the day: cierre, else the latest intradia (never pre: its volume is the next day's)."""
    if "cierre" in folders:
        return "cierre"
    intr = sorted(k for k in folders if k.startswith("intradia_"))
    return intr[-1] if intr else None


def _ivc(df):
    iv = df["iv"].where(df["iv"] > 0)
    return iv.fillna(df["smv_vol"].where(df["smv_vol"] > 0))


def _per_expiry(K, cp, ivx, dl, spot):
    """ATM IV (strike-interpolated at spot on the out-of-the-money side) and IV at 10/25 delta for one expiry.
    Arrays: strike, is_call, iv, delta (NaN iv rows already dropped)."""
    out = {}
    otm = (~cp & (K < spot)) | (cp & (K >= spot))
    k, v = K[otm], ivx[otm]
    o = np.argsort(k, kind="stable")
    k, v = k[o], v[o]
    lo, hi = np.flatnonzero(k <= spot), np.flatnonzero(k >= spot)
    if len(lo) and len(hi):
        k1, k2, v1, v2 = k[lo[-1]], k[hi[0]], v[lo[-1]], v[hi[0]]
        out["ATM"] = float(v1 if k2 == k1 else v1 + (v2 - v1) * (spot - k1) / (k2 - k1))
    for b, t in DELTA_B.items():
        if t is None:
            continue
        m = (cp if t > 0 else ~cp) & np.isfinite(dl) & (np.abs(dl) > 0.005) & (np.abs(dl) < 0.995)
        d, w = dl[m], ivx[m]
        d, i = np.unique(d, return_index=True)
        if len(d) >= 2 and d[0] <= t <= d[-1]:
            out[b] = float(np.interp(t, d, w[i]))
    return out


def _term(points, target):
    """Linear in total variance between the two expiries around `target` days; NaN outside the listed range."""
    pts = sorted((d, v) for d, v in points if v == v and v > 0 and d > 0)
    if not pts or not pts[0][0] <= target <= pts[-1][0]:
        return math.nan
    ds = np.array([p[0] for p in pts], float)
    w = np.array([p[1] ** 2 * p[0] for p in pts])
    return float(math.sqrt(max(np.interp(target, ds, w), 0) / target))


def derive_day(df, day):
    """resumen, superficie and gex_strike for one day's base snapshot (all underlyings)."""
    res, sup, gex = [], [], []
    for s, g in df.groupby("underlying"):
        spot = float(g.spot.dropna().iloc[0]) if g.spot.notna().any() else math.nan
        c, p = g[g.cp == "C"], g[g.cp == "P"]
        mid = ((g.bid + g.ask) / 2).where((g.bid > 0) & (g.ask >= g.bid), g["last"])
        prem = (g.volume.fillna(0) * mid.fillna(0) * 100)
        pts = {b: [] for b in DELTA_B}
        if spot == spot:
            h = g.assign(ivx=_ivc(g))
            h = h[(h.dte >= 0) & h.ivx.notna()].sort_values("dte", kind="stable")
            D, K, C = h.dte.to_numpy(), h.strike.to_numpy(float), (h.cp == "C").to_numpy()
            V, DL = h.ivx.to_numpy(float), h.delta.to_numpy(float)
            cut = np.flatnonzero(np.diff(D)) + 1
            for ix in np.split(np.arange(len(D)), cut):
                if len(ix):
                    for b, v in _per_expiry(K[ix], C[ix], V[ix], DL[ix], spot).items():
                        pts[b].append((max(int(D[ix[0]]), 0.5), v))
        for dte in DTE_B:
            for b in DELTA_B:
                sup.append({"dia": day, "underlying": s, "dte": dte, "delta_bucket": b, "iv": _term(pts[b], dte)})
        iv = {(r["dte"], r["delta_bucket"]): r["iv"] for r in sup[-len(DTE_B) * len(DELTA_B):]}
        # GEX/DEX per strike. Convention (declared, not observed): dealers SHORT calls and LONG puts, so dealer gamma
        # = -call gamma + put gamma. The unsigned sides are kept so the opposite (SqueezeMetrics) convention is one flip.
        k = g[g.gamma.notna() & g.open_interest.notna()]
        gg = pd.DataFrame({"strike": k.strike, "cp": k.cp,
                           "gex": k.gamma * k.open_interest * 100 * spot ** 2 * 0.01,
                           "dex": k.delta * k.open_interest * 100 * spot})
        pv = gg.pivot_table(index="strike", columns="cp", values=["gex", "dex"], aggfunc="sum", fill_value=0.0)
        col = lambda v, c: pv[(v, c)] if (v, c) in pv.columns else pd.Series(0.0, index=pv.index)
        gk = pd.DataFrame({"dia": day, "underlying": s, "spot": spot, "strike": pv.index.astype(float),
                           "gex_calls": col("gex", "C").values, "gex_puts": col("gex", "P").values,
                           "dex_calls": col("dex", "C").values, "dex_puts": col("dex", "P").values})
        gk["gex_dealer"] = -gk.gex_calls + gk.gex_puts
        gk["dex_dealer"] = -gk.dex_calls - gk.dex_puts
        gex.append(gk[["dia", "underlying", "spot", "strike", "gex_calls", "gex_puts", "gex_dealer", "dex_calls", "dex_puts", "dex_dealer"]])
        tot_g, tot_d = float(gk.gex_dealer.sum()), float(gk.dex_dealer.sum())
        vc, vp, oc, op = c.volume.sum(), p.volume.sum(), c.open_interest.sum(), p.open_interest.sum()
        res.append({"dia": day, "underlying": s, "tk": g.ts_captura.max(), "pasada_fuente": g.pasada.iloc[0], "spot": spot,
                    "vol_calls": vc, "vol_puts": vp, "put_call_vol": vp / vc if vc else math.nan,
                    "oi_calls": oc, "oi_puts": op, "put_call_oi": op / oc if oc else math.nan,
                    "prima_calls": prem[g.cp == "C"].sum(), "prima_puts": prem[g.cp == "P"].sum(),
                    "iv_atm_7d": iv.get((7, "ATM")), "iv_atm_30d": iv.get((30, "ATM")), "iv_atm_90d": iv.get((90, "ATM")),
                    "skew_25d_30d": (iv.get((30, "25P")) or math.nan) - (iv.get((30, "25C")) or math.nan),
                    "gex_dealer_total": tot_g, "dex_dealer_total": tot_d,
                    "n_contratos": len(g), "n_vencimientos": g.expiry.nunique(),
                    "greeks_updated_at": g.greeks_updated_at.dropna().max() if g.greeks_updated_at.notna().any() else None})
    return pd.DataFrame(res), pd.DataFrame(sup), (pd.concat(gex, ignore_index=True) if gex else pd.DataFrame())


def derive_flow(df, nxt, day):
    """Per contract traded on `day`: volume, OI of the previous session (in the day's snapshot), OI at the end of `day`
    (from the next session's snapshot, when it exists: oi_next, tk_oi_next), d_oi and the side from last vs bid/ask."""
    f = df[df.volume > 0].copy()
    if f.empty:
        return pd.DataFrame()
    f["oi_prev"] = f.open_interest
    f["vol_oi"] = f.volume / f.oi_prev.where(f.oi_prev > 0)
    f["mid"] = ((f.bid + f.ask) / 2).where((f.bid > 0) & (f.ask >= f.bid))
    sp = (f.ask - f.bid).where(f.ask > f.bid)
    f["pos_spread"] = ((f["last"] - f.bid) / sp).clip(-0.5, 1.5)
    f["lado"] = np.where(f.pos_spread >= 0.6, "buy", np.where(f.pos_spread <= 0.4, "sell", np.where(f.pos_spread.notna(), "mid", None)))
    f["prima"] = f.volume * f["last"].where(f["last"] > 0, f.mid) * 100
    if nxt is not None and len(nxt):
        n = nxt[["symbol", "open_interest", "ts_captura", "pasada"]].rename(
            columns={"open_interest": "oi_next", "ts_captura": "tk_oi_next", "pasada": "oi_next_fuente"})
        f = f.merge(n.drop_duplicates("symbol"), on="symbol", how="left")
    else:
        f["oi_next"], f["tk_oi_next"], f["oi_next_fuente"] = math.nan, pd.NaT, None
    f["d_oi"] = f.oi_next - f.oi_prev
    f["iv"] = _ivc(f)
    return f[["dia", "ts_captura", "underlying", "symbol", "expiry", "dte", "strike", "cp", "spot", "volume", "oi_prev",
              "vol_oi", "oi_next", "d_oi", "tk_oi_next", "oi_next_fuente", "last", "bid", "ask", "mid", "pos_spread", "lado",
              "prima", "iv", "delta"]]


TABLAS = {
    "opt_resumen_diario": ("6 Opciones/Tradier/resumen_diario.csv",
                           "Por subyacente y día: spot, volumen y OI de calls/puts, put/call, prima, IV ATM 7/30/90 d "
                           "(interpolada en varianza), skew 25Δ a 30 d (put − call), GEX/DEX dealer total. OI = sesión anterior."),
    "opt_superficie_iv": ("6 Opciones/Tradier/superficie_iv.csv",
                          "IV por subyacente, día, DTE {7,14,30,60,90,180,365} × delta {10P,25P,ATM,25C,10C}; NaN fuera "
                          "de los vencimientos listados. IV = mid_iv de ORATS (smv_vol si falta)."),
    "opt_flow": ("6 Opciones/Tradier/flow.csv",
                 "Por contrato negociado y día: volumen, OI previo, volumen/OI, OI al cierre del día (de la foto de la "
                 "sesión siguiente, tk_oi_next) y ΔOI, lado aproximado por último precio vs bid/ask (≥0,6 buy, ≤0,4 "
                 "sell): no es el agresor real."),
    "opt_gex_strike": ("6 Opciones/Tradier/gex_strike.csv",
                       "GEX (γ·OI·100·S²·1 %) y DEX (Δ·OI·100·S) por strike. Supuesto declarado: dealers cortos en calls "
                       "y largos en puts (gex_dealer = −calls + puts); las columnas sin signo permiten la convención opuesta."),
}


def build(eng=ENGINE):
    """Derived tables from the stored snapshots → <engine>/db/tablas/opt_*.parquet. Per-day results are cached in
    db/optchain/_deriv/<day>/ and redone only when a source file (the day's base snapshot or the next session's) changed."""
    eng = Path(eng)
    snaps = _snapshots(eng)
    days = sorted(snaps)
    cache = root(eng) / "_deriv"
    acc = {k: [] for k in TABLAS}
    for i, day in enumerate(days):
        base = _base_pass(snaps[day])
        if not base:
            continue
        nd = next_trading_day(dt.date.fromisoformat(day), eng).isoformat()
        nxt_f = []
        if nd in snaps:
            nf = "pre" if "pre" in snaps[nd] else _base_pass(snaps[nd])
            nxt_f = snaps[nd].get(nf, []) if nf else []
        sig = sorted(f"{f.as_posix()}|{f.stat().st_mtime_ns}|{f.stat().st_size}" for f in snaps[day][base] + nxt_f)
        cd = cache / day
        sf = cd / "_sig.json"
        if sf.exists() and json.loads(sf.read_text(encoding="utf-8")) == sig and all((cd / f"{k}.parquet").exists() for k in TABLAS):
            for k in TABLAS:
                acc[k].append(pd.read_parquet(cd / f"{k}.parquet"))
            continue
        df = _read(snaps[day][base])
        nxt = _read(nxt_f, ["symbol", "open_interest", "ts_captura", "pasada"]) if nxt_f else None
        r, s, g = derive_day(df, day)
        fl = derive_flow(df, nxt, day)
        out = {"opt_resumen_diario": r, "opt_superficie_iv": s, "opt_flow": fl, "opt_gex_strike": g}
        for k, v in out.items():
            _write_parquet(v, cd / f"{k}.parquet")
            acc[k].append(v)
        _write_json(sig, sf)
    dest = eng / "db" / "tablas"
    meta = []
    for k, (carpeta, desc) in TABLAS.items():
        parts = [p for p in acc[k] if len(p)]
        df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
        p = dest / f"{k}.parquet"
        _write_parquet(df, p)
        meta.append({"nombre": k, "pais": "US", "clase": "opciones", "carpeta": carpeta, "fuente": "Tradier (greeks ORATS)",
                     "freq": "diaria", "desc": desc, "parquet": str(p), "filas": len(df)})
    return meta


def cadenas_recientes(eng=ENGINE, n=20):
    """Raw chains of the last n sessions with a snapshot, for the CSV mirror: [(relative csv path, DataFrame)].
    One file per underlying and day from the day's base snapshot (cierre, else the latest intradia)."""
    snaps = _snapshots(Path(eng))
    out = []
    for day in sorted(d for d in snaps if _base_pass(snaps[d]))[-n:]:
        for f in sorted(snaps[day][_base_pass(snaps[day])]):
            out.append((f"6 Opciones/Tradier/cadenas/{f.stem}/{day}.csv", pd.read_parquet(f)))
    return out


# --------------------------------------------------------------------------------------------------------------------
def _setup_log(eng):
    root(eng).mkdir(parents=True, exist_ok=True)
    if not log.handlers:
        h = logging.FileHandler(root(eng) / "tradier_cap.log", encoding="utf-8")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        h.addFilter(_MaskFilter())
        log.addHandler(h)
        sh = logging.StreamHandler()
        sh.addFilter(_MaskFilter())
        log.addHandler(sh)
    log.setLevel(logging.INFO)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 0
    eng = ENGINE
    _setup_log(eng)
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "capture":
            pas = rest[0] if rest else "cierre"
            subys = rest[1].upper().split(",") if len(rest) > 1 else None
            print(json.dumps(capture(eng, pas, subys=subys), default=str, ensure_ascii=False))
        elif cmd == "auto":
            cl = Client(eng=eng, max_req=ajustes(eng)["max_req"]) if load_key(eng) else None
            pas, why = plan(None, eng, cl)
            log.info("auto: %s (%s)", pas or "nothing", why)
            if pas:
                print(json.dumps(capture(eng, pas, client=cl), default=str, ensure_ascii=False))
        elif cmd == "plan":
            print(json.dumps(dict(zip(("pasada", "motivo"), plan(None, eng))), ensure_ascii=False))
        elif cmd == "backfill":
            mr = 600
            if "--max-req" in rest:
                i = rest.index("--max-req")
                mr = int(rest[i + 1])
                rest = rest[:i] + rest[i + 2:]
            print(json.dumps(backfill_history(eng, tuple(s.upper() for s in rest) or ("SPY", "QQQ"), mr), default=str))
        elif cmd == "build":
            for m in build(eng):
                print(f"{m['nombre']}: {m['filas']} filas → {m['carpeta']}")
        else:
            print(__doc__)
            return 2
    except TradierError as e:
        log.error("%s", e)
        return 3 if e.fatal else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
