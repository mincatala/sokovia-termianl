"""Data quality for the PC database (agent A4): gaps in the recordings, daily checks per table, and a key scan.

    build(eng, out=None, repo=None, entradas=None) -> list[dict]   tables '9 Calidad/huecos.csv' and '9 Calidad/controles.csv'
    claves(eng, out=None, repo=None) -> {"salidas": [...], "repo": [...]}   files holding a config.json value (names only)

Huecos (RES-1 without an engine heartbeat): for every raw type, the intervals without records longer than 3x its typical
period (median gap between records, at least 1 min; at least 10 min to count). Cause:
  motor_apagado  no type at all recorded inside the interval (or runner.log says the engine stopped / started there)
  fuente_caida   other types did record: this source failed or answered nothing new
  sin_cambios    same, for types the engine records only when the document changes (ecal, macro, dots, nowc, fchist, opt, swu, g10, chain, sect, lev, mkt)
A gap still open at the end (last record → now) has abierto = 1 and no end (hasta, minutos empty).

Controles, per canonical table in db/tablas: duplicated rows (same tk + key for tablas.py tables, whole row otherwise),
tk null, tk in the future (more than 5 min; AVISO when the table marks tk as approximate end of day, which is later than the
truth, never earlier), rows vs the last count of an earlier day (fewer = ERROR: tables only grow), age of the last tk vs
the table's frequency (AVISO). Plus two rows for the key scan: no CSV / text output and no repo file holds a value of
config.json. The values are read from eng/config.json and never printed, logged or stored (only a hash of the set, to
know when the scan cache is stale)."""
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

_TK = re.compile(rb'^\{\s*"tk"\s*:\s*(\d+)')
EVENTO = {"ecal", "macro", "dots", "nowc", "fchist", "opt", "swu", "g10", "chain", "sect", "lev", "mkt"}
MIN_GAP_MS = 10 * 60000


def _log(m):
    print(f"[calidad] {m}", flush=True)


def _write(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)
    return str(path)


def _state(eng):
    try:
        return json.loads((Path(eng) / "db" / "tablas" / "_calidad.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(eng, st):
    p = Path(eng) / "db" / "tablas" / "_calidad.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(st, indent=0, sort_keys=True), encoding="utf-8")
    os.replace(tmp, p)


# ───────────────────────── record times per raw type (cached per file) ─────────────────────────
def _tks_file(f):
    out = []
    try:
        with gzip.open(f, "rb") as g:
            for line in g:
                m = _TK.match(line)
                if m:
                    out.append(int(m.group(1)))
    except (EOFError, OSError):
        pass  # a member cut by a crash: keep what was read
    return out


def tiempos(eng):
    """{tipo: sorted np.array of tk (ms)} from db/raw, with a cache per day file in db/tablas/_calidad_tk/."""
    raw, cache = Path(eng) / "db" / "raw", Path(eng) / "db" / "tablas" / "_calidad_tk"
    res = {}
    if not raw.exists():
        return res
    for tdir in sorted(p for p in raw.iterdir() if p.is_dir()):
        acc = []
        for f in sorted(tdir.glob("*.ndjson.gz")):
            st = f.stat()
            sig = [st.st_size, st.st_mtime_ns]
            cf = cache / tdir.name / (f.name[:10] + ".json")
            tk = None
            try:
                c = json.loads(cf.read_text())
                if c.get("sig") == sig:
                    tk = c["tk"]
            except (OSError, ValueError):
                pass
            if tk is None:
                tk = _tks_file(f)
                cf.parent.mkdir(parents=True, exist_ok=True)
                cf.write_text(json.dumps({"sig": sig, "tk": tk}))
            acc.extend(tk)
        if acc:
            res[tdir.name] = np.unique(np.asarray(acc, dtype=np.int64))
    return res


_TS = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)(Z|[+-]\d{2}:?\d{2})?")
_ARR = re.compile(r"start|arranc|launch|spawn|restart|reinici|running|up\b", re.I)
_PAR = re.compile(r"stop|exit|crash|kill|closed|parad|muri|died|fail", re.I)


def runner_eventos(eng):
    """[(ms, 'arranque'|'parada')] from eng/autorun/runner.log (best effort: any line with a date and a keyword).
    Only the kind and the time are kept, never the text."""
    p = Path(eng) / "autorun" / "runner.log"
    ev = []
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()[-20000:]
    except OSError:
        return ev
    for ln in lines:
        m = _TS.search(ln)
        if not m:
            continue
        kind = "parada" if _PAR.search(ln) else "arranque" if _ARR.search(ln) else None
        if not kind:
            continue
        t = pd.Timestamp(f"{m.group(1)} {m.group(2)}")
        t = t.tz_localize("UTC") if m.group(3) == "Z" else t.tz_localize(m.group(3)) if m.group(3) else \
            t.tz_localize("Europe/Madrid", ambiguous="NaT", nonexistent="NaT")
        if t is not pd.NaT:
            ev.append((int(t.tz_convert("UTC").value // 1_000_000), kind))
    return ev


def huecos(eng, now_ms=None):
    T = tiempos(eng)
    now_ms = now_ms or int(time.time() * 1000)
    todos = np.unique(np.concatenate(list(T.values()))) if T else np.zeros(0, np.int64)
    ev = runner_eventos(eng)
    ev_t = np.asarray([e[0] for e in ev], dtype=np.int64)
    rows = []
    for tipo, tk in sorted(T.items()):
        if len(tk) < 3:
            continue
        b = tk[np.concatenate([[True], np.diff(tk) > 1000])]  # records within 1 s are one burst
        d = np.diff(b)
        if not len(d):
            continue
        per = max(60000, float(np.median(d)))
        lim = max(MIN_GAP_MS, 3 * per)
        ends = list(zip(b[:-1], b[1:], [0] * len(d)))
        ends.append((b[-1], now_ms, 1))
        for a, z, abierto in ends:
            if z - a <= lim:
                continue
            i0, i1 = np.searchsorted(todos, a, "right"), np.searchsorted(todos, z, "left")
            otros = int(i1 - i0)
            j0, j1 = np.searchsorted(ev_t, a - 300000), np.searchsorted(ev_t, z + 300000)
            kinds = [ev[j][1] for j in range(j0, j1)]
            if otros == 0 or "parada" in kinds:
                causa = "motor_apagado"
            else:
                causa = "sin_cambios" if tipo in EVENTO else "fuente_caida"
            evid = (f"runner.log: {kinds.count('parada')} parada(s), {kinds.count('arranque')} arranque(s)" if kinds
                    else "sin runner.log" if not ev else "")
            # a gap still open has no end yet (hasta / minutos empty), so the table does not change from one run to the next
            rows.append({"tipo": tipo, "desde": pd.Timestamp(int(a), unit="ms", tz="UTC"),
                         "hasta": pd.NaT if abierto else pd.Timestamp(int(z), unit="ms", tz="UTC"),
                         "minutos": np.nan if abierto else round((z - a) / 60000, 1),
                         "periodo_tipico_min": round(per / 60000, 1), "causa": causa,
                         "registros_otros_tipos": np.nan if abierto else otros,
                         "abierto": abierto, "evidencia": evid})
    cols = ["tipo", "desde", "hasta", "minutos", "periodo_tipico_min", "causa", "registros_otros_tipos", "abierto", "evidencia"]
    df = pd.DataFrame(rows, columns=cols)
    if len(df):
        df = df.sort_values(["desde", "tipo"], kind="stable").reset_index(drop=True)
    else:
        df = df.astype({"desde": "datetime64[ms, UTC]", "hasta": "datetime64[ms, UTC]"})
    return df


# ───────────────────────── checks per table ─────────────────────────
def _horas_freq(freq):
    """expected maximum age of the last tk, in hours (None = no check)."""
    f = (freq or "").lower()
    if re.search(r"evento|cambia|pasada|fijo|publicaci|subasta|reuni|por evento", f) and not re.search(r"min|\bh\b|hora", f):
        return None
    if re.search(r"minuto|\d+\s*min", f):
        return 6
    if re.search(r"\b1 h\b|cada hora|\bh\)|horari", f):
        return 12
    if "diaria" in f:
        return 96  # weekends and holidays
    if "semanal" in f:
        return 24 * 10
    if "mensual" in f:
        return 24 * 40
    if "trimestral" in f:
        return 24 * 100
    return None


def _tablas(eng, entradas):
    """(nombre, parquet, freq, claves) for every canonical table (not the per-country / per-class copies)."""
    T = Path(eng) / "db" / "tablas"
    freq, claves = {}, {}
    try:
        from . import tablas as A1
        for t in A1.TABLES:
            freq[t.nombre] = t.freq
            claves[t.nombre] = ["tk"] + [c for c, _ in t.cols[: t.nkey]]
    except Exception:
        pass
    for e in entradas or []:
        freq.setdefault(e.get("tabla") or e["nombre"], e.get("freq"))
    out = []
    for f in sorted(T.glob("*.parquet")):
        out.append((f.stem, f, freq.get(f.stem), claves.get(f.stem)))
    for f in sorted((T / "macro_pais" / "_global").glob("*.parquet")):
        n = "mp_" + f.stem
        out.append((n, f, freq.get(n), None))
    return out


def controles(eng, entradas=None, now=None):
    now = now or pd.Timestamp.now(tz="UTC")
    st = _state(eng)
    hoy = now.tz_convert("Europe/Madrid").strftime("%Y-%m-%d")
    hist = st.get("filas") or {}
    prev_day = max([d for d in hist if d < hoy], default=None)
    prev = hist.get(prev_day, {}) if prev_day else {}
    rows, cuenta = [], {}
    for nombre, f, freq, key in _tablas(eng, entradas):
        if nombre.startswith("calidad_"):
            continue
        try:
            df = pd.read_parquet(f)
        except Exception as e:
            rows.append({"tabla": nombre, "control": "lectura", "estado": "ERROR", "valor": np.nan, "detalle": type(e).__name__})
            continue
        n = len(df)
        cuenta[nombre] = n
        k = [c for c in (key or []) if c in df.columns] or list(df.columns)
        try:
            dup = int(df.duplicated(subset=k).sum()) if n else 0
        except TypeError:  # unhashable cells
            dup = int(df.astype(str).duplicated(subset=k).sum())
        rows.append({"tabla": nombre, "control": "duplicados", "estado": "ERROR" if dup else "OK", "valor": dup,
                     "detalle": "clave tk + " + ", ".join(k[1:]) if key else "fila entera"})
        tk = df["tk"] if "tk" in df.columns and isinstance(df["tk"].dtype, pd.DatetimeTZDtype) else None
        if tk is None:
            rows.append({"tabla": nombre, "control": "tk", "estado": "OK", "valor": np.nan, "detalle": "tabla sin tk (ficha o resumen)"})
        else:
            nul = int(tk.isna().sum())
            rows.append({"tabla": nombre, "control": "tk_nulo", "estado": ("ERROR" if key else "AVISO") if nul else "OK",
                         "valor": nul, "detalle": "" if not nul else "tk obligatorio en las tablas de cambios" if key
                         else "filas sin momento conocido (p. ej. datos revisados): no usar en backtests point-in-time"})
            fut = tk > now + pd.Timedelta(minutes=5)
            nf = int(fut.sum())
            aprox = "tk_aprox" in df.columns and nf and bool((df.loc[fut, "tk_aprox"] == 1).all())
            tf = tk[fut]
            cierre = nf and bool(((tf - now) <= pd.Timedelta(days=1)).all()) and bool(
                tf.dt.strftime("%H:%M:%S").isin(["00:00:00", "23:59:59"]).all())
            det = "" if not nf else "tk aproximado al final del día (más tarde que la verdad)" if aprox else \
                "fila del día en curso, fechada al cierre del día (24:00 UTC): cambia hasta entonces" if cierre else "tk posterior a ahora"
            rows.append({"tabla": nombre, "control": "tk_futuro", "estado": "OK" if not nf else "AVISO" if aprox or cierre else "ERROR",
                         "valor": nf, "detalle": det})
            h = _horas_freq(freq)
            if h is not None and tk.notna().any():
                edad = (now - tk.max()).total_seconds() / 3600
                rows.append({"tabla": nombre, "control": "actualizacion", "estado": "AVISO" if edad > h else "OK",
                             "valor": np.nan, "detalle": f"último tk {tk.max():%Y-%m-%d %H:%M} UTC (esperado cada ≤ {h} h, {freq})"})
        if nombre in prev:
            p = prev[nombre]
            rows.append({"tabla": nombre, "control": "filas_vs_ayer", "estado": "ERROR" if n < p else "OK", "valor": n - p,
                         "detalle": f"{n} filas; {p} el {prev_day}" + (" · la tabla encoge" if n < p else "")})
        else:
            rows.append({"tabla": nombre, "control": "filas_vs_ayer", "estado": "OK", "valor": np.nan,
                         "detalle": f"{n} filas; sin recuento de un día anterior"})
    hist[hoy] = cuenta
    st["filas"] = {d: hist[d] for d in sorted(hist)[-10:]}
    _save_state(eng, st)
    return rows


# ───────────────────────── key scan ─────────────────────────
_SECRETO = re.compile(r"key|secret|token|pass|pwd|auth|bearer|client|addr", re.I)
_BEARER = re.compile(rb"Bearer\s+[A-Za-z0-9_\-\.]{20,}")


def _valores(cfg, name=""):
    if isinstance(cfg, dict):
        for k, v in cfg.items():
            yield from _valores(v, str(k))
    elif isinstance(cfg, list):
        for v in cfg:
            yield from _valores(v, name)
    elif isinstance(cfg, str):
        s = cfg.strip()
        tokenish = len(s) >= 12 and not re.search(r"\s", s) and not re.match(r"(?i)https?:|[a-z]:\\|/", s) \
            and "\\" not in s and "/" not in s
        if (tokenish or (_SECRETO.search(name) and len(s) >= 6)) and s.lower() not in ("true", "false", "paper", "testnet"):
            yield s


def _secretos(eng):
    p = Path(eng) / "config.json"
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return sorted({v.encode("utf-8") for v in _valores(cfg)})


_EXT = {".csv", ".txt", ".html", ".htm", ".json", ".md", ".js", ".mjs", ".py", ".toml", ".ndjson", ".log", ".ps1", ".bat",
        ".cmd", ".yml", ".yaml", ".ini", ".cfg", ".xml", ".ipynb", ".sql", ""}


def _files_repo(repo):
    try:
        r = subprocess.run(["git", "-C", str(repo), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True,
                           timeout=60, creationflags=0x08000000 if os.name == "nt" else 0)
        if r.returncode == 0:
            return [Path(repo) / x.decode("utf-8", "replace") for x in r.stdout.split(b"\0") if x]
    except (OSError, subprocess.SubprocessError):
        pass
    return [p for p in Path(repo).rglob("*") if p.is_file() and ".git" not in p.parts and "node_modules" not in p.parts]


def _files_out(out):
    return [p for p in Path(out).rglob("*") if p.is_file() and p.suffix.lower() in _EXT and not p.name.endswith(".tmp")]


def _tiene(path, vals, chunk=1 << 24):
    olap = max([len(v) for v in vals] + [80])
    prev = b""
    try:
        with open(path, "rb") as f:
            while True:
                b = f.read(chunk)
                if not b:
                    return False
                buf = prev + b
                if any(v in buf for v in vals) or _BEARER.search(buf):
                    return True
                prev = buf[-olap:]
    except OSError:
        return False


def claves(eng, out=None, repo=None):
    """names of the files (relative) that contain a value of config.json or a Bearer token. None for a root not given."""
    vals = _secretos(eng)
    st = _state(eng)
    hv = hashlib.sha256(b"\0".join(hashlib.sha256(v).digest() for v in (vals or []))).hexdigest()
    cache = st.get("claves_cache") if st.get("claves_hash") == hv else {}
    cache = cache or {}
    res, nuevo = {}, {}
    for nombre, root, files in (("salidas", out, _files_out if out else None), ("repo", repo, _files_repo if repo else None)):
        if files is None or not Path(root).exists():
            res[nombre] = None
            continue
        bad = []
        for p in files(root):
            try:
                s = p.stat()
            except OSError:
                continue
            k = f"{nombre}|{p}"
            sig = [s.st_size, s.st_mtime_ns]
            if cache.get(k) == sig:
                nuevo[k] = sig
                continue
            if _tiene(p, vals or []):
                bad.append(str(p.relative_to(root)))
            else:
                nuevo[k] = sig  # clean files only: a dirty one is scanned again next time
        res[nombre] = sorted(bad)
    st = _state(eng)
    st["claves_hash"], st["claves_cache"] = hv, nuevo
    _save_state(eng, st)
    res["config"] = vals is not None
    return res


# ───────────────────────── build ─────────────────────────
def build(eng, out=None, repo=None, entradas=None, now=None):
    eng = Path(eng)
    T = eng / "db" / "tablas"
    t0 = time.time()
    H = huecos(eng, None if now is None else int(now.value // 1_000_000))
    C = controles(eng, entradas, now)
    K = claves(eng, out, repo)
    for nombre in ("salidas", "repo"):
        v = K.get(nombre)
        if v is None:
            C.append({"tabla": f"claves_{nombre}", "control": "claves", "estado": "OK", "valor": np.nan,
                      "detalle": "no revisado (carpeta no dada)"})
        else:
            C.append({"tabla": f"claves_{nombre}", "control": "claves", "estado": "ERROR" if v else "OK", "valor": len(v),
                      "detalle": ("ficheros con un valor de config.json: " + ", ".join(v[:20])) if v else
                      "OK" if K["config"] else "OK (no hay config.json: nada que buscar)"})
    C = pd.DataFrame(C, columns=["tabla", "control", "estado", "valor", "detalle"])
    C.insert(0, "dia", (now or pd.Timestamp.now(tz="UTC")).tz_convert("Europe/Madrid").strftime("%Y-%m-%d"))
    ph, pc = _write(H, T / "calidad_huecos.parquet"), _write(C, T / "calidad_controles.parquet")
    msg = "claves: " + " · ".join(f"{k} " + ("OK" if not K[k] else ", ".join(K[k])) for k in ("salidas", "repo") if K[k] is not None)
    _log(f"{len(H)} huecos, {int((C.estado == 'ERROR').sum())} controles con ERROR, {msg}, {time.time() - t0:.1f} s")
    return [
        {"nombre": "calidad_huecos", "pais": "", "clase": "Calidad", "carpeta": "9 Calidad/huecos.csv", "parquet": ph,
         "fuente": "db/raw (tk de cada registro) · autorun/runner.log", "freq": "diaria", "filas": len(H),
         "desc": "Intervalos sin registros de cada tipo grabado (> 3x su periodo típico): motor_apagado, fuente_caida o sin_cambios."},
        {"nombre": "calidad_controles", "pais": "", "clase": "Calidad", "carpeta": "9 Calidad/controles.csv", "parquet": pc,
         "fuente": "db/tablas", "freq": "diaria", "filas": len(C),
         "desc": "Controles de cada tabla (duplicados, tk nulo o futuro, filas frente a ayer, última actualización) y búsqueda de claves en las salidas y el repo."},
    ]
