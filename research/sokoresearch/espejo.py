"""Parquet tables (db/tablas) → CSV mirror for Excel in «Sokovia Datos» (agent A4 of the PC database).

    export(eng, out, entries) -> dict      write every entry's CSV, CATALOGO.csv and MANIFEST.csv; returns a summary
    entradas_cadenas(eng, n=20)            raw Tradier chains of the last n sessions as entries (one CSV per underlying and day)
    entradas_hist(eng, out)                the «1 Historico» CSVs that daily.py writes, as catalogue-only entries
    python -m sokoresearch espejo          (see __main__.py)

Entries follow the common contract {nombre, pais, clase, carpeta, fuente, freq, desc, parquet[, filas, tk_max]}, where
`carpeta` is the CSV's path inside the output folder, file name included, with '/'.

Excel format: ';' separator, ',' decimal, UTF-8 with BOM, floats with 15 significant digits (what Excel keeps). Every
tz-aware column becomes text: `tk` → `hora_madrid` (first column, 'YYYY-MM-DD HH:MM' Madrid) + `tk_utc` (ISO, the
point-in-time key); any other one `<col>_madrid` + `<col>_utc`.

Rules
- Writes only the four root files (LEEME.txt, CATALOGO.csv, MANIFEST.csv, ESTADO.html: this module writes the middle two)
  and inside the folders '3 '…'9 ' of the plan. Anything else is refused (`_seguro`).
- Deletes only files it created itself (list `propios` in eng/db/tablas/_espejo.json): split siblings that are no longer
  produced, chains older than the last n sessions, and a '_nuevo' copy once the real file could be written.
  Pau's own files (Models/, zips, notebooks, PDFs…) are never touched; a file with the same name that is not ours is
  left alone and ours goes to '<name>_nuevo.csv'.
- Rewrites a CSV only when its Parquet changed (size + mtime, then sha256) and only when the new bytes differ, so two runs
  in a row change nothing on disk.
- Atomic: '<file>.tmp' then os.replace. If Excel holds the file open (PermissionError) the new version goes to
  '<name>_nuevo.csv' and the catalogue says so; the next run tries the real name again.
- Excel's row limit: > 1,000,000 rows → one CSV per year ('<name>_<AAAA>.csv'); opt_flow / opt_gex_strike only the last
  20 sessions (fewer if 20 still do not fit). The Parquet always keeps everything."""
import datetime as dt
import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

TZ = "Europe/Madrid"
VERSION = 1
CARPETAS = ("3 Macro por pais", "4 Forecasts y sorpresas", "5 Mercados", "6 Opciones", "7 Posicionamiento y flujos",
            "8 Prediccion", "9 Calidad")
RAIZ = ("LEEME.txt", "CATALOGO.csv", "MANIFEST.csv", "ESTADO.html")
EXCEL_MAX = 1_000_000
N_SESIONES = 20
RECIENTES = {"opt_flow", "opt_gex_strike"}  # only the last N_SESIONES sessions in the CSV
# tables another module already mirrors more completely (the Parquet stays, only the CSV is left out)
SUPRIME = {
    "nowcast": "4 Forecasts y sorpresas/nowcasts.csv viene de macro_pais (con finales y primer dato del PIB)",
    "nowcast_acierto": "incluido en 4 Forecasts y sorpresas/nowcasts.csv (gdpnow_final, nyfed_final, primer_dato_pib)",
    "g10": "3 Macro por pais/<P>/banco_central.csv viene de macro_pais (g10.json, 800 días, con forwards)",
}
CAT_COLS = ["nombre", "pais", "clase", "carpeta", "fuente", "freq", "desc", "filas", "columnas", "desde", "hasta", "tk_max",
            "actualizado", "nota"]
_REF_COLS = ("fecha", "ref", "periodo", "fecha_pub", "dia", "mes", "minuto_utc", "trimestre", "reunion", "asof", "tk")
HIST = {  # «1 Historico» (written by daily.py): clase, país, fuente
    "yahoo_daily": ("Renta variable", "US", "Yahoo Finance"), "fred_daily": ("Bonos y tipos", "US", "FRED"),
    "alfred_releases": ("Macro", "US", "ALFRED"), "rates_3m": ("Bonos y tipos", "varios", "OECD"),
    "cftc_legacy": ("Posicionamiento", "US", "CFTC"), "eia_futures": ("Materias primas", "US", "EIA"),
    "squeeze_gex": ("Volatilidad", "US", "SqueezeMetrics"), "binance_funding": ("Cripto", "GLOBAL", "Binance"),
    "binance_klines_8h": ("Cripto", "GLOBAL", "Binance"), "hl_funding": ("Cripto", "GLOBAL", "Hyperliquid"),
    "hl_candles_1h": ("Cripto", "GLOBAL", "Hyperliquid"), "coinmetrics": ("Cripto", "GLOBAL", "Coin Metrics"),
    "stablecoins": ("Cripto", "GLOBAL", "DefiLlama"), "etf_flows": ("Cripto", "US", "SoSoValue · Farside"),
}


def _log(m):
    print(f"[espejo] {m}", flush=True)


# ───────────────────────── paths ─────────────────────────
def _rel(carpeta):
    r = str(carpeta).replace("\\", "/").strip("/")
    parts = r.split("/")
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"ruta no válida: {carpeta!r}")
    return r


def _seguro(rel):
    """True only for the root files and paths inside the plan's folders 3-9."""
    parts = rel.split("/")
    if len(parts) == 1:
        return parts[0] in RAIZ
    return parts[0] in CARPETAS


def _nuevo(rel):
    p = rel.rsplit(".", 1)
    return f"{p[0]}_nuevo.{p[1]}" if len(p) == 2 else rel + "_nuevo"


def _sha(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def _sig(path):
    st = Path(path).stat()
    return [st.st_size, st.st_mtime_ns]


def _now_madrid():
    return pd.Timestamp.now(tz="UTC").tz_convert(TZ).strftime("%Y-%m-%d %H:%M")


# ───────────────────────── Excel conversion ─────────────────────────
def _fmt(s, unit):
    """tz-naive datetime Series → ISO text at `unit` (fast: numpy, no strftime); NaT → None."""
    a = np.datetime_as_string(s.to_numpy().astype(f"datetime64[{unit}]"), unit=unit)
    out = pd.Series(a, index=s.index, dtype=object)
    return out.where(s.notna().to_numpy(), None)


def _iso(s):
    """tz-aware → 'YYYY-MM-DDTHH:MM:SS.mmmZ' (UTC)."""
    return (_fmt(s.dt.tz_convert("UTC").dt.tz_localize(None), "ms") + "Z").where(s.notna(), None)


def _madrid(s):
    """tz-aware → 'YYYY-MM-DD HH:MM' Madrid time."""
    return _fmt(s.dt.tz_convert(TZ).dt.tz_localize(None), "m").str.replace("T", " ", regex=False).where(s.notna(), None)


def a_excel(df):
    """DataFrame → the columns written to the CSV (datetimes as text, tk → hora_madrid + tk_utc)."""
    first, cols = {}, {}
    for c in df.columns:
        s = df[c]
        if isinstance(s.dtype, pd.DatetimeTZDtype):
            mad = _madrid(s)
            if c == "tk":
                first["hora_madrid"] = mad
                cols["tk_utc"] = _iso(s)
            else:
                cols[f"{c}_madrid"] = mad
                cols[f"{c}_utc"] = _iso(s)
        elif pd.api.types.is_datetime64_any_dtype(s.dtype):
            ok = s.dropna()
            fmt = "%Y-%m-%d" if len(ok) == 0 or (ok.dt.normalize() == ok).all() else "%Y-%m-%d %H:%M:%S"
            cols[c] = s.dt.strftime(fmt).where(s.notna(), None)
        elif s.dtype == object:
            cols[c] = s.map(lambda v: json.dumps(v, default=str, ensure_ascii=False)
                            if isinstance(v, (list, dict, tuple)) else v)
        else:
            cols[c] = s
    return pd.DataFrame({**first, **cols}, index=df.index).reset_index(drop=True)


def _to_csv(d, path):
    d.to_csv(path, sep=";", decimal=",", index=False, encoding="utf-8-sig", float_format="%.15g", lineterminator="\r\n")


def _rango(df):
    """(desde, hasta) from the first reference-date column."""
    for c in _REF_COLS:
        if c in df.columns:
            s = df[c].dropna()
            if not len(s):
                continue
            if isinstance(s.dtype, pd.DatetimeTZDtype):
                s = s.dt.tz_convert(TZ)
                return s.min().strftime("%Y-%m-%d"), s.max().strftime("%Y-%m-%d")
            s = s.astype(str).str.slice(0, 10)
            return s.min(), s.max()
    return "", ""


def _tk_max(df, e):
    if "tk" in df.columns and isinstance(df["tk"].dtype, pd.DatetimeTZDtype) and df["tk"].notna().any():
        return df["tk"].max().tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    v = e.get("tk_max")
    return str(v) if v else ""


def _anio(df):
    if "tk" in df.columns and isinstance(df["tk"].dtype, pd.DatetimeTZDtype):
        return df["tk"].dt.tz_convert("UTC").dt.year.astype("Int64").astype(str).replace("<NA>", "sin_fecha")
    for c in _REF_COLS:
        if c in df.columns:
            y = df[c].astype(str).str.slice(0, 4)
            return y.where(y.str.fullmatch(r"\d{4}"), "sin_fecha")
    return pd.Series(["sin_fecha"] * len(df), index=df.index)


def _trozos(rel, df, nombre, recientes):
    """[(rel, df, nota)] respecting Excel's row limit."""
    nota = ""
    if (recientes or nombre in RECIENTES) and "dia" in df.columns and len(df):
        dias = sorted(df["dia"].dropna().astype(str).unique())
        n = min(N_SESIONES, len(dias))
        cnt = df["dia"].astype(str).value_counts()
        while n > 1 and int(cnt.reindex(dias[-n:]).fillna(0).sum()) > EXCEL_MAX:
            n -= 1
        df = df[df["dia"].astype(str).isin(set(dias[-n:]))]
        nota = f"últimas {n} sesiones (todo en el Parquet)"
    if len(df) <= EXCEL_MAX:
        return [(rel, df, nota)]
    base, ext = rel.rsplit(".", 1)
    y = _anio(df)
    out = []
    for a in sorted(y.unique()):
        sub = df[y == a]
        if len(sub) > EXCEL_MAX:  # a year that still does not fit: keep its last EXCEL_MAX rows
            sub = sub.iloc[-EXCEL_MAX:]
            out.append((f"{base}_{a}.{ext}", sub, f"año {a}: últimas {EXCEL_MAX:,} filas".replace(",", ".")))
        else:
            out.append((f"{base}_{a}.{ext}", sub, f"año {a} (> 1.000.000 filas: un CSV por año)"))
    return out


# ───────────────────────── state ─────────────────────────
def _state_path(eng):
    return Path(eng) / "db" / "tablas" / "_espejo.json"


def _load(eng):
    try:
        st = json.loads(_state_path(eng).read_text(encoding="utf-8"))
        if st.get("v") == VERSION:
            st.setdefault("fuentes", {})
            st.setdefault("propios", {})
            st.setdefault("catalogo", {})
            st.setdefault("bloqueados", {})
            st.setdefault("externos", {})
            return st
    except (OSError, ValueError):
        pass
    return {"v": VERSION, "fuentes": {}, "propios": {}, "catalogo": {}, "bloqueados": {}, "externos": {}}


def _save(eng, st):
    p = _state_path(eng)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(st, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


# ───────────────────────── writing ─────────────────────────
class Escritor:
    def __init__(self, out, st):
        self.out, self.st = Path(out), st
        self.escritos, self.iguales, self.bloqueados, self.ajenos, self.borrados = [], 0, [], [], []

    def _dst(self, rel):
        if not _seguro(rel):
            raise PermissionError(f"el espejo no escribe fuera de sus carpetas: {rel}")
        return self.out.joinpath(*rel.split("/"))

    def _mio(self, rel, dst, tmp):
        """ours (in the list), or a file with no owner that is the same table (state lost: same header line);
        never someone else's."""
        if rel in self.st["propios"] or not dst.exists():
            return True
        try:
            with open(dst, "rb") as a, open(tmp, "rb") as b:
                return a.readline() == b.readline()
        except OSError:
            return False

    def borrar(self, rel):
        """delete one of our own files (never anything else)."""
        if rel not in self.st["propios"] or not _seguro(rel):
            return False
        dst = self._dst(rel)
        try:
            if dst.exists():
                dst.unlink()
            self.st["propios"].pop(rel, None)
            self.st["catalogo"].pop(rel, None)
            self.borrados.append(rel)
            return True
        except PermissionError:
            return False

    def csv(self, rel, d):
        """write d to rel (atomically, only if the bytes differ). Returns the rel actually holding the new content."""
        dst = self._dst(rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        _to_csv(d, tmp)
        sha, size = _sha(tmp), tmp.stat().st_size
        rec = {"bytes": size, "sha256": sha, "filas": int(len(d))}
        target = rel
        if not self._mio(rel, dst, tmp):
            target = _nuevo(rel)
            self.ajenos.append(rel)
        tdst = self._dst(target)
        old = self.st["propios"].get(target)
        if old and old.get("sha256") == sha and tdst.exists() and tdst.stat().st_size == size:
            tmp.unlink()
            self.iguales += 1
            return target, False
        try:
            os.replace(tmp, tdst)
        except PermissionError:  # Excel has it open
            nrel = _nuevo(rel)
            ndst = self._dst(nrel)
            try:
                os.replace(tmp, ndst)
            except PermissionError:
                tmp.unlink(missing_ok=True)
                self.bloqueados.append(rel)
                return None, False
            self.st["propios"][nrel] = rec
            self.st["bloqueados"][rel] = nrel
            self.bloqueados.append(rel)
            self.escritos.append(nrel)
            return nrel, True
        self.st["propios"][target] = rec
        self.escritos.append(target)
        if target == rel and rel in self.st["bloqueados"]:  # the real file took it: the _nuevo copy goes
            self.borrar(self.st["bloqueados"].pop(rel))
        return target, True

    def texto(self, rel, data: bytes):
        """root files (CATALOGO / MANIFEST): atomic and only when different."""
        dst = self._dst(rel)
        if dst.exists() and dst.read_bytes() == data:
            return False
        tmp = dst.with_name(dst.name + ".tmp")
        tmp.write_bytes(data)
        try:
            os.replace(tmp, dst)
        except PermissionError:
            nrel = _nuevo(rel)
            os.replace(tmp, self._dst(nrel))
            self.bloqueados.append(rel)
        return True


def _norm_clase(c):
    c = "" if c is None else str(c)
    return c[:1].upper() + c[1:] if c[:1].islower() else c


def _fila_cat(e, rel, d_orig, d_csv, nota, actualizado):
    desde, hasta = _rango(d_orig)
    return {"nombre": e.get("nombre", ""), "pais": e.get("pais") or "", "clase": _norm_clase(e.get("clase")),
            "carpeta": rel, "fuente": e.get("fuente", ""), "freq": e.get("freq", ""), "desc": e.get("desc", ""),
            "filas": int(len(d_csv)), "columnas": " · ".join(map(str, d_csv.columns)), "desde": desde, "hasta": hasta,
            "tk_max": _tk_max(d_orig, e), "actualizado": actualizado, "nota": nota}


def _dedupe(entries):
    """drop the suppressed tables and keep one entry per CSV path (the one with more rows)."""
    by = {}
    dropped = []
    for e in entries:
        if e.get("tabla", e.get("nombre")) in SUPRIME and not e.get("externo"):
            dropped.append(e["nombre"])
            continue
        try:
            rel = _rel(e["carpeta"])
        except ValueError as ex:
            by[f"\0{e.get('nombre')}"] = {**e, "_malo": str(ex)}
            continue
        if rel in by:
            keep = by[rel] if (by[rel].get("filas") or 0) >= (e.get("filas") or 0) else e
            lose = e if keep is by[rel] else by[rel]
            _log(f"misma ruta {rel}: se queda {keep['nombre']}, fuera {lose['nombre']}")
            dropped.append(lose["nombre"])
            by[rel] = keep
        else:
            by[rel] = e
    return by, dropped


def export(eng, out, entries, completo=False):
    """Mirror `entries` into `out`. Entries not given this time keep their files and catalogue rows."""
    eng, out = Path(eng), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    st = _load(eng)
    W = Escritor(out, st)
    t0 = time.time()
    by, dropped = _dedupe(entries)
    hay_cadenas = any(e.get("grupo") == "cadenas" for e in by.values())
    vivos_cadenas, fallos = set(), []
    for rel, e in by.items():
        try:
            if e.get("_malo"):
                raise ValueError(e["_malo"])
            if e.get("externo"):
                _externo(W, rel, e)
                continue
            if not _seguro(rel):
                raise PermissionError(f"ruta fuera del espejo: {rel}")
            src = Path(e["parquet"])
            f = st["fuentes"].get(rel)
            sig = _sig(src)
            if e.get("grupo") == "cadenas":
                vivos_cadenas.add(rel)
            ok_files = f and all(r in st["propios"] and W._dst(r).exists() for r in f.get("ficheros", []))
            if f and ok_files and rel not in st["bloqueados"]:
                if f.get("sig") == sig:
                    continue
                sha = _sha(src)
                if f.get("sha") == sha:
                    f["sig"] = sig
                    continue
            else:
                sha = _sha(src)
            df = pd.read_parquet(src)
            if len(df) == 0:  # nothing yet (e.g. Tradier before its first pass): a catalogue row, no file
                for old in (f or {}).get("ficheros", []):
                    W.borrar(old)
                st["fuentes"][rel] = {"sig": sig, "sha": sha, "ficheros": [], "nombre": e.get("nombre"), "vacia": True}
                st["catalogo"][rel] = {**_fila_cat(e, rel, df, df, "vacía: todavía no hay datos (no se escribe CSV)", ""),
                                       "columnas": " · ".join(map(str, df.columns))}
                continue
            trozos = _trozos(rel, df, e.get("tabla", e.get("nombre")), e.get("recientes"))
            now = _now_madrid()
            nuevos = []
            for trel, sub, nota in trozos:
                d = a_excel(sub)
                target, changed = W.csv(trel, d)
                if target is None:
                    continue
                nuevos.append(target)
                if target != trel and trel in W.bloqueados and trel in st["propios"]:
                    nuevos.append(trel)  # the real file (old content, still ours) stays until Excel lets go
                if target != trel:
                    nota = (nota + " · " if nota else "") + (f"bloqueado por Excel: versión nueva en {target}"
                                                            if trel in W.bloqueados else f"ya existía un fichero ajeno: ver {target}")
                prev = st["catalogo"].get(target)
                act = now if changed or not prev else prev.get("actualizado", now)
                st["catalogo"][target] = _fila_cat(e, target, sub, d, nota, act)
            for old in (f or {}).get("ficheros", []):  # split siblings no longer produced
                if old not in nuevos and old not in st["bloqueados"].values():
                    W.borrar(old)
            st["fuentes"][rel] = {"sig": sig, "sha": sha, "ficheros": nuevos, "nombre": e.get("nombre")}
        except Exception as ex:  # one table never stops the mirror
            fallos.append(f"{rel.lstrip(chr(0))}: {type(ex).__name__}: {ex}")
            _log(f"FALLO {rel.lstrip(chr(0))}: {type(ex).__name__}: {ex}")
    if hay_cadenas:  # rotation: only our own chain CSVs older than the last N sessions
        for rel in [r for r, v in st["fuentes"].items() if r.startswith("6 Opciones/Tradier/cadenas/") and r not in vivos_cadenas]:
            for x in st["fuentes"][rel].get("ficheros", []):
                W.borrar(x)
            st["fuentes"].pop(rel, None)
    for rel in [r for r in st["catalogo"] if r not in st["propios"] and r not in st["externos"]
                and not st["fuentes"].get(r, {}).get("vacia")]:
        st["catalogo"].pop(rel, None)  # a file that is gone has no row
    _raw_rows(out, st)
    _catalogo_manifest(W, out, st)
    _save(eng, st)
    res = {"escritos": len(W.escritos), "iguales": W.iguales, "bloqueados": sorted(set(W.bloqueados)), "ajenos": W.ajenos,
           "borrados": W.borrados, "fallos": fallos, "suprimidos": dropped, "ficheros": len(st["propios"]),
           "segundos": round(time.time() - t0, 1)}
    _log(f"{res['escritos']} CSV escritos, {res['iguales']} sin cambios, {len(W.borrados)} borrados (propios), "
         f"{len(fallos)} fallos, {res['segundos']} s")
    return res


def _externo(W, rel, e):
    """a CSV written by someone else (daily.py's «1 Historico»): catalogue and manifest only, never written here."""
    st = W.st
    dst = W.out.joinpath(*rel.split("/"))
    if not dst.exists():
        st["externos"].pop(rel, None)
        st["catalogo"].pop(rel, None)
        return
    x = st["externos"].get(rel) or {}
    sig = _sig(dst)
    if x.get("sig") != sig:
        meta = {}
        try:
            src = Path(e["parquet"])
            t = pq.read_table(src)
            df = t.to_pandas()
            desde, hasta = _rango(df)
            meta = {"filas": t.num_rows, "columnas": " · ".join(a_excel(df.head(1)).columns), "desde": desde, "hasta": hasta}
        except Exception:
            pass
        x = {"sig": sig, "bytes": sig[0], "sha256": _sha(dst), "filas": meta.get("filas", ""),
             "actualizado": pd.Timestamp(sig[1], unit="ns", tz="UTC").tz_convert(TZ).strftime("%Y-%m-%d %H:%M")}
        st["externos"][rel] = x
        st["catalogo"][rel] = {"nombre": e.get("nombre", ""), "pais": e.get("pais", ""), "clase": e.get("clase", ""),
                               "carpeta": rel, "fuente": e.get("fuente", ""), "freq": e.get("freq", ""),
                               "desc": e.get("desc", ""), "filas": meta.get("filas", ""), "columnas": meta.get("columnas", ""),
                               "desde": meta.get("desde", ""), "hasta": meta.get("hasta", ""), "tk_max": "",
                               "actualizado": x["actualizado"], "nota": "histórico descargado (daily.py)"}


_RAW_DESC = {"ctx": "Hyperliquid por mercado: precio, funding, interés abierto, volumen (cada 5 min).",
             "hluniv": "Todo el catálogo de Hyperliquid con funding e interés abierto (cada hora).",
             "cflow": "Liquidaciones según llegan."}


def _raw_rows(out, st):
    """one catalogue row per folder of «2 Grabacion diaria» (files written by daily.py; not in the manifest)."""
    base = out / "2 Grabacion diaria"
    for k in [k for k in st["catalogo"] if k.startswith("2 Grabacion diaria/")]:
        st["catalogo"].pop(k)
    if not base.exists():
        return
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        days = sorted(f.stem for f in d.glob("????-??-??.csv"))
        if not days:
            continue
        tab = d.name in _RAW_DESC
        st["catalogo"][f"2 Grabacion diaria/{d.name}/"] = {
            "nombre": f"grabacion_{d.name}", "pais": "", "clase": "Grabación bruta", "carpeta": f"2 Grabacion diaria/{d.name}/",
            "fuente": "motor (collector.mjs)", "freq": "diaria", "desc": _RAW_DESC.get(d.name, "Tipo JSON (una columna j): ya no se exporta; las tablas legibles están en 3-8."),
            "filas": "", "columnas": "", "desde": days[0], "hasta": days[-1], "tk_max": "", "actualizado": "",
            "nota": f"{len(days)} ficheros diarios" + ("" if tab else " · congelado (desde el 1 ene 2027 solo ctx, hluniv, cflow)")}


def _csv_bytes(rows, cols):
    d = pd.DataFrame(rows, columns=cols)
    from io import StringIO
    b = StringIO()
    d.to_csv(b, sep=";", decimal=",", index=False, float_format="%.15g", lineterminator="\r\n")
    return ("\ufeff" + b.getvalue()).encode("utf-8")


def _orden(rel):
    return (rel.split("/")[0], rel)


def _catalogo_manifest(W, out, st):
    cat = [st["catalogo"][k] for k in sorted(st["catalogo"], key=_orden)]
    W.texto("CATALOGO.csv", _csv_bytes(cat, CAT_COLS))
    man = [{"ruta": r, **{k: v[k] for k in ("bytes", "sha256", "filas")}} for r, v in
           list(st["propios"].items()) + list(st["externos"].items())]
    man.sort(key=lambda x: _orden(x["ruta"]))
    W.texto("MANIFEST.csv", _csv_bytes(man, ["ruta", "bytes", "sha256", "filas"]))


# ───────────────────────── extra entries ─────────────────────────
def entradas_cadenas(eng, n=N_SESIONES):
    """raw chains of the last n sessions that have a base snapshot, one entry per underlying and day."""
    from . import tradier_cap as tc
    snaps = tc._snapshots(Path(eng))
    out = []
    for day in sorted(d for d in snaps if tc._base_pass(snaps[d]))[-n:]:
        base = tc._base_pass(snaps[day])
        for f in sorted(snaps[day][base]):
            out.append({"nombre": f"cadena_{f.stem}_{day}", "pais": "US", "clase": "Opciones",
                        "carpeta": f"6 Opciones/Tradier/cadenas/{f.stem}/{day}.csv", "fuente": "Tradier (greeks ORATS)",
                        "freq": "diaria", "grupo": "cadenas", "parquet": str(f),
                        "desc": f"Cadena completa de {f.stem} el {day} (pasada {base}): bid/ask, último, volumen, OI del día anterior, greeks e IV."})
    return out


def entradas_hist(eng, out):
    """«1 Historico» CSVs (daily.py export_hist) for the catalogue and the manifest."""
    out, res = Path(out), []
    for f in sorted((Path(eng) / "db" / "hist").glob("*.parquet")):
        if not (out / "1 Historico" / f"{f.stem}.csv").exists():
            continue
        c, p, fu = HIST.get(f.stem, ("", "", ""))
        res.append({"nombre": f.stem, "pais": p, "clase": c, "carpeta": f"1 Historico/{f.stem}.csv", "fuente": fu,
                    "freq": "diaria (backfill)", "desc": "", "parquet": str(f), "externo": True})
    return res


def catalogo(eng):
    """the catalogue rows as the last export left them (for ESTADO.html)."""
    st = _load(eng)
    return [st["catalogo"][k] for k in sorted(st["catalogo"], key=_orden)]


def main(argv):
    """python -m sokoresearch espejo [OUT]: mirror what tablas / macro_pais / tradier_cap / calidad already built."""
    from . import paths
    eng = Path(os.environ.get("SOKO_ENG") or paths.ENGINE)
    out = Path(argv[0]) if argv else salida()
    entries = entradas_guardadas(eng)
    r = export(eng, out, entries + entradas_cadenas(eng) + entradas_hist(eng, out))
    print(json.dumps(r, ensure_ascii=False))
    return 1 if r["fallos"] else 0


def salida():
    return Path(os.environ.get("SOKO_OUT") or Path.home() / "Desktop" / "Sokovia Datos")


def entradas_guardadas(eng):
    """the entries of the last build of each module, kept in db/tablas/_entradas.json by `guardar_entradas`."""
    try:
        return json.loads((Path(eng) / "db" / "tablas" / "_entradas.json").read_text(encoding="utf-8")).get("entradas", [])
    except (OSError, ValueError):
        return []


def guardar_entradas(eng, nuevas, modulo, completo=True):
    """merge the entries just built by `modulo` into db/tablas/_entradas.json (by name), so a partial build (the hourly
    pass) and `espejo` alone still see every table. completo=True: the module's entries not built now are dropped."""
    p = Path(eng) / "db" / "tablas" / "_entradas.json"
    old = {e["nombre"]: e for e in entradas_guardadas(eng) if not (completo and e.get("modulo") == modulo)}
    for e in nuevas:
        old[e["nombre"]] = {k: (str(v) if k in ("parquet", "tk_max") and v is not None else v) for k, v in e.items()}
        old[e["nombre"]]["modulo"] = modulo
    old = {k: v for k, v in old.items() if Path(v["parquet"]).exists()}
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps({"entradas": [old[k] for k in sorted(old)]}, ensure_ascii=False, indent=0, default=str),
                   encoding="utf-8")
    os.replace(tmp, p)
    return [old[k] for k in sorted(old)]
