"""Sokovia: keeps the database up to date and mirrors it into a folder on the Desktop you can browse.

  python daily.py completo   once a day (07:00): update the repo, compact, refresh every backfill, rebuild every table
                             (tablas, macro by country, Tradier, quality) and mirror everything into «Sokovia Datos»;
                             then starts the Tradier backfill of live contracts in the background
  python daily.py rapido     every hour: today's tabular recordings, the light tables (Polymarket, Yahoo, GEX, Treasury),
                             macro by country, the mirror of what changed and ESTADO.html; starts `tradier_cap auto`
                             (the Tradier snapshot that is due, if any) in the background

Run by the scheduled tasks "Sokovia Diario" and "Sokovia Estado". Log: autorun/daily.log. Only one run at a time
(autorun/daily.lock, taken over after 2 h). It never reads config.json (tradier_cap reads its own token).

Folders (the PC defaults; each one can be changed for a test): SOKO_ENG (engine folder, ~/.terminal-geomacro),
SOKO_OUT (the mirror, ~/Desktop/Sokovia Datos), SOKO_REPO (the repo clone, ~/Desktop/Terminals Sokovia/sokovia-termianl).
SOKO_SKIP=step,step skips steps by name (for tests); SOKO_TRADIER=0 does not start Tradier."""
import datetime as dt
import html
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Madrid")
except Exception:  # Windows without tzdata: Madrid by the EU rule (last Sunday of March / October, 01:00 UTC)
    class _Madrid(dt.tzinfo):
        def _dst(self, d):
            y = d.year
            a = dt.datetime(y, 3, 31) - dt.timedelta(days=(dt.datetime(y, 3, 31).weekday() + 1) % 7)
            b = dt.datetime(y, 10, 31) - dt.timedelta(days=(dt.datetime(y, 10, 31).weekday() + 1) % 7)
            u = d.replace(tzinfo=None) - dt.timedelta(hours=1)
            return a.replace(hour=1) <= u < b.replace(hour=1)

        def utcoffset(self, d):
            return dt.timedelta(hours=2 if d and self._dst(d) else 1)

        def dst(self, d):
            return dt.timedelta(hours=1 if d and self._dst(d) else 0)

        def tzname(self, d):
            return "CEST" if d and self._dst(d) else "CET"
    TZ = _Madrid()

HOME = Path.home()
ENG = Path(os.environ.get("SOKO_ENG") or HOME / ".terminal-geomacro")
DB = ENG / "db"
AUTO = ENG / "autorun"
REPO = Path(os.environ.get("SOKO_REPO") or HOME / "Desktop" / "Terminals Sokovia" / "sokovia-termianl")
OUT = Path(os.environ.get("SOKO_OUT") or HOME / "Desktop" / "Sokovia Datos")
LOG = AUTO / "daily.log"
SKIP = {x.strip() for x in os.environ.get("SOKO_SKIP", "").split(",") if x.strip()}
TABULARES = ("ctx", "hluniv", "cflow")  # raw types still exported day by day to «2 Grabacion diaria»
LIGEROS = ["poly", "yq", "gex", "treas"]  # tablas rebuilt every hour
WIN = os.name == "nt"
NOWIN = 0x08000000 if WIN else 0  # CREATE_NO_WINDOW

os.environ["SOKO_ENGINE"] = str(ENG)  # sokoresearch.paths and tradier_cap read it
os.environ.setdefault("SOKO_ENG", str(ENG))
sys.path.insert(0, str(REPO / "research"))


def log(m):
    line = f"{dt.datetime.now(TZ):%Y-%m-%d %H:%M:%S} {m}"
    print(line, flush=True)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        if LOG.exists() and LOG.stat().st_size > 2e6:
            LOG.replace(LOG.with_suffix(".log.old"))
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


HIST_DESC = {
    "yahoo_daily": "Precios diarios (apertura, máximo, mínimo, cierre) del S&P 500 y el oro desde 1970 (Yahoo).",
    "fred_daily": "Tipos de interés y divisas diarios desde 1962 (FRED, Reserva Federal de St. Louis).",
    "alfred_releases": "Primer dato publicado de nóminas, IPC subyacente y paro desde 1999 (ALFRED).",
    "rates_3m": "Tipos a 3 meses por divisa, mensuales desde 1956.",
    "cftc_legacy": "Posicionamiento de grandes especuladores (COT de la CFTC) en 10 mercados desde 1986.",
    "eia_futures": "Futuros NYMEX de petróleo WTI, gasóleo, gas Henry Hub y gasolina, 1980-2024 (EIA dejó de publicarlos).",
    "squeeze_gex": "Exposición gamma de opciones del S&P 500 (GEX) desde 2011 (SqueezeMetrics).",
    "binance_funding": "Funding de los perpetuos de Binance cada 8 h desde 2019.",
    "binance_klines_8h": "Velas de 8 h de Binance desde 2019.",
    "hl_funding": "Funding horario de Hyperliquid desde 2023.",
    "hl_candles_1h": "Velas de 1 h de Hyperliquid (los últimos meses que da la API).",
    "coinmetrics": "Precio, capitalización y MVRV de bitcoin y ether desde 2010 (Coin Metrics).",
    "stablecoins": "Oferta total de stablecoins desde 2017 (DefiLlama).",
    "etf_flows": "Flujos diarios de los ETF de bitcoin al contado (solo lo que guarda el motor).",
}
RAW_DESC = {
    "ctx": "Hyperliquid por mercado: precio, funding, interés abierto, volumen (cada 5 min).",
    "hluniv": "Todo el catálogo de Hyperliquid con funding e interés abierto (cada hora).",
    "cflow": "Liquidaciones según llegan.",
    "lev": "ETF apalancados.", "gex": "Exposición gamma de opciones (cada 15 min).",
    "poly": "Mercados de Polymarket (cada 15 min).", "yq": "Cotizaciones de Yahoo y tipos de EE. UU. (cada 15 min).",
    "treas": "Tesoro de EE. UU. (cada hora).", "sect": "Sectores (cada hora).", "chain": "Datos on-chain (cada hora).",
    "ecal": "Calendario económico (cada hora).", "nowc": "Nowcasts como GDPNow (cuando cambian).",
    "dots": "Dot plot de la Fed (cuando cambia).", "macro": "Panel macro (cuando cambia).",
    "fchist": "Histórico de previsiones del motor (cuando cambia).", "mkt": "Mercado (cada 6 h).",
}


def to_local(s):
    """datetime column (UTC) → 'YYYY-MM-DD HH:MM' Madrid time, as text Excel reads."""
    return s.dt.tz_convert("Europe/Madrid").dt.strftime("%Y-%m-%d %H:%M")


def write_csv(df, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    df.to_csv(tmp, sep=";", decimal=",", index=False, encoding="utf-8-sig")
    tmp.replace(dst)


def export_hist():
    import pandas as pd
    try:
        old = json.loads((AUTO / "hist_info.json").read_text())
    except Exception:
        old = {}
    info = {}
    for f in sorted((DB / "hist").glob("*.parquet")):
        dst = OUT / "1 Historico" / f"{f.stem}.csv"
        if f.stem in old and dst.exists() and dst.stat().st_mtime >= f.stat().st_mtime:
            info[f.stem] = old[f.stem]  # the Parquet did not change since the CSV was written
            continue
        try:
            df = pd.read_parquet(f)
            for c in df.columns:
                if str(df[c].dtype).startswith("datetime64[ns, UTC]") or "UTC" in str(df[c].dtype):
                    df[c] = to_local(df[c])
            write_csv(df, dst)
            ts = df["ts"] if "ts" in df else None
            info[f.stem] = {"rows": len(df), "from": ts.min() if ts is not None else "", "to": ts.max() if ts is not None else ""}
        except Exception as e:
            log(f"export {f.stem}: FAILED {e}")
    AUTO.mkdir(parents=True, exist_ok=True)
    (AUTO / "hist_info.json").write_text(json.dumps(info, default=str), encoding="utf-8")
    log(f"exported {len(info)} history datasets")


def export_raw(only_recent):
    import pandas as pd
    from sokoresearch.store import read_raw_file
    today = dt.datetime.now(dt.timezone.utc).date()
    recent = {today.isoformat(), (today - dt.timedelta(days=1)).isoformat()}
    n = 0
    for tdir in sorted(p for p in (DB / "raw").iterdir() if p.is_dir() and p.name in TABULARES):
        # the JSON types (one cell with the whole document) are no longer exported: their readable tables are in 3-8.
        # What was exported before stays where it is.
        for f in sorted(tdir.glob("*.ndjson.gz")):
            day = f.name[:10]
            dst = OUT / "2 Grabacion diaria" / tdir.name / f"{day}.csv"
            if only_recent and day not in recent:
                continue
            if dst.exists() and dst.stat().st_mtime >= f.stat().st_mtime:
                continue
            df = read_raw_file(f, tdir.name)
            if df.empty:
                continue
            df.insert(0, "hora_madrid", to_local(pd.to_datetime(df["tk"], unit="ms", utc=True)))
            if "j" in df:
                df["j"] = df["j"].str.slice(0, 30000)  # Excel cell limit
            write_csv(df, dst)
            n += 1
    log(f"exported {n} recording files")


def engine_state():
    st = {}
    try:
        st = json.loads((AUTO / "runner.json").read_text())
    except Exception:
        pass
    try:
        out = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                              "@(Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | Where-Object { $_.CommandLine -like '*collector.mjs*' }).Count"],
                             capture_output=True, text=True, timeout=60, creationflags=0x08000000)
        st["running"] = int(out.stdout.strip() or 0)
    except Exception:
        st["running"] = None
    return st


def fmt_age(ts):
    if not ts:
        return "nunca"
    m = (time.time() - ts) / 60
    return f"hace {m:.0f} min" if m < 90 else f"hace {m / 60:.1f} h" if m < 48 * 60 else f"hace {m / 1440:.0f} días"


def write_status():
    st = engine_state()
    raw_rows = []
    last_rec = 0
    for tdir in sorted(p for p in (DB / "raw").iterdir() if p.is_dir()):
        files = sorted(tdir.glob("*.ndjson.gz"))
        if not files:
            continue
        mt = max(f.stat().st_mtime for f in files)
        last_rec = max(last_rec, mt)
        size = sum(f.stat().st_size for f in files)
        raw_rows.append((tdir.name, RAW_DESC.get(tdir.name, ""), files[0].name[:10], len(files), f"{size / 1e6:.1f} MB", fmt_age(mt)))
    try:
        hinfo = json.loads((AUTO / "hist_info.json").read_text())
    except Exception:
        hinfo = {}
    hist_rows = []
    for f in sorted((DB / "hist").glob("*.parquet")):
        i = hinfo.get(f.stem, {})
        hist_rows.append((f.stem, HIST_DESC.get(f.stem, ""), f"{i.get('rows', 0):,}".replace(",", "."), str(i.get("from", ""))[:10], str(i.get("to", ""))[:10], fmt_age(f.stat().st_mtime)))
    try:
        daily = json.loads((AUTO / "daily_last.json").read_text())
    except Exception:
        daily = {}

    running = st.get("running")
    fresh = last_rec and time.time() - last_rec < 30 * 60
    if running and fresh:
        light, txt = "ok", "GRABANDO"
    elif running:
        light, txt = "warn", "MOTOR EN MARCHA, sin grabaciones recientes"
    else:
        light, txt = "bad", "MOTOR PARADO"
    who = {"app": "lo está llevando la app (CONNECT LIVE)", "recording": "en segundo plano, sin la app",
           "restarting": "reiniciándose tras un fallo", "no-engine": "falta collector.mjs: abre la app una vez"}.get(st.get("mode"), "")

    def table(head, rows):
        h = "".join(f"<th>{html.escape(x)}</th>" for x in head)
        b = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
        return f"<table><tr>{h}</tr>{b}</table>"

    fails = daily.get("failed") or []
    page = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta http-equiv="refresh" content="300">
<title>Sokovia · Estado de los datos</title><style>
body{{font:14px/1.45 Segoe UI,system-ui,sans-serif;margin:28px;max-width:1100px;color:#1d1d1f;background:#fafaf7}}
h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:16px;margin:28px 0 8px}} .m{{color:#666}}
.st{{display:inline-block;padding:6px 12px;border-radius:6px;font-weight:600;margin:12px 0}}
.ok{{background:#dff3e4;color:#14532d}} .warn{{background:#fff1d6;color:#7a4b00}} .bad{{background:#fde2e1;color:#7f1d1d}}
table{{border-collapse:collapse;width:100%;background:#fff}} th,td{{border-bottom:1px solid #e5e5e0;padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#f0f0ea;font-weight:600}} td:first-child{{font-family:Consolas,monospace}}
</style></head><body>
<h1>Sokovia · Estado de los datos</h1>
<div class="m">Actualizado {dt.datetime.now(TZ):%d/%m/%Y %H:%M} (se refresca cada hora; esta página se recarga sola)</div>
<div class="st {light}">{txt}</div> <span class="m">{html.escape(who)}</span>
<p>Última grabación: <b>{fmt_age(last_rec)}</b>. Última actualización completa del histórico: <b>{html.escape(daily.get('at', 'todavía no'))}</b>{(' · fallaron: ' + html.escape(', '.join(fails))) if fails else ''}.</p>
<h2>Grabación del motor <span class="m">(db\\raw; en «2 Grabacion diaria» un CSV por día solo de ctx, hluniv y cflow; el resto, ya legible, en las carpetas 3-8)</span></h2>
{table(["Tipo", "Qué es", "Desde", "Días", "Tamaño", "Último dato"], raw_rows)}
<h2>Histórico descargado <span class="m">(carpeta «1 Historico», se refresca cada día)</span></h2>
{table(["Fichero", "Qué es", "Filas", "Desde", "Hasta", "Actualizado"], hist_rows)}
{extra_sections(table)}
<p class="m">Las horas están en hora de Madrid. Los CSV usan «;» y coma decimal, así que se abren bien en Excel en español.
Los datos originales están en C:\\Users\\Pau\\.terminal-geomacro\\db; las carpetas 1-9 son una copia para revisarlos: si se borran, se vuelven a crear. Tus carpetas y ficheros (Models, zips, notebooks, PDFs) no se tocan nunca.</p>
</body></html>"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ESTADO.html").write_text(page, encoding="utf-8")


def _catalogo():
    try:
        from sokoresearch import espejo
        return espejo.catalogo(ENG)
    except Exception:
        return []


def extra_sections(table):
    """ESTADO.html: tables by country and class (from the catalogue), Tradier options, quality."""
    import pandas as pd
    parts = []
    cat = [r for r in _catalogo() if r.get("carpeta", "")[:1] in "3456789"]
    if cat:
        agg = {}
        for r in cat:
            top = r["carpeta"].split("/")[0]
            k = (top, r.get("pais") or "—", r.get("clase") or "—")
            a = agg.setdefault(k, [0, 0, ""])
            a[0] += 1
            a[1] += int(r["filas"]) if str(r.get("filas", "")).isdigit() else 0
            a[2] = max(a[2], str(r.get("tk_max") or ""))
        rows = [(t, p, c, n, f"{f:,}".replace(",", "."), (tk[:16].replace("T", " ") + " UTC") if tk else "")
                for (t, p, c), (n, f, tk) in sorted(agg.items())]
        res = {}
        try:
            res = json.loads((AUTO / "espejo_last.json").read_text())
        except Exception:
            pass
        note = ""
        if res.get("bloqueados"):
            note += "<p><b>Abiertos en Excel</b> (la versión nueva está en «…_nuevo.csv»): " + html.escape(", ".join(res["bloqueados"])) + "</p>"
        if res.get("fallos"):
            note += "<p><b>Fallos del espejo:</b> " + html.escape("; ".join(res["fallos"])[:600]) + "</p>"
        parts.append('<h2>Tablas por país y clase <span class="m">(carpetas 3-9; lista completa en CATALOGO.csv)</span></h2>'
                     + note + table(["Carpeta", "País", "Clase", "CSV", "Filas", "Último dato (tk)"], rows))
    # Tradier
    lg = DB / "optchain" / "capture_log.ndjson"
    trows = []
    try:
        for ln in lg.read_text(encoding="utf-8").splitlines()[-8:][::-1]:
            j = json.loads(ln)
            tk = str(j.get("tk", ""))[:16].replace("T", " ")
            fal = ", ".join(j.get("fallidos") or {}) or "ninguno"
            trows.append((j.get("dia", ""), j.get("pasada", j.get("skipped", "")), tk + " UTC", j.get("req", ""),
                          f"{int(j.get('filas') or 0):,}".replace(",", "."), len(j.get("ok") or []), fal, j.get("secs", "")))
    except Exception:
        pass
    lock = DB / "optchain" / ".lock"
    busy = lock.exists() and time.time() - lock.stat().st_mtime < 3 * 3600
    parts.append('<h2>Opciones Tradier <span class="m">(carpeta «6 Opciones\\Tradier»; fotos propias de la cadena desde el 1 ene 2027)</span></h2>'
                 + (f"<p>Captura en marcha ahora (desde {fmt_age(lock.stat().st_mtime)}).</p>" if busy else "")
                 + (table(["Día NY", "Pasada", "Hora", "Peticiones", "Filas", "Subyacentes", "Fallidos", "Segundos"], trows)
                    if trows else "<p>Todavía no hay ninguna pasada de Tradier.</p>"))
    # quality
    T = DB / "tablas"
    try:
        h = pd.read_parquet(T / "calidad_huecos.parquet")
        h = h[(h.abierto == 1) | (h.hasta >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=7))]
        hrows = [(r.tipo, r.desde.tz_convert("Europe/Madrid").strftime("%d/%m %H:%M"),
                  "sigue abierto" if r.abierto else r.hasta.tz_convert("Europe/Madrid").strftime("%d/%m %H:%M"),
                  "" if r.abierto else f"{r.minutos:.0f}", r.causa) for r in h.itertuples()]
        c = pd.read_parquet(T / "calidad_controles.parquet")
        crows = [(r.tabla, r.control, r.estado, "" if pd.isna(r.valor) else r.valor, r.detalle)
                 for r in c[c.estado != "OK"].itertuples()]
        claves = ""
        try:
            k = json.loads((AUTO / "claves_last.json").read_text())
            claves = "<p>Búsqueda de claves en las salidas y el repo: <b>" + html.escape(k.get("txt", "")) + "</b></p>"
        except Exception:
            pass
        parts.append('<h2>Calidad <span class="m">(carpeta «9 Calidad»: huecos de los últimos 7 días y controles que no están OK)</span></h2>'
                     + claves + (table(["Tipo", "Desde", "Hasta", "Minutos", "Causa"], hrows[-40:]) if hrows else "<p>Sin huecos en 7 días.</p>")
                     + (table(["Tabla", "Control", "Estado", "Valor", "Detalle"], crows) if crows else "<p>Todos los controles OK.</p>"))
    except Exception:
        parts.append("<h2>Calidad</h2><p>Todavía no se ha calculado (se hace en la pasada de las 07:00).</p>")
    return "\n".join(parts)


def refresh_history():
    from sokoresearch import backfill, store
    log(f"compact: {store.compact(verbose=False)} files")
    failed = []
    for name, fn in backfill.SOURCES.items():
        for attempt in (1, 2, 3):
            try:
                fn()
                break
            except Exception as e:
                log(f"backfill {name} attempt {attempt}: {type(e).__name__}: {e}")
                if attempt == 3:
                    failed.append(name)
                else:
                    time.sleep(60 * attempt)
    (AUTO / "daily_last.json").write_text(json.dumps({"at": f"{dt.datetime.now(TZ):%d/%m/%Y %H:%M}", "failed": failed}), encoding="utf-8")
    log("backfill done" + (f", failed: {failed}" if failed else ""))


def update_repo():
    try:
        r = subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only", "-q"], capture_output=True, text=True, timeout=300,
                           creationflags=0x08000000)
        log("git pull: " + ("ok" if r.returncode == 0 else r.stderr.strip()[:200]))
    except Exception as e:
        log(f"git pull: {e}")


def install_self():
    """after git pull: the repo's daily.py and LEEME.txt replace the copies the scheduled tasks use (next run)."""
    src = REPO / "tools" / "autorun" / "daily.py"
    me = Path(__file__).resolve()
    if src.exists() and src.resolve() != me and src.read_bytes() != me.read_bytes():
        tmp = me.with_name(me.name + ".tmp")
        tmp.write_bytes(src.read_bytes())
        os.replace(tmp, me)
        log("daily.py updated from the repo (used from the next run)")
    write_leeme()


def write_leeme():
    src = REPO / "tools" / "autorun" / "LEEME.txt"
    if not src.exists():
        return
    data = ("\ufeff" + src.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n")).encode("utf-8")
    dst = OUT / "LEEME.txt"
    OUT.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.read_bytes() != data:
        tmp = dst.with_name(dst.name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dst)
        log("LEEME.txt written")


def ff_history():
    from sokoresearch import macro_pais
    if macro_pais.ff_hist_path(ENG) is None:
        log(f"ForexFactory history: {macro_pais.descargar_ff(ENG)}")


def build_tablas(only=None):
    from sokoresearch import espejo, tablas
    es = tablas.build(ENG, only=only)
    espejo.guardar_entradas(ENG, es, "tablas", completo=only is None)
    log(f"tablas: {len(es)} CSV entries" + (f" ({', '.join(only)})" if only else ""))


def build_macro():
    from sokoresearch import espejo, macro_pais
    es = macro_pais.build(ENG)
    espejo.guardar_entradas(ENG, es, "macro_pais")
    log(f"macro por pais: {len(es)} tables")


def build_tradier():
    from sokoresearch import espejo, tradier_cap
    es = tradier_cap.build(ENG)
    espejo.guardar_entradas(ENG, es, "tradier_cap")
    log("tradier: " + ", ".join(f"{e['nombre']} {e['filas']}" for e in es))


def build_calidad():
    from sokoresearch import calidad, espejo
    es = calidad.build(ENG, OUT if OUT.exists() else None, REPO, espejo.entradas_guardadas(ENG))
    espejo.guardar_entradas(ENG, es, "calidad")


def mirror():
    from sokoresearch import espejo
    r = espejo.export(ENG, OUT, espejo.entradas_guardadas(ENG) + espejo.entradas_cadenas(ENG) + espejo.entradas_hist(ENG, OUT))
    AUTO.mkdir(parents=True, exist_ok=True)
    (AUTO / "espejo_last.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    log(f"mirror: {r['escritos']} written, {r['iguales']} unchanged, {len(r['borrados'])} removed (own), "
        f"locked {r['bloqueados'] or 'none'}, failed {len(r['fallos'])}, {r['segundos']} s")


def scan_keys():
    """after the mirror: no output and no repo file holds a value of config.json (names only, never values)."""
    from sokoresearch import calidad
    k = calidad.claves(ENG, OUT, REPO)
    bad = (k.get("salidas") or []) + (k.get("repo") or [])
    txt = "OK" if not bad else "CLAVE ENCONTRADA en " + ", ".join(bad[:20])
    (AUTO / "claves_last.json").write_text(json.dumps({"txt": txt, "at": f"{dt.datetime.now(TZ):%d/%m/%Y %H:%M}"}), encoding="utf-8")
    log("key scan: " + txt)


def _tradier_busy():
    lock = DB / "optchain" / ".lock"
    try:
        return time.time() - lock.stat().st_mtime < 3 * 3600
    except OSError:
        return False


def tradier_detached(*args):
    """start `python -m sokoresearch.tradier_cap <args>` on its own (it can take ~20 min), unless a capture holds its lock."""
    if os.environ.get("SOKO_TRADIER", "1") == "0":
        log("tradier: not started (SOKO_TRADIER=0)")
        return
    if _tradier_busy():
        log("tradier: a capture is running (lock): not started")
        return
    kw = {"cwd": str(REPO / "research"), "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
          "stderr": subprocess.DEVNULL, "close_fds": True, "env": {**os.environ, "SOKO_ENGINE": str(ENG)}}
    if WIN:
        kw["creationflags"] = 0x00000008 | 0x08000000 | 0x00000200  # DETACHED_PROCESS | CREATE_NO_WINDOW | NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    p = subprocess.Popen([sys.executable, "-m", "sokoresearch.tradier_cap", *args], **kw)
    log(f"tradier {' '.join(args)}: started in the background (pid {p.pid})")


class Lock:
    """autorun/daily.lock: one daily.py at a time; a lock older than 2 h is a crash and is taken over."""

    def __init__(self, wait_s=0):
        self.p, self.wait_s, self.held = AUTO / "daily.lock", wait_s, False

    def __enter__(self):
        AUTO.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        while True:
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, json.dumps({"pid": os.getpid(), "t": time.time()}).encode())
                os.close(fd)
                self.held = True
                return self
            except FileExistsError:
                try:
                    if time.time() - self.p.stat().st_mtime > 2 * 3600:
                        self.p.unlink()
                        log("daily.lock older than 2 h: taken over")
                        continue
                except FileNotFoundError:
                    continue
                if time.time() - t0 >= self.wait_s:
                    return self
                time.sleep(10)

    def __exit__(self, *a):
        if self.held:
            try:
                self.p.unlink()
            except OSError:
                pass


def main(mode):
    os.chdir(REPO / "research")
    with Lock(wait_s=15 * 60 if mode == "completo" else 0) as lk:
        if not lk.held:
            log(f"--- {mode}: another daily.py is running (autorun/daily.lock): skipped")
            return 0
        t0 = time.time()
        log(f"--- {mode}")
        if mode == "completo":
            steps = [("update_repo", update_repo), ("install_self", install_self), ("refresh_history", refresh_history),
                     ("export_hist", export_hist), ("export_raw", lambda: export_raw(False)), ("ff_history", ff_history),
                     ("tablas", build_tablas), ("macro_pais", build_macro), ("tradier_build", build_tradier),
                     ("calidad", build_calidad), ("espejo", mirror), ("claves", scan_keys), ("write_status", write_status),
                     ("tradier_backfill", lambda: tradier_detached("backfill", "--max-req", "600"))]
        else:
            steps = [("export_raw", lambda: export_raw(True)), ("tablas", lambda: build_tablas(LIGEROS)),
                     ("macro_pais", build_macro), ("espejo", mirror), ("write_status", write_status),
                     ("tradier_auto", lambda: tradier_detached("auto"))]
        failed = []
        for name, step in steps:
            if name in SKIP:
                log(f"{name}: skipped (SOKO_SKIP)")
                continue
            t1 = time.time()
            try:
                step()
            except Exception:
                failed.append(name)
                log(f"FAILED {name}: " + traceback.format_exc().strip().splitlines()[-1])
            if time.time() - t1 > 5:
                log(f"{name}: {time.time() - t1:.0f} s")
        log(f"--- {mode} done in {time.time() - t0:.0f} s" + (f", failed: {failed}" if failed else ""))
        return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "rapido"))
