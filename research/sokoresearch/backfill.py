"""One-off backfills of sources that publish their own history for free.

Each dataset is a Parquet in db/hist with `ts` (UTC time the value refers to) and `tk` (the earliest UTC time
we could have known it). For daily data `tk` is set conservatively to the end of the day plus a lag, so a
backtest that joins on `tk` cannot peek. Run from the PC: `python -m sokoresearch backfill <name|all>`."""
import json
import re
import time
import urllib.parse
import urllib.request

import pandas as pd

from . import paths

UA = {"User-Agent": "sokovia-research/1.0"}
DAY = pd.Timedelta(days=1)


def _get(url, data=None, tries=4):
    body = json.dumps(data).encode() if data is not None else None
    hdr = dict(UA, **({"Content-Type": "application/json"} if body else {}))
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=hdr), timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception:
            if a == tries - 1:
                raise
            time.sleep(2 * 2 ** a)


def _save(name, df, keys=("ts",)):
    paths.ensure()
    df = df.sort_values("ts").drop_duplicates(list(keys), keep="last")
    df.to_parquet(paths.HIST / f"{name}.parquet", index=False)
    print(f"{name}: {len(df)} rows, {df['ts'].min()} → {df['ts'].max()}")
    return df


def _daily_tk(ts, lag_h=2):
    return ts + DAY + pd.Timedelta(hours=lag_h)


# ---------------------------------------------------------------- crypto liquidity and cycle
def stablecoins():
    """DefiLlama: total stablecoin supply in USD, daily since 2017. Snapshot at 00:00 UTC, known that day."""
    j = _get("https://stablecoins.llama.fi/stablecoincharts/all")
    df = pd.DataFrame({"ts": pd.to_datetime([int(r["date"]) for r in j], unit="s", utc=True),
                       "supply": [float((r.get("totalCirculatingUSD") or {}).get("peggedUSD") or 0) for r in j]})
    df = df[df.supply > 0]
    df["tk"] = df.ts + pd.Timedelta(hours=2)
    return _save("stablecoins", df)


def coinmetrics(assets=("btc", "eth")):
    """Coin Metrics community: daily close price, market cap and MVRV. The day's value is known after it ends."""
    rows, url = [], ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=" + ",".join(assets)
                     + "&metrics=PriceUSD,CapMrktCurUSD,CapMVRVCur&frequency=1d&page_size=10000&start_time=2010-07-18")
    while url:
        j = _get(url)
        rows += j.get("data", [])
        url = j.get("next_page_url")
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["time"], utc=True)
    for c in ("PriceUSD", "CapMrktCurUSD", "CapMVRVCur"):
        df[c] = pd.to_numeric(df.get(c), errors="coerce")
    df = df.rename(columns={"PriceUSD": "price", "CapMrktCurUSD": "mcap", "CapMVRVCur": "mvrv"})[["ts", "asset", "price", "mcap", "mvrv"]]
    df["tk"] = _daily_tk(df.ts)
    return _save("coinmetrics", df.dropna(subset=["price"]), ("asset", "ts"))


# ---------------------------------------------------------------- perp funding and candles
HL = "https://api.hyperliquid.xyz/info"


def hl_funding(coins=("BTC", "ETH", "SOL"), start="2023-05-12"):
    """Hyperliquid hourly funding history (500 rows a call). Funding for hour h is known at h."""
    out = []
    for c in coins:
        t = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
        while True:
            j = _get(HL, {"type": "fundingHistory", "coin": c, "startTime": t})
            if not j:
                break
            out += [{"coin": c, "ms": int(r["time"]), "funding": float(r["fundingRate"]), "premium": float(r.get("premium") or 0)} for r in j]
            nt = int(j[-1]["time"]) + 1
            if nt <= t or len(j) < 500:
                break
            t = nt
            time.sleep(0.25)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts
    return _save("hl_funding", df[["ts", "coin", "funding", "premium", "tk"]], ("coin", "ts"))


def hl_candles(coins=("BTC", "ETH", "SOL"), interval="1h"):
    """Hyperliquid candles (the API keeps the last 5000 bars). Bar opening at t is known at t + interval."""
    step = pd.Timedelta(interval)
    out = []
    for c in coins:
        end = int(time.time() * 1000)
        j = _get(HL, {"type": "candleSnapshot", "req": {"coin": c, "interval": interval, "startTime": end - 5000 * int(step.total_seconds() * 1000), "endTime": end}})
        out += [{"coin": c, "ms": int(k["t"]), "o": float(k["o"]), "h": float(k["h"]), "l": float(k["l"]), "c": float(k["c"]), "v": float(k["v"])} for k in j]
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts + step
    return _save(f"hl_candles_{interval}", df, ("coin", "ts"))


BN = "https://fapi.binance.com"


def binance_funding(symbols=("BTCUSDT", "ETHUSDT", "SOLUSDT"), start="2019-09-01"):
    """Binance USDⓈ-M funding every 8 h since 2019 (1000 rows a call). Known at the funding time."""
    out = []
    for s in symbols:
        t = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
        while True:
            j = _get(f"{BN}/fapi/v1/fundingRate?symbol={s}&startTime={t}&limit=1000")
            if not j:
                break
            out += [{"sym": s, "ms": int(r["fundingTime"]), "funding": float(r["fundingRate"])} for r in j]
            if len(j) < 1000:
                break
            t = int(j[-1]["fundingTime"]) + 1
            time.sleep(0.3)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts
    return _save("binance_funding", df[["ts", "sym", "funding", "tk"]], ("sym", "ts"))


def binance_klines(symbols=("BTCUSDT", "ETHUSDT", "SOLUSDT"), interval="8h", start="2019-09-01"):
    """Binance perp klines (1500 a call). Bar opening at t is known at its close."""
    out, step = [], pd.Timedelta(interval)
    for s in symbols:
        t = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
        while True:
            j = _get(f"{BN}/fapi/v1/klines?symbol={s}&interval={interval}&startTime={t}&limit=1500")
            if not j:
                break
            out += [{"sym": s, "ms": int(k[0]), "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4]), "qv": float(k[7])} for k in j]
            if len(j) < 1500:
                break
            t = int(j[-1][0]) + 1
            time.sleep(0.3)
    df = pd.DataFrame(out)
    df["ts"] = pd.to_datetime(df.pop("ms"), unit="ms", utc=True)
    df["tk"] = df.ts + step
    return _save(f"binance_klines_{interval}", df, ("sym", "ts"))


def etf_flows():
    """US spot BTC/ETH ETF daily flows kept by the engine in chain.json (SoSoValue or Farside)."""
    j = json.loads((paths.ENGINE / "chain.json").read_text(encoding="utf-8"))
    rows = [{"asset": a, "ts": pd.Timestamp(d, tz="UTC"), "flow_musd": float(v)}
            for a, ser in (j.get("etf") or {}).items() for d, v in (ser or {}).items() if v is not None]
    df = pd.DataFrame(rows)
    df["tk"] = df.ts + DAY + pd.Timedelta(hours=12)  # issuers publish the next morning, US time
    return _save("etf_flows", df, ("asset", "ts"))


# ---------------------------------------------------------------- macro, rates, futures, positioning (v50)
import io
import subprocess

UA_WEB = {"User-Agent": "Mozilla/5.0 (sokovia-research)"}


def _text(url, ua=UA, tries=6):
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if a == tries - 1:
                raise
            time.sleep(10 * (a + 1))  # ALFRED drops bursts: back off for tens of seconds


def _curl(url, tries=5):
    """FRED, ALFRED and EIA refuse urllib (and custom user agents) from some networks but answer curl."""
    for a in range(tries):
        r = subprocess.run(["curl", "-sfL", "--max-time", "240", url], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
        time.sleep(10 * (a + 1))
    raise RuntimeError(f"curl failed {tries} times: {url[:120]}")


FRED_DAILY = ("DGS2", "DGS10", "DTWEXBGS", "DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXSZUS", "DEXCAUS", "DEXUSAL")


def fred_daily(ids=FRED_DAILY):
    """FRED daily closes (Treasury constant maturity, H.10 dollar and FX). Used as prices: the value dated d is
    taken as known at 22:00 UTC that day (yields are end of day, H.10 rates are noon New York)."""
    out = []
    for i in ids:
        d = pd.read_csv(io.StringIO(_curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")))
        d.columns = ["date", "v"]
        d["v"] = pd.to_numeric(d.v, errors="coerce")
        d = d.dropna()
        d["sid"] = i
        out.append(d)
        time.sleep(0.5)
    df = pd.concat(out)
    df["ts"] = pd.to_datetime(df.date, utc=True)
    df["tk"] = df.ts + pd.Timedelta(hours=22)
    return _save("fred_daily", df[["ts", "sid", "v", "tk"]], ("sid", "ts"))


ALFRED_IDS = ("PAYEMS", "CPILFESL", "UNRATE")


def alfred_releases(ids=ALFRED_IDS, since="1999-01-01", batch=12):  # ALFRED returns at most 12 vintages a call
    """ALFRED vintages: for every vintage date the last 13 observations as they were published that day. A vintage
    that adds a new observation is a release; its first print and the history known just before are both point in
    time. Known at 14:00 UTC of the vintage date (BLS publishes at 08:30 New York)."""
    rows = []
    for i in ids:
        page = _curl(f"https://alfred.stlouisfed.org/series/downloaddata?seid={i}")
        vint = sorted({d for d in re.findall(r"\b((?:19|20)\d\d-[01]\d-[0-3]\d)\b", page) if d >= since})
        for k in range(0, len(vint), batch):
            vs = vint[k:k + batch]
            url = ("https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=" + ",".join([i] * len(vs))
                   + "&vintage_date=" + ",".join(vs))
            d = pd.read_csv(io.StringIO(_curl(url)))
            d = d.rename(columns={d.columns[0]: "obs"})
            for c in d.columns[1:]:
                v = pd.to_numeric(d[c], errors="coerce")
                s = pd.DataFrame({"obs": d.obs, "value": v}).dropna().tail(13)
                vd = c.rsplit("_", 1)[1]
                for o, val in zip(s.obs, s.value):
                    rows.append({"sid": i, "vintage": f"{vd[:4]}-{vd[4:6]}-{vd[6:]}", "obs": o, "value": float(val)})
            time.sleep(3)
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df.vintage, utc=True)
    df["obs"] = pd.to_datetime(df.obs, utc=True)
    df["tk"] = df.ts + pd.Timedelta(hours=14)
    return _save("alfred_releases", df[["ts", "sid", "obs", "value", "tk"]], ("sid", "ts", "obs"))


# EIA NYMEX settlement prices, contracts 1-4 (EIA stopped publishing them in April 2024).
EIA_FUT = {"wti": ("pet", "RCLC{c}"), "natgas": ("ng", "RNGC{c}"), "heatoil": ("pet", "EER_EPD2F_PE{c}_Y35NY_DPG"),
           "rbob": ("pet", "EER_EPMRR_PE{c}_Y35NY_DPG")}
_MON = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def _eia_hist(area, sid):
    t = [x for x in pd.read_html(io.StringIO(_curl(f"https://www.eia.gov/dnav/{area}/hist/{sid}D.htm"))) if x.shape[1] == 6 and x.shape[0] > 50][0]
    out = []
    for _, r in t.dropna(subset=[t.columns[0]]).iterrows():
        m = re.match(r"(\d{4}) (\w{3})-\s*(\d+)", str(r.iloc[0]))
        if not m:
            continue
        mon = pd.Timestamp(int(m.group(1)), _MON[m.group(2)], int(m.group(3)), tz="UTC")
        for k in range(5):
            v = pd.to_numeric(r.iloc[1 + k], errors="coerce")
            if pd.notna(v):
                out.append((mon + pd.Timedelta(days=k), float(v)))
    return out


def eia_futures(names=tuple(EIA_FUT)):
    """Daily settlements of the first four NYMEX contracts since 1983-2005 (WTI, Henry Hub, heating oil, RBOB).
    Settlement at 14:30 New York, taken as known at 22:00 UTC that day."""
    rows = []
    for n in names:
        area, pat = EIA_FUT[n]
        for c in (1, 2, 3, 4):
            rows += [{"sym": n, "c": c, "ts": d, "px": v} for d, v in _eia_hist(area, pat.format(c=c))]
            time.sleep(0.5)
    df = pd.DataFrame(rows)
    df["tk"] = df.ts + pd.Timedelta(hours=22)
    return _save("eia_futures", df, ("sym", "c", "ts"))


# CFTC legacy Commitments of Traders, futures only (weekly since 1986).
COT_CODES = {"099741": "EUR", "097741": "JPY", "096742": "GBP", "092741": "CHF", "090741": "CAD", "232741": "AUD",
             "043602": "UST10", "067651": "WTI", "088691": "GOLD", "13874A": "ES"}


def cftc_legacy(codes=tuple(COT_CODES)):
    """Positions as of Tuesday, released Friday 15:30 New York and on holiday weeks as late as Monday; taken as
    known at Monday 21:00 UTC (report date + 6 days) so a late week cannot leak."""
    rows = []
    for code in codes:
        url = ("https://publicreporting.cftc.gov/resource/6dca-aqww.json?$limit=50000&$order=report_date_as_yyyy_mm_dd"
               "&$select=report_date_as_yyyy_mm_dd,open_interest_all,noncomm_positions_long_all,noncomm_positions_short_all,"
               "comm_positions_long_all,comm_positions_short_all&$where=cftc_contract_market_code=%27" + code + "%27")
        for r in _get(url):
            rows.append({"mkt": COT_CODES[code], "ts": pd.Timestamp(r["report_date_as_yyyy_mm_dd"][:10], tz="UTC"),
                         "oi": float(r.get("open_interest_all") or "nan"),
                         "nc_net": float(r.get("noncomm_positions_long_all") or 0) - float(r.get("noncomm_positions_short_all") or 0),
                         "cm_net": float(r.get("comm_positions_long_all") or 0) - float(r.get("comm_positions_short_all") or 0)})
        time.sleep(0.5)
    df = pd.DataFrame(rows)
    df["tk"] = df.ts + pd.Timedelta(days=6, hours=21)
    return _save("cftc_legacy", df, ("mkt", "ts"))


def squeeze_gex():
    """SqueezeMetrics DIX and GEX (dealer gamma estimate, S&P 500), daily since 2011. Published after the close;
    taken as known at 13:00 UTC the next day, before the New York open."""
    d = pd.read_csv(io.StringIO(_text("https://squeezemetrics.com/monitor/static/DIX.csv", UA_WEB)))
    d["ts"] = pd.to_datetime(d.date, utc=True)
    d["tk"] = d.ts + DAY + pd.Timedelta(hours=13)
    return _save("squeeze_gex", d[["ts", "price", "dix", "gex", "tk"]])


ETF_TREND = ("SPY", "QQQ", "IWM", "EFA", "EEM", "EWJ", "TLT", "IEF", "SHY", "LQD", "HYG", "TIP", "GLD", "SLV", "USO", "DBC",
             "UUP", "FXE", "FXY", "VNQ")
ETF_XS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "EWA", "EWC", "EWG", "EWH", "EWU", "EWS", "EWW",
          "EWZ", "EWT", "EWY", "EWP", "EWI", "EWQ", "EWL", "EWN", "EWD")


def yahoo_daily(symbols=("^GSPC", "GC=F") + ETF_TREND + ETF_XS):
    """Yahoo daily OHLC. The open of day d is known at 14:30 UTC, the close at 21:00 UTC (stored as tk_open, tk)."""
    rows = []
    for s in symbols:
        j = json.loads(_text(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d", UA_WEB))
        r = j["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]  # dividends and splits
        for t, o, h, l, c, a in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], adj):
            if None in (o, h, l, c):
                continue
            rows.append({"sym": s, "ts": pd.Timestamp(t, unit="s", tz="UTC").normalize(), "o": o, "h": h, "l": l, "c": c,
                         "ac": a if a is not None else c})
        time.sleep(0.4)
    df = pd.DataFrame(rows)
    df["tk_open"] = df.ts + pd.Timedelta(hours=14, minutes=30)
    df["tk"] = df.ts + pd.Timedelta(hours=21)
    return _save("yahoo_daily", df, ("sym", "ts"))


OECD_3M = {"USD": "IR3TIB01USM156N", "EUR": "IR3TIB01EZM156N", "JPY": "IR3TIB01JPM156N", "GBP": "IR3TIB01GBM156N",
           "CHF": "IR3TIB01CHM156N", "CAD": "IR3TIB01CAM156N", "AUD": "IR3TIB01AUM156N"}


def rates_3m(ids=OECD_3M):
    """OECD 3-month interbank rates (monthly averages, via FRED). The month's value is published weeks later:
    taken as known 45 days after the month ends."""
    out = []
    for ccy, i in ids.items():
        d = pd.read_csv(io.StringIO(_curl(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")))
        d.columns = ["date", "v"]
        d["v"] = pd.to_numeric(d.v, errors="coerce")
        d = d.dropna()
        d["ccy"] = ccy
        out.append(d)
        time.sleep(0.5)
    df = pd.concat(out)
    df["ts"] = pd.to_datetime(df.date, utc=True)
    df["tk"] = df.ts + pd.offsets.MonthEnd(1) + pd.Timedelta(days=45)
    return _save("rates_3m", df[["ts", "ccy", "v", "tk"]], ("ccy", "ts"))


ENERGY = ("CL=F", "BZ=F", "RB=F", "HO=F", "DX-Y.NYB")


def energy_daily(symbols=ENERGY):
    """Yahoo daily OHLC of the front WTI, Brent, RBOB and heating oil futures and the dollar index (H40). The CME
    session opens at 23:00 UTC the evening before and settles at 19:30 UTC; ICE's DXY closes at 22:00 UTC. Close
    taken as known at 22:00 UTC (`tk`), open at 23:00 UTC the day before (`tk_open`)."""
    rows = []
    for s in symbols:
        j = json.loads(_text(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d", UA_WEB))
        r = j["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
            if None in (o, h, l, c):
                continue
            rows.append({"sym": s, "ts": pd.Timestamp(t, unit="s", tz="UTC").normalize(), "o": o, "h": h, "l": l, "c": c})
        time.sleep(1.0)
    df = pd.DataFrame(rows)
    df["tk_open"] = df.ts - pd.Timedelta(hours=1)
    df["tk"] = df.ts + pd.Timedelta(hours=22)
    df = df[df.tk <= pd.Timestamp.now(tz="UTC")]  # today's bar is not final until the close
    return _save("energy_daily", df, ("sym", "ts"))


EIA_WEEKLY = {"cushing": "W_EPC0_SAX_YCUOK_MBBL", "us_crude": "WCESTUS1"}


def eia_weekly(ids=EIA_WEEKLY):
    """EIA weekly petroleum stocks (thousand barrels): Cushing crude (2004+) and US commercial crude ex-SPR.
    The week ends on Friday; the report comes out on Wednesday 10:30 New York, Thursday in holiday weeks: taken as
    known on Thursday 18:00 UTC."""
    out = []
    for name, sid in ids.items():
        t = [x for x in pd.read_html(io.StringIO(_curl(f"https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s={sid}&f=W")))
             if x.shape[1] >= 11 and x.shape[0] > 100][0]
        for _, r in t.iterrows():
            ym = str(r.iloc[0])
            if not re.match(r"\d{4}-\w{3}$", ym):
                continue
            y = int(ym[:4])
            for k in range(5):
                d, v = r.iloc[1 + 2 * k], pd.to_numeric(r.iloc[2 + 2 * k], errors="coerce")
                if isinstance(d, str) and "/" in d and pd.notna(v):
                    m, dd = map(int, d.split("/"))
                    yy = y - 1 if (m == 12 and ym[5:] == "Jan") else y
                    out.append({"sid": name, "ts": pd.Timestamp(yy, m, dd, tz="UTC"), "v": float(v)})
        time.sleep(0.5)
    df = pd.DataFrame(out)
    df["tk"] = df.ts + pd.Timedelta(days=6, hours=18)
    return _save("eia_weekly", df, ("sid", "ts"))


SOURCES = {"stablecoins": stablecoins, "coinmetrics": coinmetrics, "hl_funding": hl_funding, "hl_candles": hl_candles,
           "binance_funding": binance_funding, "binance_klines": binance_klines, "etf_flows": etf_flows,
           "fred_daily": fred_daily, "alfred_releases": alfred_releases, "eia_futures": eia_futures,
           "cftc_legacy": cftc_legacy, "squeeze_gex": squeeze_gex, "yahoo_daily": yahoo_daily, "rates_3m": rates_3m,
           "energy_daily": energy_daily, "eia_weekly": eia_weekly}


def run(names):
    names = list(SOURCES) if names in (["all"], []) else names
    for n in names:
        try:
            SOURCES[n]()
        except Exception as e:  # one dead source must not stop the rest
            print(f"{n}: FAILED ({type(e).__name__}: {e})")
