"""espejo.py + calidad.py + tools/autorun/daily.py (agent A4 of the PC database).

    python research/tests/test_espejo.py          (or pytest research/tests/test_espejo.py)

Synthetic tests always run. The end-to-end test runs on a copy of the real sample ($SOKO_TEST_ENG, else ~/sample/eng;
the ForexFactory history from $SOKO_FFHIST, else ~/sample/ffhist/Ehsanrs2/forex_factory_cache.csv) and is skipped when
there is none. Nothing outside a temporary folder is written."""
import contextlib
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

RESEARCH = Path(__file__).resolve().parents[1]
REPO = RESEARCH.parent
sys.path.insert(0, str(RESEARCH))
from sokoresearch import calidad, espejo  # noqa: E402

_HOMES = [Path.home(), Path("/home/user")]
SAMPLE = Path(os.environ.get("SOKO_TEST_ENG") or next((h / "sample" / "eng" for h in _HOMES if (h / "sample" / "eng").exists()),
                                                     Path.home() / "sample" / "eng"))
FFHIST = Path(os.environ.get("SOKO_FFHIST") or next((h / "sample/ffhist/Ehsanrs2/forex_factory_cache.csv" for h in _HOMES
                                                     if (h / "sample/ffhist/Ehsanrs2/forex_factory_cache.csv").exists()),
                                                    Path.home() / "sample/ffhist/Ehsanrs2/forex_factory_cache.csv"))


def _read(p):
    return pd.read_csv(p, sep=";", decimal=",", encoding="utf-8-sig", low_memory=False)


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _tree(root, skip=()):
    """{relative path: sha256} of every file under root (except the given top folders / files)."""
    out = {}
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            if rel.split("/")[0] not in skip:
                out[rel] = _sha(p)
    return out


def _personal(out):
    """Pau's own things in the output folder."""
    (out / "Models" / "PER VALIDAR").mkdir(parents=True)
    (out / "Models" / "Validats").mkdir(parents=True)
    (out / "Models" / "Validats" / "m.ipynb").write_text('{"cells": []}')
    (out / "Models" / "PER VALIDAR" / "notas.txt").write_text("mis notas")
    (out / "informe.pdf").write_bytes(os.urandom(4000))
    (out / "cosas.zip").write_bytes(b"PK\x03\x04" + os.urandom(100))
    (out / "mi_pagina.html").write_text("<html>mía</html>")
    (out / "5 Mercados").mkdir()
    (out / "5 Mercados" / "mi_hoja.xlsx").write_bytes(b"mine")  # his own file inside a mirror folder


def _check_mirror(out, ajenos=()):
    """every CSV reads with ';' and ',', the manifest matches the files, the catalogue lists them."""
    man = _read(out / "MANIFEST.csv")
    assert len(man) > 0
    for r in man.itertuples():
        p = out.joinpath(*r.ruta.split("/"))
        assert p.exists(), r.ruta
        assert p.stat().st_size == r.bytes, r.ruta
        assert _sha(p) == r.sha256, r.ruta
        if str(r.ruta).endswith(".csv"):
            d = _read(p)
            assert len(d) == int(r.filas), (r.ruta, len(d), r.filas)
    cat = _read(out / "CATALOGO.csv")
    assert list(cat.columns) == espejo.CAT_COLS
    rutas = set(man.ruta)
    for c, n in zip(cat.carpeta, cat.filas):
        if not str(c).endswith("/") and n != 0:
            assert c in rutas, c
    for p in out.rglob("*.csv"):
        rel = p.relative_to(out).as_posix()
        top = rel.split("/")[0]
        if top in espejo.CARPETAS and rel not in ajenos:
            assert rel in rutas, f"CSV not in the manifest: {rel}"
        _read(p)  # every CSV at all reads in the Excel format
    return man, cat


# ───────────────────────── synthetic ─────────────────────────
def _entries(eng, n=60):
    T = eng / "db" / "tablas"
    T.mkdir(parents=True, exist_ok=True)
    tk = pd.date_range("2026-01-15 10:00", periods=n, freq="7D", tz="UTC")
    a = pd.DataFrame({"tk": tk, "sym": "SPY", "fecha": tk.strftime("%Y-%m-%d"), "close": np.linspace(1.5, 600.25, n),
                      "ok": True})
    a.to_parquet(T / "a.parquet", index=False)
    b = pd.DataFrame({"dia": np.repeat([f"2026-12-{d:02d}" for d in range(1, 26)], 3), "strike": np.tile([1.0, 2.0, 3.0], 25),
                      "gex": 0.5})
    b.to_parquet(T / "opt_flow.parquet", index=False)
    return [
        {"nombre": "a", "pais": "US", "clase": "Renta variable", "carpeta": "5 Mercados/Renta variable/a.csv",
         "fuente": "test", "freq": "diaria", "desc": "prueba", "parquet": str(T / "a.parquet")},
        {"nombre": "opt_flow", "pais": "US", "clase": "opciones", "carpeta": "6 Opciones/Tradier/flow.csv", "fuente": "t",
         "freq": "diaria", "desc": "", "parquet": str(T / "opt_flow.parquet")},
    ]


def test_excel_format():
    d = pd.DataFrame({"x": [1.25, np.nan],
                      "tk": pd.to_datetime(["2026-07-01 10:00:00.123", "2026-01-01 23:30:00"], utc=True, format="ISO8601"),
                      "fecha_pub": pd.to_datetime(["2026-07-01 12:30", None], utc=True, format="ISO8601"), "s": ["a;b", None]})
    x = espejo.a_excel(d)
    assert list(x.columns) == ["hora_madrid", "x", "tk_utc", "fecha_pub_madrid", "fecha_pub_utc", "s"]
    assert x.hora_madrid.tolist() == ["2026-07-01 12:00", "2026-01-02 00:30"]  # CEST +2, CET +1
    assert x.tk_utc.tolist() == ["2026-07-01T10:00:00.123Z", "2026-01-01T23:30:00.000Z"]
    assert x.fecha_pub_madrid.iloc[1] is None
    with tempfile.TemporaryDirectory() as t:
        espejo._to_csv(x, Path(t) / "x.csv")
        raw = (Path(t) / "x.csv").read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf") and b"1,25" in raw and b'"a;b"' in raw
        back = _read(Path(t) / "x.csv")
        assert back.x.iloc[0] == 1.25 and back.s.iloc[0] == "a;b"


def test_export_rules():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        eng, out = t / "eng", t / "out"
        out.mkdir()
        _personal(out)
        before = _tree(out)
        es = _entries(eng)
        r = espejo.export(eng, out, es)
        assert not r["fallos"], r
        a = _read(out / "5 Mercados" / "Renta variable" / "a.csv")
        assert a.columns[0] == "hora_madrid" and "tk_utc" in a.columns and a.close.iloc[-1] == 600.25
        fl = _read(out / "6 Opciones" / "Tradier" / "flow.csv")
        assert fl.dia.nunique() == espejo.N_SESIONES and fl.dia.min() == "2026-12-06"  # last 20 sessions only
        _check_mirror(out)
        # Pau's files are identical
        after = _tree(out)
        assert {k: v for k, v in after.items() if k in before} == before
        # second run: nothing changes on disk
        mt = {p: p.stat().st_mtime_ns for p in out.rglob("*") if p.is_file()}
        time.sleep(0.05)
        r2 = espejo.export(eng, out, es)
        assert r2["escritos"] == 0, r2
        assert {p: p.stat().st_mtime_ns for p in out.rglob("*") if p.is_file()} == mt
        # a Parquet rewritten with the same content: the CSV is not rewritten either
        pd.read_parquet(es[0]["parquet"]).to_parquet(es[0]["parquet"], index=False)
        assert espejo.export(eng, out, es)["escritos"] == 0
        # Excel holds the file open → <name>_nuevo.csv, then back to the real name
        pd.concat([pd.read_parquet(es[0]["parquet"])] * 2).to_parquet(es[0]["parquet"], index=False)
        real = os.replace
        target = str(out / "5 Mercados" / "Renta variable" / "a.csv")

        def locked(src, dst):
            if str(dst) == target:
                raise PermissionError(13, "in use")
            return real(src, dst)
        espejo.os.replace = locked
        try:
            r3 = espejo.export(eng, out, es)
        finally:
            espejo.os.replace = real
        nuevo = out / "5 Mercados" / "Renta variable" / "a_nuevo.csv"
        assert nuevo.exists() and r3["bloqueados"] == ["5 Mercados/Renta variable/a.csv"]
        assert len(_read(nuevo)) == 120 and len(_read(target)) == 60
        cat = _read(out / "CATALOGO.csv")
        assert "bloqueado" in cat.set_index("carpeta").loc["5 Mercados/Renta variable/a_nuevo.csv", "nota"]
        _check_mirror(out)
        r4 = espejo.export(eng, out, es)
        assert not nuevo.exists() and len(_read(target)) == 120 and r4["borrados"] == ["5 Mercados/Renta variable/a_nuevo.csv"]
        # > Excel's limit: one CSV per year, and the old single file (ours) goes
        g = pd.read_parquet(es[0]["parquet"])
        pd.concat([g, g.tail(1)]).to_parquet(es[0]["parquet"], index=False)  # the table grows past the limit
        espejo.EXCEL_MAX, old_max = 110, espejo.EXCEL_MAX
        try:
            espejo.export(eng, out, es)
        finally:
            espejo.EXCEL_MAX = old_max
        d = out / "5 Mercados" / "Renta variable"
        assert sorted(p.name for p in d.iterdir()) == ["a_2026.csv", "a_2027.csv"], sorted(p.name for p in d.iterdir())
        assert len(_read(d / "a_2026.csv")) == 102 and len(_read(d / "a_2027.csv")) == 19
        _check_mirror(out)
        # a file with our name that is not ours (different header) is never overwritten
        (d / "b.csv").write_text("mis;columnas\n1;2\n")
        es2 = es + [{**es[0], "nombre": "b", "carpeta": "5 Mercados/Renta variable/b.csv"}]
        r5 = espejo.export(eng, out, es2)
        assert (d / "b.csv").read_text() == "mis;columnas\n1;2\n" and (d / "b_nuevo.csv").exists() and r5["ajenos"]
        # never outside its folders
        bad = [{**es[0], "nombre": "x", "carpeta": "Models/x.csv"}, {**es[0], "nombre": "y", "carpeta": "../y.csv"},
               {**es[0], "nombre": "z", "carpeta": "1 Historico/z.csv"}]
        r6 = espejo.export(eng, out, bad)
        assert len(r6["fallos"]) == 3 and not (out / "Models" / "x.csv").exists() and not (t / "y.csv").exists()
        # Pau's files are still identical
        after = _tree(out)
        assert {k: v for k, v in after.items() if k in before} == before


def test_chains_rotation():
    """raw Tradier chains: one CSV per underlying and day, only the last 20 sessions; older ones (ours) are removed."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        eng, out = t / "eng", t / "out"
        out.mkdir()
        days = [str(d.date()) for d in pd.bdate_range("2027-01-04", periods=22)]

        def snap(day):
            f = eng / "db" / "optchain" / day / "cierre" / "SPY.parquet"
            f.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame({"symbol": ["SPY270115C00700000"], "bid": [1.5], "ts_captura": pd.Timestamp(day + " 21:00", tz="UTC")}
                         ).to_parquet(f, index=False)
        for d in days:
            snap(d)
        (out / "6 Opciones" / "Tradier" / "cadenas" / "SPY").mkdir(parents=True)
        mine = out / "6 Opciones" / "Tradier" / "cadenas" / "SPY" / "mis_notas.csv"
        mine.write_text("x\n")
        espejo.export(eng, out, espejo.entradas_cadenas(eng))
        got = sorted(p.stem for p in (out / "6 Opciones" / "Tradier" / "cadenas" / "SPY").glob("20*.csv"))
        assert got == days[-20:]
        snap("2027-02-03")
        r = espejo.export(eng, out, espejo.entradas_cadenas(eng))
        got = sorted(p.stem for p in (out / "6 Opciones" / "Tradier" / "cadenas" / "SPY").glob("20*.csv"))
        assert got == (days + ["2027-02-03"])[-20:] and r["borrados"] == [f"6 Opciones/Tradier/cadenas/SPY/{days[2]}.csv"]
        assert mine.read_text() == "x\n"
        c = _read(out / "6 Opciones" / "Tradier" / "cadenas" / "SPY" / "2027-02-03.csv")
        assert "ts_captura_madrid" in c.columns and c.bid.iloc[0] == 1.5
        _check_mirror(out, {"6 Opciones/Tradier/cadenas/SPY/mis_notas.csv"})


def test_dedupe_and_suppress():
    e = lambda n, c, f, tabla=None: {"nombre": n, "carpeta": c, "filas": f, "parquet": "x", "tabla": tabla or n}
    by, dropped = espejo._dedupe([e("nowcast", "4 Forecasts y sorpresas/nowcasts.csv", 10),
                                  e("mp_nowcasts", "4 Forecasts y sorpresas/nowcasts.csv", 5),
                                  e("g10_us", "3 Macro por pais/US/banco_central/g10_tipos.csv", 3, "g10"),
                                  e("p", "3 Macro por pais/US/x.csv", 1), e("q", "3 Macro por pais/US/x.csv", 2)])
    assert by["4 Forecasts y sorpresas/nowcasts.csv"]["nombre"] == "mp_nowcasts"
    assert by["3 Macro por pais/US/x.csv"]["nombre"] == "q"
    assert set(dropped) == {"nowcast", "g10_us", "p"}


def _raw(eng, tipo, tks):
    d = eng / "db" / "raw" / tipo
    d.mkdir(parents=True, exist_ok=True)
    with gzip.open(d / "2027-01-01.ndjson.gz", "wt", encoding="utf-8") as f:
        for tk in tks:
            f.write(json.dumps({"tk": int(tk), "x": 1}) + "\n")


def test_huecos_and_controles():
    T0 = 1798761600000  # 2027-01-01 00:00 UTC
    M = 60000
    with tempfile.TemporaryDirectory() as t:
        eng = Path(t) / "eng"
        a = [T0 + i * 5 * M for i in range(40)] + [T0 + (300 + i * 5) * M for i in range(20)]  # 195-300 min: engine off
        b = [x for x in a if not (T0 + 100 * M < x < T0 + 160 * M)]  # b alone stops 100-160 min: source down
        _raw(eng, "ctx", a)
        _raw(eng, "yq", b)
        now = pd.Timestamp(T0 + 400 * M, unit="ms", tz="UTC")
        H = calidad.huecos(eng, int(now.value // 1_000_000))
        closed = H[H.abierto == 0]
        yq = closed[closed.tipo == "yq"].sort_values("desde")
        assert yq.causa.tolist() == ["fuente_caida", "motor_apagado"], yq
        assert closed[closed.tipo == "ctx"].causa.tolist() == ["motor_apagado"]
        assert H[H.abierto == 1].hasta.isna().all()
        # engine stop in runner.log confirms engine off
        (eng / "autorun").mkdir()
        (eng / "autorun" / "runner.log").write_text("2027-01-01T01:50:00Z collector exited code 1\n")
        H2 = calidad.huecos(eng, int(now.value // 1_000_000))
        assert H2[(H2.tipo == "yq") & (H2.abierto == 0)].sort_values("desde").causa.iloc[0] == "motor_apagado"
        # controles: duplicates, future tk, a table that shrinks
        T = eng / "db" / "tablas"
        T.mkdir(parents=True, exist_ok=True)
        tk = pd.to_datetime([T0, T0, T0 + 86400000 * 5], unit="ms", utc=True)
        pd.DataFrame({"tk": tk, "v": [1.0, 1.0, 2.0]}).to_parquet(T / "t1.parquet")
        day1 = pd.Timestamp("2027-01-01 12:00", tz="UTC")
        C = pd.DataFrame(calidad.controles(eng, now=day1))
        c = C.set_index("control")
        assert c.loc["duplicados", "estado"] == "ERROR" and c.loc["tk_futuro", "estado"] == "ERROR"
        pd.DataFrame({"tk": tk[:1], "v": [1.0]}).to_parquet(T / "t1.parquet")
        C = pd.DataFrame(calidad.controles(eng, now=day1 + pd.Timedelta(days=1))).set_index("control")
        assert C.loc["filas_vs_ayer", "estado"] == "ERROR" and C.loc["filas_vs_ayer", "valor"] == -2


def test_key_scan():
    key = "ZZtestKEY" + "9f8e7d6c5b4a3210"
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        eng, out, repo = t / "eng", t / "out", t / "repo"
        for p in (eng, out / "5 Mercados", repo):
            p.mkdir(parents=True)
        (eng / "config.json").write_text(json.dumps({"tradierKey": key, "groq": {"k": "gsk_" + "a" * 30}, "fred": "",
                                                     "mode": "paper", "path": "C:\\Users\\x\\y"}))
        (out / "5 Mercados" / "ok.csv").write_text("a;b\n1;2\n")
        (repo / "code.py").write_text("x = 1\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert calidad.claves(eng, out, repo) == {"salidas": [], "repo": [], "config": True}
            (out / "5 Mercados" / "fuga.csv").write_text(f"a;b\n{key};2\n")
            (repo / "leak.txt").write_text("gsk_" + "a" * 30)
            r = calidad.claves(eng, out, repo)
            es = calidad.build(eng, out, repo)
        assert r["salidas"] == ["5 Mercados/fuga.csv"] and r["repo"] == ["leak.txt"]
        C = pd.read_parquet(es[1]["parquet"])
        assert (C[C.control == "claves"].estado == "ERROR").all()
        text = buf.getvalue() + C.to_csv() + json.dumps(calidad._state(eng))
        assert key not in text and "gsk_" + "a" * 30 not in text  # the values are never shown or stored


# ───────────────────────── end to end on the real sample ─────────────────────────
def _env(eng, out):
    e = dict(os.environ, SOKO_ENG=str(eng), SOKO_ENGINE=str(eng), SOKO_OUT=str(out), SOKO_REPO=str(REPO),
             SOKO_TRADIER="0", PYTHONPATH=str(RESEARCH))
    if FFHIST.exists():
        e["SOKO_FFHIST"] = str(FFHIST)
    return e


def test_end_to_end_sample():
    if not (SAMPLE / "db" / "raw").exists():
        print("  (no sample: skipped)")
        return
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        eng, out = t / "eng", t / "out"
        shutil.copytree(SAMPLE, eng)
        out.mkdir()
        _personal(out)
        before = _tree(out)
        env = _env(eng, out)
        t0 = time.time()
        r = subprocess.run([sys.executable, "-m", "sokoresearch", "datos"], cwd=RESEARCH, env=env, capture_output=True, text=True)
        t_datos = time.time() - t0
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
        man, cat = _check_mirror(out)
        assert len(man) > 100
        for top in ("3 Macro por pais", "4 Forecasts y sorpresas", "5 Mercados", "7 Posicionamiento y flujos", "8 Prediccion",
                    "9 Calidad"):
            assert (out / top).is_dir(), top
        assert (out / "4 Forecasts y sorpresas" / "Sokovia" / "fcst_sokovia.csv").exists()
        assert not (out / "4 Forecasts y sorpresas" / "modelos_sokovia").exists()
        assert not list(out.rglob("g10_tipos.csv"))
        C = _read(out / "9 Calidad" / "controles.csv")
        assert (C[C.control == "claves"].estado == "OK").all()
        after = _tree(out)
        assert {k: v for k, v in after.items() if k in before} == before, "Pau's files changed"
        # a second run changes nothing
        mt = {p: p.stat().st_mtime_ns for p in out.rglob("*") if p.is_file()}
        r = subprocess.run([sys.executable, "-m", "sokoresearch", "datos"], cwd=RESEARCH, env=env, capture_output=True, text=True)
        assert r.returncode == 0
        changed = [str(p.relative_to(out)) for p in out.rglob("*") if p.is_file() and mt.get(p) != p.stat().st_mtime_ns]
        assert not changed, changed
        # hourly pass after a new calendar capture and Polymarket record (what changes every hour), without Tradier
        for tipo in ("ecal", "poly"):
            f = sorted((eng / "db" / "raw" / tipo).glob("*.ndjson.gz"))[-1]
            with gzip.open(f, "rt", encoding="utf-8") as g:
                last = json.loads(g.read().strip().splitlines()[-1])
            last["tk"] += 3600000
            with gzip.open(f, "at", encoding="utf-8") as g:
                g.write(json.dumps(last) + "\n")
        t0 = time.time()
        r = subprocess.run([sys.executable, str(REPO / "tools" / "autorun" / "daily.py"), "rapido"], cwd=t, env=env,
                           capture_output=True, text=True)
        t_rapido = time.time() - t0
        assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
        assert "FAILED" not in r.stdout, r.stdout[-3000:]
        assert t_rapido < 60, t_rapido
        assert (out / "ESTADO.html").exists() and "Tablas por país y clase" in (out / "ESTADO.html").read_text(encoding="utf-8")
        _check_mirror(out)
        after = _tree(out)
        assert {k: v for k, v in after.items() if k in before} == before
        # the lock: a second daily.py while one runs is skipped
        (eng / "autorun" / "daily.lock").write_text("{}")
        r = subprocess.run([sys.executable, str(REPO / "tools" / "autorun" / "daily.py"), "rapido"], cwd=t, env=env,
                           capture_output=True, text=True)
        assert "skipped" in r.stdout and r.returncode == 0
        print(f"  datos {t_datos:.1f} s, rapido {t_rapido:.1f} s, {len(man)} files in the manifest")


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                t0 = time.time()
                fn()
                print(f"ok   {name} ({time.time() - t0:.1f} s)")
            except Exception as e:
                fails += 1
                import traceback
                traceback.print_exc()
                print(f"FAIL {name}: {e}")
    sys.exit(1 if fails else 0)
