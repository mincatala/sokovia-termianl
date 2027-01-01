"""Raw recordings (db/raw) → long canonical tables (db/tablas/*.parquet), one row per change.

The engine records whole JSON documents (a `mkt` record holds 63 series × 520 days). Here every document is
unfolded into long rows and a row is kept only when the value of its key changes, with `tk` = the first time
(UTC) the engine knew that value. Revisions therefore show up as new rows with a later `tk`; nothing is lost.

    build(eng) -> list[dict]     contract of the "Base de datos en el PC" plan (one entry per CSV to mirror)
    python -m sokoresearch.tablas [engine folder] [--full]

Incremental: `db/tablas/_estado.json` remembers, per raw type, the files read (size + mtime) and the last `tk`.
A rerun reads only the raw files that changed and only records newer than that `tk`; the last value per key
comes from the existing Parquet. A new VERSION, a missing Parquet or --full rebuilds that type from zero.
Tables that span classes or countries are also written split (`tablas/_partes/`), one CSV each.
Only pandas / pyarrow / stdlib. Never reads config.json."""
import datetime as dt
import gzip
import json
import math
import re
import sys
import time
import traceback
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

VERSION = 1
DAY = 86400000

# ───────────────────────── classification: symbol → (clase, país, nombre) ─────────────────────────
RV, BT, FX, MP, CR, VO = "Renta variable", "Bonos y tipos", "FX", "Materias primas", "Cripto", "Volatilidad"
MA, PR = "Macro", "Prediccion"  # tables that are not an asset class
CLASES = [RV, BT, FX, MP, CR, VO]
_F = {
    # Yahoo (mkt, yq, sect)
    "SPY": (RV, "US", "S&P 500 ETF"), "RSP": (RV, "US", "S&P 500 equal weight ETF"), "QQQ": (RV, "US", "Nasdaq 100 ETF"),
    "IWM": (RV, "US", "Russell 2000 ETF"), "XLK": (RV, "US", "Technology sector"), "XLF": (RV, "US", "Financials sector"),
    "XLV": (RV, "US", "Health care sector"), "XLY": (RV, "US", "Consumer discretionary sector"), "XLP": (RV, "US", "Consumer staples sector"),
    "XLE": (RV, "US", "Energy sector"), "XLI": (RV, "US", "Industrials sector"), "XLB": (RV, "US", "Materials sector"),
    "XLU": (RV, "US", "Utilities sector"), "XLRE": (RV, "US", "Real estate sector"), "XLC": (RV, "US", "Communication services sector"),
    "SMH": (RV, "US", "Semiconductors ETF"), "KRE": (RV, "US", "Regional banks ETF"), "XHB": (RV, "US", "Homebuilders ETF"),
    "MTUM": (RV, "US", "Momentum factor ETF"), "^GSPC": (RV, "US", "S&P 500"), "^NDX": (RV, "US", "Nasdaq 100"),
    "^RUT": (RV, "US", "Russell 2000"), "^DJI": (RV, "US", "Dow Jones"), "EEM": (RV, "GLOBAL", "Emerging markets ETF"),
    "^N225": (RV, "JP", "Nikkei 225"), "^STOXX50E": (RV, "EA", "Euro Stoxx 50"),
    "^VIX": (VO, "US", "VIX"), "^VIX9D": (VO, "US", "VIX 9 days"), "^VIX1D": (VO, "US", "VIX 1 day"), "^VIX3M": (VO, "US", "VIX 3 months"),
    "^VIX6M": (VO, "US", "VIX 6 months"), "^VVIX": (VO, "US", "Vol of VIX"), "^SKEW": (VO, "US", "Cboe SKEW"),
    "^MOVE": (VO, "US", "MOVE (Treasury vol)"), "^VXN": (VO, "US", "Nasdaq 100 vol"),
    "^TNX": (BT, "US", "10-year Treasury yield"), "^IRX": (BT, "US", "13-week T-bill yield"), "^FVX": (BT, "US", "5-year Treasury yield"),
    "^TYX": (BT, "US", "30-year Treasury yield"), "TLT": (BT, "US", "20+ year Treasury ETF"), "IEF": (BT, "US", "7-10 year Treasury ETF"),
    "HYG": (BT, "US", "High yield credit ETF"), "LQD": (BT, "US", "Investment grade credit ETF"), "ZN=F": (BT, "US", "10-year note future"),
    "ZT=F": (BT, "US", "2-year note future"), "ZF=F": (BT, "US", "5-year note future"), "ZB=F": (BT, "US", "Treasury bond future"),
    "2YY=F": (BT, "US", "2-year yield future"), "10Y=F": (BT, "US", "10-year yield future"), "30Y=F": (BT, "US", "30-year yield future"),
    "GLD": (MP, "GLOBAL", "Gold ETF"), "GC=F": (MP, "GLOBAL", "Gold future"), "SI=F": (MP, "GLOBAL", "Silver future"),
    "USO": (MP, "GLOBAL", "Oil ETF"), "CL=F": (MP, "GLOBAL", "WTI crude future"), "HG=F": (MP, "GLOBAL", "Copper future"),
    "CPER": (MP, "GLOBAL", "Copper ETF"),
    "UUP": (FX, "US", "Dollar bullish ETF"), "DX-Y.NYB": (FX, "US", "Dollar index (DXY)"), "JPY=X": (FX, "JP", "USD/JPY"),
    "EURUSD=X": (FX, "EA", "EUR/USD"), "GBPUSD=X": (FX, "GB", "GBP/USD"), "AUDUSD=X": (FX, "AU", "AUD/USD"),
    "NZDUSD=X": (FX, "NZ", "NZD/USD"), "CAD=X": (FX, "CA", "USD/CAD"), "CHF=X": (FX, "CH", "USD/CHF"),
    "CNH=X": (FX, "CN", "USD/CNH"), "MXN=X": (FX, "MX", "USD/MXN"),
    "BTC-USD": (CR, "GLOBAL", "Bitcoin"),
    # Hyperliquid context names (ctx)
    "Nasdaq 100": (RV, "US", "Nasdaq 100 perp"), "S&P 500": (RV, "US", "S&P 500 perp"), "Oro": (MP, "GLOBAL", "Gold perp"),
    "Plata": (MP, "GLOBAL", "Silver perp"), "Cobre": (MP, "GLOBAL", "Copper perp"), "WTI": (MP, "GLOBAL", "WTI perp"),
    "Brent": (MP, "GLOBAL", "Brent perp"), "Gas natural": (MP, "GLOBAL", "Natural gas perp"), "USDJPY": (FX, "JP", "USD/JPY perp"),
    "EURUSD": (FX, "EA", "EUR/USD perp"), "DXY": (FX, "US", "Dollar index perp"), "Bitcoin": (CR, "GLOBAL", "Bitcoin perp"),
    "Ether": (CR, "GLOBAL", "Ether perp"), "TSM": (RV, "TW", "TSMC"), "ASML": (RV, "NL", "ASML"), "ARM": (RV, "GB", "Arm"),
}
# Hyperliquid builder-dex tickers (xyz:, para:, io:) that are not single US stocks
_HL = {
    "CL": (MP, "GLOBAL"), "BRENTOIL": (MP, "GLOBAL"), "GOLD": (MP, "GLOBAL"), "SILVER": (MP, "GLOBAL"), "COPPER": (MP, "GLOBAL"),
    "NATGAS": (MP, "GLOBAL"), "PALLADIUM": (MP, "GLOBAL"), "PLATINUM": (MP, "GLOBAL"), "HO": (MP, "GLOBAL"), "RB": (MP, "GLOBAL"),
    "URANIUM": (MP, "GLOBAL"), "GDX": (RV, "GLOBAL"),
    "EUR": (FX, "EA"), "GBP": (FX, "GB"), "JPY": (FX, "JP"), "DXY": (FX, "US"), "CHF": (FX, "CH"), "AUD": (FX, "AU"), "CAD": (FX, "CA"),
    "10Y": (BT, "US"), "2Y": (BT, "US"), "30Y": (BT, "US"),
    "BTCD": (CR, "GLOBAL"), "TOTAL2": (CR, "GLOBAL"), "OTHERS": (CR, "GLOBAL"), "HYPE2": (CR, "GLOBAL"),
    "UVXY": (VO, "US"), "VIX": (VO, "US"),
    "JP225": (RV, "JP"), "EWJ": (RV, "JP"), "SOFTBANK": (RV, "JP"), "KIOXIA": (RV, "JP"), "ADVANTEST": (RV, "JP"), "IBIDEN": (RV, "JP"),
    "KR200": (RV, "KR"), "EWY": (RV, "KR"), "KORU": (RV, "KR"), "SMSN": (RV, "KR"), "SKHX": (RV, "KR"), "SKHY": (RV, "KR"), "HYUNDAI": (RV, "KR"),
    "BABA": (RV, "CN"), "CAMBRICON": (RV, "CN"), "CXMT": (RV, "CN"), "XIAOMI": (RV, "CN"), "TCNT": (RV, "CN"), "MINIMAX": (RV, "CN"),
    "AMEC": (RV, "CN"), "GIGADEV": (RV, "CN"), "SHEIN": (RV, "CN"),
    "NIFTY": (RV, "IN"), "RELIANCE": (RV, "IN"), "JIO": (RV, "IN"), "EWT": (RV, "TW"), "TSM": (RV, "TW"), "EWZ": (RV, "BR"), "NU": (RV, "BR"),
    "ASML": (RV, "NL"), "ARM": (RV, "GB"), "REVOLUT": (RV, "GB"), "SP500": (RV, "US"), "XYZ100": (RV, "US"),
}
# CFTC financial futures (treas.cot) and G10 currencies
_COT = {"ES": (RV, "US"), "NQ": (RV, "US"), "TU": (BT, "US"), "TY": (BT, "US"), "US": (BT, "US"), "EC": (FX, "EA"), "JY": (FX, "JP"),
        "BP": (FX, "GB"), "AD": (FX, "AU"), "CD": (FX, "CA"), "SF": (FX, "CH"), "NE": (FX, "NZ"), "MP": (FX, "MX"), "DX": (FX, "US")}
CCY_PAIS = {"USD": "US", "EUR": "EA", "GBP": "GB", "JPY": "JP", "CHF": "CH", "CAD": "CA", "AUD": "AU", "NZD": "NZ", "NOK": "NO",
            "SEK": "SE", "CNY": "CN", "CNH": "CN", "MXN": "MX"}


def clasifica(sym, dex=None):
    """symbol → (clase, país ISO2 | EA | GLOBAL, regla). Fixed table first, then the Hyperliquid dex rules."""
    if sym is None:
        return (None, None, None)
    s = str(sym)
    if s in _F:
        return (_F[s][0], _F[s][1], "fija")
    if dex == "":
        return (CR, "GLOBAL", "hl_cripto")  # Hyperliquid's own dex lists only crypto perps
    if dex or ":" in s:
        tick = s.split(":", 1)[-1]
        if tick in _HL:
            return (_HL[tick][0], _HL[tick][1], "fija")
        return (RV, "US", "hl_dex")  # builder dexes list single stocks (mostly US-listed, pre-IPO included)
    return (RV, "US", "por_defecto")  # ctx tickers not in the table are US stocks (NVDA, AMD...)


def _nz(x):
    """NaN → None, so values read back from Parquet compare equal to values fresh from JSON."""
    return None if isinstance(x, float) and math.isnan(x) else x


def _num(x):
    if x is None or isinstance(x, bool):
        return None if x is None else float(x)
    if isinstance(x, (int, float)):
        return None if isinstance(x, float) and (math.isnan(x) or math.isinf(x)) else float(x)
    try:
        v = float(x)
        return None if math.isnan(v) or math.isinf(v) else v
    except (TypeError, ValueError):
        return None


def _str(x):
    if x is None:
        return None
    if isinstance(x, (dict, list)):
        return json.dumps(x, separators=(",", ":"), ensure_ascii=False)
    return str(x)


def _day(tk):
    return dt.datetime.fromtimestamp(tk / 1000, dt.timezone.utc).date().isoformat()


def _plus_days(d0, n):
    return (dt.date.fromisoformat(d0) + dt.timedelta(days=int(n))).isoformat()


def _month_seq(m0, n):
    y, m = int(m0[:4]), int(m0[5:7])
    out = []
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


_OCC = re.compile(r"^([A-Z.]{1,6})(\d{6})([CP])(\d{8})$")


def occ(sym):
    m = _OCC.match(sym or "")
    if not m:
        return (None, None, None, None)
    u, e, cp, k = m.groups()
    return (u, f"20{e[:2]}-{e[2:4]}-{e[4:]}", cp, int(k) / 1000)


# ───────────────────────── extractors: one record → row tuples (key..., values...) ─────────────────────────
def g_mkt(r):
    return (r.get("d") or {}).items()


def x_mkt(s, ser, r):
    for p in ser or []:
        if len(p) >= 2:
            yield (s, p[0], _num(p[1]))


def x_yq(r):
    for s, q in (r.get("q") or {}).items():
        t = q.get("t")
        yield (s, _num(q.get("px")), _num(q.get("pc")),
               dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M") if isinstance(t, (int, float)) else None)


def x_sect(r):
    for s, ser in (r.get("m") or {}).items():
        for p in ser or []:
            if len(p) >= 3:
                yield (s, p[0], _num(p[1]), _num(p[2]))


def x_sect_pe(r):
    pe = r.get("pe") or {}
    day = _day(r["tk"])
    for s, ser in (r.get("peh") or {}).items():
        for p in ser or []:
            y = (pe.get(s) or {}).get("y") if p[0] == day else None
            yield (s, p[0], _num(p[1]), _num(y))


def x_sect_div(r):
    for s, ser in (r.get("dv") or {}).items():
        for p in ser or []:
            yield (s, p[0], _num(p[1]))


def g_lev(r):
    meta = {d[0]: d for d in r.get("def") or [] if d}
    return ((s, (ser, meta.get(s) or [s, None, None])) for s, ser in (r.get("d") or {}).items())


def x_lev(s, obj, r):
    ser, m = obj
    for p in ser or []:
        yield (s, p[0], _num(p[1]), _num(m[1]), _str(m[2]))


def x_lev_aum(r):
    day = _day(r["tk"])
    for s, v in (r.get("aum") or {}).items():
        yield (s, day, _num(v))


def x_gex(r):
    for u, g in (r.get("d") or {}).items():
        e = g.get("byE") or {}
        yield (u, _num(g.get("S")), _num(g.get("tot")), _num(g.get("tot0")), _num(g.get("vex")), _num(g.get("chx")),
               _num(g.get("flip")), _num(g.get("cw")), _num(g.get("pw")), _num(e.get("0-1d")), _num(e.get("2-7d")),
               _num(e.get("8-35d")), _num(e.get(">35d")), _num(g.get("n")), _str(g.get("proxy")))


def g_gex_strike(r):
    return ((u, g.get("byK")) for u, g in (r.get("d") or {}).items())


def x_gex_strike(u, byk, r):
    for p in byk or []:
        if len(p) >= 3:
            yield (u, _num(p[0]), _num(p[1]), _num(p[2]))


def x_poly(r):
    for it in r.get("items") or []:
        if it.get("id") is not None:
            yield (str(it["id"]), _num(it.get("p")), _num(it.get("vol")), _num(it.get("liq")))


def x_poly_m(r):
    for it in r.get("items") or []:
        if it.get("id") is not None:
            yield (str(it["id"]), _str(it.get("q")), _str(it.get("ev")), _str(it.get("o")), _str(it.get("tag")),
                   _str(it.get("end")), _str(it.get("url")), _str(it.get("cond")), _str(it.get("token")))


_TREAS = {  # series → (names of the value columns after the date, unit)
    "wt": (["impuestos_retenidos"], "$ millones"), "tga": (["tga"], "$ miles de millones"),
    "sofr": (["sofr", "sofr_p1", "sofr_p99", "sofr_volumen"], "% / $ miles de millones"),
    "effr": (["effr", "effr_objetivo_min", "effr_objetivo_max"], "%"), "rrp": (["rrp"], "$ miles de millones"),
    "srf": (["srf"], "$ miles de millones"), "cust": (["custodia_oficial_extranjera"], "$ billones"),
    "walcl": (["balance_fed"], "$ billones"),
}


def x_treas(r):
    for k, (names, u) in _TREAS.items():
        for p in r.get(k) or []:
            for i, nm in enumerate(names):
                if len(p) > i + 1:
                    yield (nm, p[0], _num(p[i + 1]), u)


def x_treas_auc(r):
    for a in r.get("auc") or []:
        yield (a.get("d"), _str(a.get("term")), _str(a.get("ty")), bool(a.get("tips")), bool(a.get("frn")), _num(a.get("y")),
               _num(a.get("btc")), _num(a.get("ind")), _num(a.get("dir")), _num(a.get("pd")), _num(a.get("amt")),
               _num(a.get("ah")), _num(a.get("med")))


def x_treas_cot(r):
    names = r.get("names") or {}
    for k, ser in (r.get("cot") or {}).items():
        for p in ser or []:
            if len(p) >= 4:
                yield (k, p[0], _str(names.get(k)), _num(p[1]), _num(p[2]), _num(p[3]))


def x_chain(r):
    st = r.get("st") or {}
    for k, ser in st.items():
        for p in ser or []:
            yield ("stablecoins", k, p[0], _num(p[1]), "$ millones")
    for c, ser in (r.get("stc") or {}).items():
        for p in ser or []:
            yield ("stablecoins_cadena", c, p[0], _num(p[1]), "$ millones")
    for p in r.get("tvl") or []:
        yield ("tvl", "total", p[0], _num(p[1]), "$ millones")
    for c, ser in (r.get("tvlc") or {}).items():
        for p in ser or []:
            yield ("tvl_cadena", c, p[0], _num(p[1]), "$ millones")
    for k, ser in (r.get("lend") or {}).items():
        for p in ser or []:
            for i, nm, u in ((1, "borrow_apy", "%"), (2, "supply_apy", "%"), (3, "utilizacion", "%"), (4, "prestado", "$ millones")):
                if len(p) > i:
                    yield ("aave_v3_" + nm, k, p[0], _num(p[i]), u)
    for k, ser in (r.get("cm") or {}).items():
        for p in ser or []:
            if len(p) >= 3:
                yield ("mvrv", k, p[0], _num(p[1]), "ratio")
                yield ("capitalizacion", k, p[0], _num(p[2]), "$ millones")


def x_etf(r):
    src = r.get("etfSrc") or {}
    for k, ser in (r.get("etf") or {}).items():
        for p in ser or []:
            yield (k, p[0], _num(p[1]), _str(src.get(k)))


def x_dots(r):
    for x in r.get("list") or []:
        yrs = x.get("yrs") or []
        for lvl, cnt in x.get("rows") or []:
            for i, y in enumerate(yrs):
                if i < len(cnt) and cnt[i]:
                    yield (x.get("d"), str(y), _num(lvl), _num(cnt[i]))


def x_nowc(r):
    for q, ser in (r.get("gdpnow") or {}).items():
        for p in ser or []:
            yield ("gdpnow", q, p[0], _num(p[1]), None, None, None)
    for q, ser in (r.get("nyfed") or {}).items():
        for p in ser or []:
            yield ("nyfed", q, p[0], _num(p[1]), _num(p[2]) if len(p) > 2 else None, None, _num(p[3]) if len(p) > 3 else None)
    for q, ser in (r.get("soko") or {}).items():
        for p in ser or []:
            yield ("sokovia", q, p[0], _num(p[1]), None, _num(p[2]) if len(p) > 2 else None, None)


def x_nowc_tr(r):
    for p in r.get("gtr") or []:
        yield ("gdpnow", p[0], _num(p[1]), _num(p[2]) if len(p) > 2 else None)
    for p in r.get("nytr") or []:
        yield ("nyfed", p[0], _num(p[1]), _num(p[2]) if len(p) > 2 else None)


_G10_SER = {"pol": "oficial", "r3": "3m", "r6": "6m", "r12": "12m", "y2": "2y"}


def x_g10(r):
    for c, ks in (r.get("last") or {}).items():
        for k, p in (ks or {}).items():
            if len(p) >= 3 and p[0]:
                yield (c, _G10_SER.get(k, k), _plus_days(p[0], p[1] or 0), _num(p[2]))


def x_g10_zq(r):
    for p in r.get("zq") or []:
        yield (p[0], _num(p[1]))


def _macro_pais(sid, s):
    if s.get("rg") == "ea" or sid.startswith("EA_"):
        return "EA"
    m = re.match(r"^IR(?:3TIB01|LTLT01)([A-Z]{2})M156N$", sid) or re.match(r"^RB([A-Z]{2})BIS$", sid)
    if m:
        c = m.group(1)
        return {"EZ": "EA", "XM": "EA", "DE": "EA"}.get(c, c)  # the Bund stands for the euro area in the terminal
    return "US"


def _series(r):
    return ((r.get("data") or {}).get("series") or {}) if "data" in r else (r.get("series") or {})


def g_macro(r):
    return _series(r).items()


def x_macro(sid, s, r):
    if True:
        if s.get("m0") and s.get("m"):
            for mo, v in zip(_month_seq(s["m0"], len(s["m"])), s["m"]):
                yield (sid, mo, "valor", _num(v))
        if s.get("L0") and s.get("L"):
            for mo, v in zip(_month_seq(s["L0"], len(s["L"])), s["L"]):
                yield (sid, mo, "nivel", _num(v))
        if s.get("mm") and s.get("d"):
            mm = s["mm"]
            end = s["d"][:7]
            y, m = int(end[:4]), int(end[5:7]) - len(mm) + 1
            while m < 1:
                y, m = y - 1, m + 12
            for mo, v in zip(_month_seq(f"{y:04d}-{m:02d}", len(mm)), mm):
                yield (sid, mo, "var_mensual", _num(v))
        for p in s.get("rc") or []:
            if isinstance(p, list) and len(p) >= 2:
                yield (sid, p[0], "obs", _num(p[1]))


def x_macro_meta(sid, s, r):
    if True:
        yield (sid, _macro_pais(sid, s), _str(s.get("n")), _str(s.get("u")), _str(s.get("t")), _str(s.get("f")), _str(s.get("a")),
               _str(s.get("g")), _str(s.get("src")) or "FRED", _num(s.get("r")))


def x_fcst(r):
    f = (r.get("data") or {}).get("fcst") if "data" in r else r.get("fcst")
    for mod, d in ((f or {}).get("m") or {}).items():
        if not isinstance(d, dict):
            continue
        tgt = d.get("target") or d.get("q") or d.get("tpAt") or d.get("at") or ""
        for k, v in d.items():
            if k == "target":
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                yield (mod, str(tgt), k, None, _str(v))
            else:
                yield (mod, str(tgt), k, _num(v), None)


_RGL = ["rec", "exp", "est", "des"]  # collector.mjs RG_LAB order


def x_regime(r):
    """the engine gives the current state, not a dated path (months with missing inputs are skipped), so one row per
    field for the last month: estado, racha, filtered and smoothed probabilities and 1/3/6 months ahead."""
    g = (r.get("data") or {}).get("regime") if "data" in r else r.get("regime")
    if not g or not g.get("last"):
        return
    m = g["last"]
    yield (m, "estado", None, _str(g.get("cur")))
    yield (m, "racha_meses", _num(g.get("run")), None)
    for pre, v in (("p_", g.get("p")), ("ps_", g.get("ps"))) + tuple((f"p{h}m_", (g.get("ahead") or {}).get(h)) for h in ("1", "3", "6")):
        for nm, x in zip(_RGL, v or []):
            yield (m, pre + nm, _num(x), None)
    for nm, x in zip(_RGL, g.get("freq") or []):
        yield (m, "frecuencia_" + nm, _num(x), None)
    for nm, x in zip(_RGL, g.get("dur") or []):
        yield (m, "duracion_media_" + nm, _num(x), None)


def x_fchist(r):
    for mod, d in (r.get("oos") or {}).items():
        cols = d.get("cols") or []
        for p in d.get("d") or []:
            v = dict(zip(cols, p[1:]))
            extra = [c for c in cols if c not in ("actual", "forecast", "naive")]
            yield (mod, p[0], _num(v.get("actual")), _num(v.get("forecast")), _num(v.get("naive")),
                   extra[0] if extra else None, _num(v.get(extra[0])) if extra else None)


def _ms(x):
    return dt.datetime.fromtimestamp(x / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if isinstance(x, (int, float)) else _str(x)


def x_fclog(r):
    for x in r.get("log") or []:
        yield (_str(x.get("id")), _str(x.get("k")), _str(x.get("rel")), _str(x.get("T")), _num(x.get("f")), _num(x.get("se")),
               _str(x.get("cons")), _str(x.get("prior")), _num(x.get("ar")), _num(x.get("skill")), _num(x.get("p")),
               _ms(x.get("first")), _ms(x.get("lt")))


def x_opt_flag(r):
    for p in r.get("flag") or []:
        p = list(p) + [None] * 10
        u, e, cp, k = occ(p[0])
        yield (r.get("asof"), p[0], u, e, cp, k, _num(p[1]), _num(p[2]), _num(p[3]), _num(p[4]), _num(p[5]), _str(p[6]),
               _num(p[7]), _num(p[8]), _num(p[9]), bool(r.get("final")))


def x_opt_conf(r):
    for p in r.get("conf") or []:
        p = list(p) + [None] * 5
        u, e, cp, k = occ(p[0])
        yield (r.get("asof"), p[0], u, e, cp, k, _str(p[1]), _num(p[2]), _num(p[3]), _num(p[4]))


def x_opt_sum(r):
    for p in r.get("sum") or []:
        p = list(p) + [None] * 10
        yield (r.get("asof"), p[0], _num(p[1]), _num(p[2]), _num(p[3]), _num(p[4]), _num(p[5]), _num(p[6]), _num(p[7]),
               _num(p[8]), _num(p[9]), bool(r.get("final")))


def x_ctx(r):
    yield (r.get("k"), _num(r.get("mark")), _num(r.get("funding")), _num(r.get("oi")), _num(r.get("vol")), _num(r.get("prev")))


def x_hluniv(r):
    for p in r.get("list") or []:
        c, d, px, v, pv, f, oi = (list(p) + [None] * 7)[:7]
        yield (c, d, _num(px), _num(v), _num(pv), _num(f), _num(oi))


def x_cflow(r):
    for p in r.get("liq") or []:
        if len(p) >= 5:
            yield (r.get("coin"), dt.datetime.fromtimestamp(p[0] / 1000, dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
                   _num(p[1]), _num(p[2]), _num(p[3]), _num(p[4]))


# ───────────────────────── table specs ─────────────────────────
class T:
    """nombre · tipo raw · extractor · columns [(name, type f|s|b)] · number of key columns · modo 'cambios' (change log) |
    'todo' (every row) · gap (ms between records used, 0 = all) · classification (sym column | fixed) · CSV path.
    grp(record) → (group key, sub-object): a group whose sub-object is identical to the one seen last is skipped
    (it cannot hold a change), then fn(group key, sub-object, record) gives the rows. Without grp, fn(record)."""

    def __init__(self, nombre, tipo, fn, cols, nkey, carpeta, desc, fuente, freq, modo="cambios", gap=0,
                 sym=None, dex=None, pais=None, clase=None, pais_col=None, split=None, grp=None):
        self.__dict__.update(locals())
        del self.__dict__["self"]


M5, P7, F4, C3 = "5 Mercados", "7 Posicionamiento y flujos", "4 Forecasts y sorpresas", "3 Macro por pais"
S, F, B = "s", "f", "b"
TABLES = [
    T("mercado_diario", "mkt", x_mkt, [("sym", S), ("fecha", S), ("close", F)], 2, M5 + "/{clase}/mercado_diario.csv",
      "Cierres diarios de Yahoo (índices, ETFs, futuros, FX, VIX, cripto), ~2 años por símbolo; el día en curso cambia hasta el cierre.",
      "Yahoo Finance", "diaria (grabado cada 6 h)", sym="sym", split="clase", grp=g_mkt),
    T("yahoo_quotes", "yq", x_yq, [("sym", S), ("px", F), ("cierre_previo", F), ("hora_cotizacion_utc", S)], 1,
      M5 + "/{clase}/yahoo_cotizaciones.csv", "Cotización en vivo de tipos, futuros del Tesoro, DXY, VIX y MOVE.",
      "Yahoo Finance", "15 min", sym="sym", split="clase"),
    T("sectores", "sect", x_sect, [("sym", S), ("mes", S), ("close_ajustado", F), ("close", F)], 2,
      M5 + "/{clase}/mensual_largo.csv", "Cierres mensuales desde el inicio de cada ETF de sector, FX y oro (ajustado por dividendos y sin ajustar).",
      "Yahoo Finance", "mensual (grabado cada hora)", sym="sym", split="clase"),
    T("sectores_pe", "sect", x_sect_pe, [("sym", S), ("fecha", S), ("pe", F), ("rentabilidad_div_pct", F)], 2,
      M5 + "/Renta variable/sectores_pe.csv", "PER (trailing) diario de los ETFs de sector y rentabilidad por dividendo del día.",
      "Yahoo Finance", "diaria", sym="sym"),
    T("sectores_dividendos", "sect", x_sect_div, [("sym", S), ("fecha", S), ("dividendo", F)], 2,
      M5 + "/Renta variable/sectores_dividendos.csv", "Dividendos pagados por los ETFs de sector (fecha ex).", "Yahoo Finance", "por evento", sym="sym"),
    T("apalancados", "lev", x_lev, [("sym", S), ("fecha", S), ("close", F), ("palanca", F), ("tema", S)], 2,
      P7 + "/apalancados/apalancados_diario.csv", "ETFs apalancados: cierre diario, palanca (±2/3x) y tema.", "Yahoo Finance",
      "diaria (grabado cada 15 min)", pais="US", clase=RV, grp=g_lev),
    T("apalancados_aum", "lev", x_lev_aum, [("sym", S), ("fecha", S), ("aum_usd", F)], 2, P7 + "/apalancados/apalancados_aum.csv",
      "Patrimonio (AUM) de cada ETF apalancado el día que se supo.", "Yahoo Finance", "diaria", pais="US", clase=RV),
    T("gex", "gex", x_gex, [("subyacente", S), ("spot", F), ("gex_total", F), ("gex_0_1d", F), ("vanna", F), ("charm", F),
                            ("flip", F), ("call_wall", F), ("put_wall", F), ("gex_venc_0_1d", F), ("gex_venc_2_7d", F),
                            ("gex_venc_8_35d", F), ("gex_venc_mas35d", F), ("n_contratos", F), ("proxy", S)], 1,
      P7 + "/GEX/gex_resumen.csv", "Gamma de dealers por subyacente ($ por 1 % de movimiento): total, 0DTE, vanna, charm, nivel flip, muros call/put, por vencimiento.",
      "Cboe (cálculo del motor)", "15 min", pais="US", clase=VO),
    T("gex_strike", "gex", x_gex_strike, [("subyacente", S), ("strike", F), ("gex_call", F), ("gex_put", F)], 2,
      P7 + "/GEX/gex_strike.csv", "Gamma por strike (±12 % del spot), muestreada una vez por hora.", "Cboe (cálculo del motor)", "1 h",
      gap=3600000, pais="US", clase=VO, grp=g_gex_strike),
    T("polymarket", "poly", x_poly, [("id", S), ("precio", F), ("volumen", F), ("liquidez", F)], 1, "8 Prediccion/polymarket_precios.csv",
      "Precio (probabilidad implícita), volumen acumulado y liquidez de los mercados de Polymarket seguidos.", "Polymarket", "15 min",
      pais="GLOBAL", clase=PR),
    T("polymarket_mercados", "poly", x_poly_m, [("id", S), ("pregunta", S), ("evento", S), ("resultado", S), ("tema", S), ("cierre", S),
                                                ("url", S), ("condicion", S), ("token", S)], 1, "8 Prediccion/polymarket_mercados.csv",
      "Ficha de cada mercado de Polymarket (pregunta, evento, resultado cotizado, tema, fecha de cierre).", "Polymarket", "cuando cambia",
      pais="GLOBAL", clase=PR),
    T("tesoro", "treas", x_treas, [("serie", S), ("fecha", S), ("valor", F), ("unidad", S)], 2, M5 + "/Bonos y tipos/tesoro_liquidez.csv",
      "Liquidez del dólar: TGA, impuestos retenidos, SOFR (y percentiles, volumen), EFFR, reverse repo, SRF, custodia oficial extranjera, balance de la Fed.",
      "Treasury FiscalData · NY Fed · FRED", "diaria / semanal (grabado cada hora)", pais="US", clase=BT),
    T("subastas_tesoro", "treas", x_treas_auc, [("fecha", S), ("plazo", S), ("tipo", S), ("tips", B), ("frn", B), ("rendimiento", F),
                                                ("bid_to_cover", F), ("indirectos_pct", F), ("directos_pct", F), ("dealers_pct", F),
                                                ("importe_mm", F), ("adjudicado_en_max_pct", F), ("rendimiento_mediano", F)], 3,
      M5 + "/Bonos y tipos/subastas_tesoro.csv", "Subastas de notes y bonds del Tesoro: rendimiento, demanda y reparto por tipo de pujador.",
      "TreasuryDirect", "por subasta", pais="US", clase=BT),
    T("cftc_financieros", "treas", x_treas_cot, [("mercado", S), ("fecha", S), ("nombre", S), ("asset_mgr_neto_pct_oi", F),
                                                 ("lev_money_neto_pct_oi", F), ("dealers_neto_pct_oi", F)], 2,
      P7 + "/CFTC/cftc_futuros_financieros.csv", "CFTC TFF: posición neta en % del interés abierto de gestoras, fondos apalancados y dealers (fecha = martes del informe).",
      "CFTC", "semanal", sym="mercado"),
    T("onchain", "chain", x_chain, [("grupo", S), ("serie", S), ("fecha", S), ("valor", F), ("unidad", S)], 3,
      P7 + "/stablecoins/onchain.csv", "Stablecoins (total, USDT, USDC, por cadena), TVL DeFi (total y por cadena), Aave v3 USDC/USDT y MVRV de BTC/ETH.",
      "DefiLlama · Coin Metrics", "diaria (grabado cada hora)", pais="GLOBAL", clase=CR),
    T("etf_cripto", "chain", x_etf, [("activo", S), ("fecha", S), ("flujo_mm", F), ("fuente", S)], 2, P7 + "/ETF/etf_cripto_flujos.csv",
      "Flujos netos diarios de los ETF al contado de bitcoin y ether en EE. UU. ($ millones).", "SoSoValue · Farside", "diaria",
      pais="US", clase=CR),
    T("dots", "dots", x_dots, [("reunion", S), ("anio", S), ("tipo", F), ("n_participantes", F)], 3, C3 + "/US/banco_central/fed_dots.csv",
      "Dot plot de la Fed: cuántos participantes ven cada tipo a final de cada año (LR = largo plazo).", "Federal Reserve", "trimestral",
      pais="US", clase=BT),
    T("nowcast", "nowc", x_nowc, [("fuente", S), ("trimestre", S), ("fecha", S), ("valor", F), ("banda_lo", F), ("error_std", F),
                                  ("banda_hi", F)], 3, F4 + "/nowcasts.csv",
      "Nowcast del PIB real de EE. UU. (% anualizado) por trimestre y día: GDPNow, NY Fed (banda 80 %) y puente Sokovia (con su error).",
      "Atlanta Fed · NY Fed · Sokovia", "diaria", pais="US", clase=MA),
    T("nowcast_acierto", "nowc", x_nowc_tr, [("fuente", S), ("trimestre", S), ("nowcast_final", F), ("pib_real", F)], 2,
      F4 + "/nowcasts_acierto.csv", "Último nowcast de cada trimestre frente al PIB publicado.", "Atlanta Fed · NY Fed", "trimestral", pais="US", clase=MA),
    T("g10", "g10", x_g10, [("divisa", S), ("serie", S), ("fecha", S), ("valor", F)], 3, C3 + "/{pais}/banco_central/g10_tipos.csv",
      "Tipo oficial, tipos a 3/6/12 meses y 2 años de cada divisa G10 (la fuente del propio emisor), último dato conocido.",
      "Bancos centrales y tesoros G10 (ver research/sokoresearch/g10.py)", "diaria (grabado cada 6 h)", pais_col="divisa", clase=BT, split="pais"),
    T("fed_funds_futuros", "g10", x_g10_zq, [("mes", S), ("tipo_implicito", F)], 1, C3 + "/US/banco_central/fed_funds_futuros.csv",
      "Tipo medio de fed funds implícito en los futuros ZQ por mes.", "CBOT vía Yahoo", "diaria", pais="US", clase=BT),
    T("macro_obs", "macro", x_macro, [("id", S), ("fecha", S), ("campo", S), ("valor", F)], 3, C3 + "/{pais}/macro_obs.csv",
      "Panel macro del terminal (207 series): valor mostrado (transformado según la ficha), nivel mensual, variación mensual y observaciones recientes diarias/semanales.",
      "FRED · BLS · BEA · ECB · Eurostat", "cuando cambia", pais_col="id", split="pais", grp=g_macro, clase=MA),
    T("macro_series", "macro", x_macro_meta, [("id", S), ("pais", S), ("nombre", S), ("unidad", S), ("transformacion", S), ("freq", S),
                                              ("area", S), ("grupo", S), ("fuente", S), ("signo", F)], 1, C3 + "/{pais}/macro_series.csv",
      "Ficha de cada serie del panel macro: nombre, unidad, transformación, frecuencia, área y fuente.", "FRED · BLS · BEA · ECB · Eurostat",
      "cuando cambia", pais_col="pais", split="pais", grp=g_macro, clase=MA),
    T("fcst_sokovia", "macro", x_fcst, [("modelo", S), ("target", S), ("campo", S), ("valor", F), ("texto", S)], 3,
      F4 + "/Sokovia/fcst_sokovia.csv",
      "Previsión Sokovia de cada modelo para su próximo dato (f, se) y su validación fuera de muestra (rmse, skill, DM, p, acierto).",
      "Sokovia (collector.mjs buildForecasts)", "cuando cambia", pais="US", clase=MA),
    T("regimen_sokovia", "macro", x_regime, [("ultimo_mes", S), ("campo", S), ("valor", F), ("texto", S)], 2,
      F4 + "/Sokovia/regimen_sokovia.csv",
      "Régimen macro (HMM de 4 estados: rec = crecimiento↑ inflación↓, exp = ambos↑, est = estanflación, des = ambos↓) estado actual, probabilidades filtradas/suavizadas y a 1/3/6 meses.",
      "Sokovia (collector.mjs buildRegime)", "mensual", pais="US", clase=MA),
    T("fchist_oos", "fchist", x_fchist, [("modelo", S), ("ref", S), ("actual", F), ("forecast", F), ("naive", F), ("extra_nombre", S),
                                         ("extra", F)], 2, F4 + "/Sokovia/fchist_oos.csv",
      "Ruta fuera de muestra de cada modelo Sokovia: dato, previsión y regla ingenua por periodo (datos revisados).",
      "Sokovia (collector.mjs fcRun)", "cuando cambia", pais="US", clase=MA),
    T("fclog", "fchist", x_fclog, [("id", S), ("modelo", S), ("publicacion", S), ("ref", S), ("f", F), ("se", F), ("consenso", S),
                                   ("previo", S), ("actual", F), ("skill", F), ("p", F), ("primera_vez_utc", S), ("ultima_vez_utc", S)], 1,
      F4 + "/Sokovia/fclog.csv", "Valor Sokovia congelado antes de cada publicación, con consenso, previo y primer dato.",
      "Sokovia (collector.mjs fclog)", "por publicación", pais="US", clase=MA),
    T("opc_escaner", "opt", x_opt_flag, [("asof", S), ("contrato", S), ("subyacente", S), ("vencimiento", S), ("cp", S), ("strike", F),
                                          ("volumen", F), ("oi", F), ("precio", F), ("bid", F), ("ask", F), ("lado", S), ("iv", F),
                                          ("delta", F), ("vol_rel", F), ("final", B)], 2, "6 Opciones/Escaner/flags.csv",
      "Escáner de opciones: contratos lejos del dinero con volumen inusual (volumen > OI, prima ≥ $50k), lado por precio vs bid/ask.",
      "Tradier (escáner del motor)", "por pasada", pais="US", clase=RV),
    T("opc_escaner_conf", "opt", x_opt_conf, [("asof", S), ("contrato", S), ("subyacente", S), ("vencimiento", S), ("cp", S), ("strike", F),
                                               ("dia_flag", S), ("volumen", F), ("oi_antes", F), ("oi_despues", F)], 2,
      "6 Opciones/Escaner/confirmaciones_oi.csv", "Flags del día anterior con el OI nuevo: si el volumen abrió posición.",
      "Tradier (escáner del motor)", "diaria", pais="US", clase=RV),
    T("opc_escaner_resumen", "opt", x_opt_sum, [("asof", S), ("subyacente", S), ("spot", F), ("cambio_pct", F), ("vol_calls", F),
                                                 ("vol_puts", F), ("prima_calls", F), ("prima_puts", F), ("vol_lejos", F),
                                                 ("vol_lejos_vs_mediana", F), ("volumen_medio_usd", F), ("final", B)], 2,
      "6 Opciones/Escaner/resumen_subyacentes.csv", "Resumen por subyacente de cada pasada del escáner.", "Tradier (escáner del motor)",
      "por pasada", pais="US", clase=RV),
    T("hl_ctx", "ctx", x_ctx, [("mercado", S), ("mark", F), ("funding", F), ("oi", F), ("volumen_24h", F), ("cierre_previo", F)], 1,
      M5 + "/{clase}/hyperliquid_mercados.csv", "Hyperliquid, mercados seguidos por el terminal: mark, funding horario, interés abierto, volumen.",
      "Hyperliquid", "5 min", modo="todo", sym="mercado", split="clase"),
    T("hl_universo", "hluniv", x_hluniv, [("coin", S), ("dex", S), ("px", F), ("volumen_24h", F), ("cierre_previo", F), ("funding", F),
                                          ("oi", F)], 2, M5 + "/{clase}/hyperliquid_universo.csv",
      "Todo el catálogo de Hyperliquid (cripto y dexes HIP-3 de acciones, materias primas, FX) cada hora.", "Hyperliquid", "1 h",
      modo="todo", sym="coin", dex="dex", split="clase"),
    T("liquidaciones", "cflow", x_cflow, [("coin", S), ("minuto_utc", S), ("largos_usd", F), ("cortos_usd", F), ("px_largos", F),
                                          ("px_cortos", F)], 2, P7 + "/liquidaciones/liquidaciones_minuto.csv",
      "Liquidaciones por minuto (todas las bolsas del motor): importe y precio medio de largos y cortos liquidados.",
      "Binance · Bybit · OKX · Hyperliquid", "por minuto", pais="GLOBAL", clase=CR),
]
BY_NAME = {t.nombre: t for t in TABLES}


# ───────────────────────── engine ─────────────────────────
def _log(m):
    print(f"[tablas] {m}", flush=True)


def _read_records(path, tk_min):
    out = []
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                tk = r.get("tk")
                if isinstance(tk, (int, float)) and tk > tk_min:
                    out.append(r)
    except (EOFError, OSError):
        pass  # a gzip member cut by a crash: keep what was read before it
    return out


_PA = {"s": pa.string(), "f": pa.float64(), "b": pa.bool_()}


def _schema(t):
    return pa.schema([("tk", pa.timestamp("ms", tz="UTC"))] + [(c, _PA[ty]) for c, ty in t.cols])


def _to_table(t, rows):
    cols = list(zip(*rows)) if rows else [[] for _ in range(len(t.cols) + 1)]
    arrs = [pa.array(cols[0], type=pa.int64()).cast(pa.timestamp("ms", tz="UTC"))]
    for i, (c, ty) in enumerate(t.cols):
        arrs.append(pa.array(list(cols[i + 1]), type=_PA[ty]))
    return pa.Table.from_arrays(arrs, schema=_schema(t))


def _classify_cols(t, tbl):
    """adds clase / pais columns from the symbol (or the fixed values of the table)."""
    n = tbl.num_rows
    if t.sym:
        syms = tbl.column(t.sym).to_pylist()
        dexs = tbl.column(t.dex).to_pylist() if t.dex else [None] * n
        cache, cl, pa_ = {}, [], []
        for s, d in zip(syms, dexs):
            k = (s, d)
            if k not in cache:
                cache[k] = clasifica(s, d) if t.nombre != "cftc_financieros" else (*_COT.get(s, (None, None)), "fija")
            cl.append(cache[k][0])
            pa_.append(cache[k][1])
    elif t.pais_col:
        vals = tbl.column(t.pais_col).to_pylist()
        if t.pais_col == "divisa":
            pa_ = [CCY_PAIS.get(v, v) for v in vals]
        elif t.pais_col == "pais":
            pa_ = vals
        else:  # macro ids: country from the series sheet
            meta = _MACRO_PAIS
            pa_ = [meta.get(v) or _macro_pais(v, {}) for v in vals]
        cl = [t.clase] * n
    else:
        cl, pa_ = [t.clase] * n, [t.pais] * n
    if "pais" not in tbl.column_names:
        tbl = tbl.append_column("pais", pa.array(pa_, type=pa.string()))
    if "clase" not in tbl.column_names:
        tbl = tbl.append_column("clase", pa.array(cl, type=pa.string()))
    return tbl


_MACRO_PAIS = {}


def _sort(t, tbl):
    keys = [("tk", "ascending")] + [(c, "ascending") for c, _ in t.cols[: t.nkey]]
    return tbl.sort_by(keys)


def _write(tbl, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    pq.write_table(tbl, tmp, compression="zstd")
    tmp.replace(dst)


def _slug(s):
    s = (s or "sin_clasificar").lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _state_from(t, old):
    """last value per key from an existing table (change log) → {key: vals}."""
    last = {}
    if old is None or old.num_rows == 0 or t.modo != "cambios":
        return last
    cols = [old.column(c).to_pylist() for c, _ in t.cols]
    for row in zip(*cols):  # sorted by tk: the last one wins
        row = tuple(_nz(x) for x in row)
        last[row[: t.nkey]] = row[t.nkey:]
    return last


def _rows_of(t, r, memo):
    if not t.grp:
        yield from t.fn(r)
        return
    for gk, obj in t.grp(r):
        if gk in memo and memo[gk] == obj:  # deep equality in C, stops at the first difference
            continue
        memo[gk] = obj
        yield from t.fn(gk, obj, r)


def _process_type(tipo, tdir, tabs, out_dir, st, full, now_ms):
    files = sorted(tdir.glob("*.ndjson.gz")) if tdir.exists() else []
    sig = {f.name: [f.stat().st_size, f.stat().st_mtime_ns] for f in files}
    ts = st.get(tipo) or {}
    fresh = full or ts.get("v") != VERSION or any(not (out_dir / f"{t.nombre}.parquet").exists() for t in tabs)
    if fresh:
        ts = {"v": VERSION, "files": {}, "tk": 0, "gap": {}}
    changed = [f for f in files if ts["files"].get(f.name) != sig[f.name]]
    if not changed:
        return ts, None, 0
    tk0 = ts["tk"]
    recs = []
    for f in changed:
        recs.extend(_read_records(f, tk0))
    recs = [r for r in recs if r["tk"] <= now_ms + 60000]  # a clock jump must not write the future
    recs.sort(key=lambda r: r["tk"])
    result = {}
    for t in tabs:
        old = None if fresh else pq.read_table(out_dir / f"{t.nombre}.parquet")
        if old is not None:
            old = old.select(["tk"] + [c for c, _ in t.cols])
        last = _state_from(t, old)
        gap_last = (ts.get("gap") or {}).get(t.nombre, 0)
        new, memo = [], {}
        for r in recs:
            tk = int(r["tk"])
            if t.gap and tk - gap_last < t.gap:
                continue
            got = False
            try:
                if t.modo == "todo":
                    for row in _rows_of(t, r, memo):
                        got = True
                        new.append((tk, *row))
                else:
                    cur = {}  # one value per key and record: a key repeated inside a document keeps its last value
                    for row in _rows_of(t, r, memo):
                        got = True
                        cur[row[: t.nkey]] = row[t.nkey:]
                    for k, v in cur.items():
                        if last.get(k) != v:
                            last[k] = v
                            new.append((tk, *k, *v))
            except Exception as e:  # one bad record never stops the table
                _log(f"{t.nombre}: record {tk} skipped ({type(e).__name__}: {e})")
            if got and t.gap:
                gap_last = tk
        ts.setdefault("gap", {})[t.nombre] = gap_last
        tbl = _to_table(t, new)
        if old is not None:
            tbl = pa.concat_tables([old, tbl])
        result[t.nombre] = _sort(t, tbl)
    ts["files"] = sig if fresh else {**ts["files"], **sig}
    ts["tk"] = max([tk0] + [int(r["tk"]) for r in recs])
    return ts, result, len(recs)


def _entry(t, nombre, parquet, pais, clase, carpeta, filas, tk_max, extra=None):
    e = {"nombre": nombre, "pais": pais, "clase": clase, "carpeta": carpeta, "fuente": t.fuente, "freq": t.freq, "desc": t.desc,
         "parquet": str(parquet), "filas": filas, "tk_max": tk_max, "tabla": t.nombre}
    if extra:
        e.update(extra)
    return e


def _resume(col):
    """the table-level country / class for the catalogue: the one value, or the values joined (up to 4), or «varios»."""
    vals = sorted({v for v in col if v is not None})
    return vals[0] if len(vals) == 1 else " · ".join(vals) if 1 < len(vals) <= 4 else "varios" if vals else None


def _entries(t, tbl, out_dir):
    """write the classified table, its parts, and return the catalogue entries (one per CSV)."""
    tbl = _classify_cols(t, tbl)
    _write(tbl, out_dir / f"{t.nombre}.parquet")
    tkm = tbl.column("tk").to_pylist()
    tk_max = max(tkm).isoformat() if tkm else None
    if not t.split:
        return [_entry(t, t.nombre, out_dir / f"{t.nombre}.parquet", t.pais or _resume(tbl.column("pais").to_pylist()),
                       t.clase or _resume(tbl.column("clase").to_pylist()), t.carpeta, tbl.num_rows, tk_max)]
    out = []
    col = tbl.column(t.split).to_pylist()
    parts = sorted({c for c in col if c is not None}) + ([None] if None in col else [])
    import pyarrow.compute as pc
    for p in parts:
        sub = tbl.filter(pc.is_null(tbl.column(t.split)) if p is None else pc.equal(tbl.column(t.split), p))
        name = f"{t.nombre}_{_slug(p)}"
        dst = out_dir / "_partes" / f"{name}.parquet"
        _write(sub, dst)
        lbl = p or ("Sin clasificar" if t.split == "clase" else "GLOBAL")
        carpeta = t.carpeta.replace("{clase}", lbl).replace("{pais}", lbl)
        tks = sub.column("tk").to_pylist()
        out.append(_entry(t, name, dst, p if t.split == "pais" else t.pais or _resume(sub.column("pais").to_pylist()),
                          p if t.split == "clase" else t.clase or _resume(sub.column("clase").to_pylist()), carpeta, sub.num_rows,
                          max(tks).isoformat() if tks else None, {"tabla_canonica": str(out_dir / f"{t.nombre}.parquet")}))
    return out


def _clasif_table(out_dir):
    """symbol → class / country for every symbol seen in the market tables (plus the fixed list)."""
    rows = {}
    for s, (c, p, n) in _F.items():
        rows[(s, "")] = (s, "", c, p, n, "fija")
    for nombre, col, dex in (("mercado_diario", "sym", None), ("yahoo_quotes", "sym", None), ("sectores", "sym", None),
                             ("hl_ctx", "mercado", None), ("hl_universo", "coin", "dex"), ("apalancados", "sym", None)):
        f = out_dir / f"{nombre}.parquet"
        if not f.exists():
            continue
        cols = [col] + ([dex] if dex else [])
        tb = pq.read_table(f, columns=cols + ["clase", "pais"]).group_by(cols + ["clase", "pais"]).aggregate([])
        for r in tb.to_pylist():
            k = (r[col], r.get(dex) or "")
            if k not in rows:
                c, p, regla = clasifica(r[col], r.get(dex)) if nombre != "apalancados" else (r["clase"], r["pais"], "tabla")
                rows[k] = (r[col], r.get(dex) or "", r["clase"], r["pais"], _F.get(r[col], (0, 0, None))[2], regla)
    data = sorted(rows.values(), key=lambda x: (x[0] or "", x[1]))
    names = ["simbolo", "dex", "clase", "pais", "nombre", "regla"]
    tbl = pa.Table.from_arrays([pa.array([d[i] for d in data], type=pa.string()) for i in range(6)], names=names)
    _write(tbl, out_dir / "clasificacion.parquet")
    return {"nombre": "clasificacion", "pais": None, "clase": None, "carpeta": M5 + "/clasificacion_simbolos.csv",
            "fuente": "Sokovia (tabla fija en tablas.py)", "freq": "cuando cambia",
            "desc": "Clase de activo y país de cada símbolo de las tablas de mercado (regla: fija = tabla a mano; hl_dex / hl_cripto = por dex de Hyperliquid).",
            "parquet": str(out_dir / "clasificacion.parquet"), "filas": tbl.num_rows, "tk_max": None, "tabla": "clasificacion"}


def build(eng: Path, full: bool = False, only=None) -> list:
    """Unfold every raw type into its tables under eng/db/tablas. Returns one catalogue entry per CSV to mirror."""
    eng = Path(eng)
    raw, out_dir = eng / "db" / "raw", eng / "db" / "tablas"
    out_dir.mkdir(parents=True, exist_ok=True)
    stf = out_dir / "_estado.json"
    try:
        st = json.loads(stf.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    now_ms = int(time.time() * 1000)
    types = {}
    for t in TABLES:
        if only and t.tipo not in only and t.nombre not in only:
            continue
        types.setdefault(t.tipo, []).append(t)
    # macro first: the country of each macro id comes from its series sheet
    order = sorted(types, key=lambda x: (x != "macro", x))
    entries, t0 = [], time.time()
    for tipo in order:
        tabs = types[tipo]
        t1 = time.time()
        try:
            ts, res, n = _process_type(tipo, raw / tipo, tabs, out_dir, st, full, now_ms)
            cached = ts.get("entries")
            if res is None and cached and all(Path(e["parquet"]).exists() for e in cached):
                for e in cached:  # the CSV path of an unsplit table follows the spec (it may have moved since)
                    t0_ = BY_NAME.get(e.get("tabla"))
                    if t0_ is not None and not t0_.split:
                        e["carpeta"] = t0_.carpeta
                entries.extend(cached)  # nothing new for this type: keep the files and entries as they are
                st[tipo] = ts
                continue
            res = res or {}
            mine = []
            for t in sorted(tabs, key=lambda x: x.nombre != "macro_series"):  # macro_obs takes its country from the sheet
                tbl = res.get(t.nombre)
                if tbl is None:
                    f = out_dir / f"{t.nombre}.parquet"
                    if not f.exists():
                        continue
                    tbl = pq.read_table(f)
                    tbl = tbl.select(["tk"] + [c for c, _ in t.cols])
                if t.nombre == "macro_series":
                    _MACRO_PAIS.update(dict(zip(tbl.column("id").to_pylist(), tbl.column("pais").to_pylist())))
                mine.extend(_entries(t, tbl, out_dir))
            entries.extend(mine)
            ts["entries"] = mine
            st[tipo] = ts  # only after every table of the type was written
            _log(f"{tipo}: {n} new records, {time.time() - t1:.1f} s")
        except Exception as e:
            st.pop(tipo, None)  # its tables may be half written: rebuild this type from zero next time
            _log(f"{tipo}: FAILED {type(e).__name__}: {e}")
            traceback.print_exc()
    try:
        entries.append(_clasif_table(out_dir))
    except Exception as e:
        _log(f"clasificacion: FAILED {e}")
    tmp = stf.with_name(stf.name + ".tmp")
    tmp.write_text(json.dumps(st, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(stf)
    _log(f"{len(entries)} CSV entries, {time.time() - t0:.1f} s")
    return entries


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    eng = Path(a[0]) if a else Path.home() / ".terminal-geomacro"
    es = build(eng, full="--full" in sys.argv)
    for e in es:
        print(f"{e['filas']:>9}  {e['carpeta']}")
