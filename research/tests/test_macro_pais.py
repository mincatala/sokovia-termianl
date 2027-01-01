"""Macro by country (sokoresearch/macro_pais.py): point in time, sigma from the past only, last print = ecal.

Run: python -m pytest research/tests/test_macro_pais.py  (or python research/tests/test_macro_pais.py)
Uses the real sample of the PC engine in SOKO_SAMPLE_ENG (default /home/user/sample/eng) when it exists."""
import gzip
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokoresearch import macro_pais as mp  # noqa: E402

SAMPLE = Path(os.environ.get("SOKO_SAMPLE_ENG", "/home/user/sample/eng"))
_ENG = None


def _eng():
    """A private copy of the sample engine folder, built once (without the HF history unless SOKO_FFHIST is set)."""
    global _ENG
    if _ENG is None:
        if not (SAMPLE / "db" / "raw" / "ecal").exists():
            return None
        d = Path(tempfile.mkdtemp(prefix="macro_pais_"))
        for p in SAMPLE.iterdir():
            if p.name == "db":
                shutil.copytree(p / "raw", d / "db" / "raw")
            elif p.is_file():
                shutil.copy2(p, d / p.name)
        _ENG = (d, mp.build(d, hasta="2027-01-01"))
    return _ENG


def _skip():
    print("  (no sample engine: skipped)")


def _raw_ecal(eng):
    out = []
    for f in sorted((eng / "db" / "raw" / "ecal").glob("*.ndjson.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            out += [json.loads(line) for line in fh if line.strip()]
    return out


# ---------------------------------------------------------------- units
def test_ff_numbers():
    assert mp.ff_num("0.3%") == (0.3, "%")
    assert mp.ff_num("167K") == (167.0, "K")
    assert mp.ff_num("-145.7B") == (-145.7, "B")
    assert mp.ff_num("<0.10%") == (0.1, "%")
    assert mp.ff_num("1,234.5M") == (1234.5, "M")
    assert mp.ff_num("") is None and mp.ff_num(None) is None
    assert mp.en_unidad("1.2M", "K") == 1200.0
    assert mp.en_unidad("188K", "K") == 188.0
    assert mp.en_unidad("0.2%", "%") == 0.2
    assert np.isnan(mp.en_unidad("0.2%", "K"))


def test_dictionary():
    D = mp.load_dicc()
    assert len(D) > 300 and not D.ind_id.duplicated().any()
    assert not D.duplicated(["ff_moneda", "ff_titulo"]).any()
    assert set(D.ff_moneda) >= {"USD", "EUR", "GBP", "JPY", "CAD", "AUD", "NZD", "CHF", "CNY"}
    assert set(D.grupo) <= {"inflacion", "crecimiento", "empleo", "politica", "confianza", "vivienda", "comercio", "otro"}
    r = D.set_index("ind_id")
    assert r.loc["US_UNEMPLOYMENT_RATE", "dir"] == -1 and r.loc["US_NON_FARM_EMPLOYMENT_CHANGE", "unidad"] == "K"
    assert r.loc["DE_PRELIM_CPI_MM", "pais"] == "DE" and r.loc["EA_CPI_FLASH_ESTIMATE_YY", "pais"] == "EA"
    # every US/EA rule of the terminal (FFM / FFM_EA) has a row that points to its engine series
    assert set(D.serie_motor) >= {i for _, _, i, _ in mp.FFM_MOTOR}


# ---------------------------------------------------------------- history importer
def test_import_ff_hist_times():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "ff.csv"
        p.write_text("DateTime,Currency,Impact,Event,Actual,Forecast,Previous,Detail\n"
                     "2007-01-05T17:00:00+03:30,USD,High Impact Expected,Non-Farm Employment Change,167K,115K,132K,x\n"
                     "2025-02-07T00:00:00+03:30,USD,High Impact Expected,Unemployment Rate,4.0%,4.1%,4.1%,x\n"
                     "2025-02-07T00:00:00+03:30,XXX,High Impact Expected,Whatever,1,1,1,x\n")
        H = mp.import_ff_hist(p)
    assert len(H) == 2
    a, b = H.iloc[0], H.iloc[1]
    assert a.fecha_pub == pd.Timestamp("2007-01-05 13:30", tz="UTC") and a.hora_desconocida == 0
    assert a.tk_actual == a.fecha_pub and a.tk_consenso < a.tk_actual and a.tk_aprox == 1
    # time lost by the scraper: local date kept, known only the next morning
    assert b.hora_desconocida == 1 and b.fecha_pub == pd.Timestamp("2025-02-07", tz="UTC")
    assert b.tk_actual == pd.Timestamp("2025-02-08 06:00", tz="UTC") and b.tk_consenso < b.tk_actual


# ---------------------------------------------------------------- sigma and index use the past only
def _synthetic(n=150, seed=1):
    rng = np.random.default_rng(seed)
    t = pd.date_range("2015-01-05 13:30", periods=n, freq="7D", tz="UTC")
    s = rng.normal(0, 10, n)
    return pd.DataFrame({"evento_id": [f"X|{i}" for i in range(n)], "pais": "US", "ind_id": "X", "titulo": "X",
                         "grupo": "empleo", "dir": -1, "impacto": "High", "unidad": "K", "fecha_pub": t,
                         "consenso": 200.0, "consenso_ultimo": 200.0, "actual": 200.0 + s, "tk_actual": t,
                         "tk_consenso": t - pd.Timedelta(days=1), "tk_consenso_ultimo": t - pd.Timedelta(days=1),
                         "fuente": "ff_live", "tk_aprox": 0})


def test_sigma_uses_only_earlier_surprises():
    C = _synthetic()
    S = mp.sorpresas(C)
    s = S.sorpresa.values
    for i in (0, 11, 12, 13, 59, 60, 61, 149):
        prev = s[:i][-60:]
        assert S.n_hist.iloc[i] == len(prev)
        if len(prev) < 12:
            assert np.isnan(S.sigma_ref.iloc[i]) and S.sigma_ok.iloc[i] == 0
        else:
            assert abs(S.sigma_ref.iloc[i] - np.sqrt(np.mean(prev ** 2))) < 1e-9
    # change the future: nothing before it moves
    C2 = C.copy()
    C2.loc[100:, "actual"] = C2.loc[100:, "actual"] * 7 + 1000
    S2 = mp.sorpresas(C2)
    cols = ["sorpresa", "sigma_ref", "z", "z_dir", "sesgo_hist"]
    pd.testing.assert_frame_equal(S.loc[:99, cols], S2.loc[:99, cols])
    assert (S.z_dir.dropna() == -S.z_clip.dropna()).all()       # dir = -1


def test_index_is_point_in_time():
    C = _synthetic()
    S = mp.sorpresas(C)
    I = mp.indice(S, hasta="2018-01-01")
    C2 = C.copy()
    C2.loc[120:, "actual"] = 0.0                               # future prints change ...
    I2 = mp.indice(mp.sorpresas(C2), hasta="2018-01-01")
    cut = pd.Timestamp(C.tk_actual.iloc[120]).normalize().date().isoformat()
    a = I[I.fecha < cut].reset_index(drop=True)
    b = I2[I2.fecha < cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)                        # ... the index before them does not
    assert set(I.grupo) == {"empleo", "total"}
    # value at day D only counts events known before 24:00 of D
    d = I.iloc[40]
    known = S[(S.tk < pd.Timestamp(d.fecha, tz="UTC") + pd.Timedelta(days=1)) & (S.sigma_ok == 1)]
    assert d.n_eventos == len(known[known.tk >= pd.Timestamp(d.fecha, tz="UTC") + pd.Timedelta(days=1 - mp.WINDOW)])


# ---------------------------------------------------------------- the real sample
def test_build_contract_and_files():
    E = _eng()
    if E is None:
        return _skip()
    eng, out = E
    need = {"nombre", "pais", "clase", "carpeta", "fuente", "freq", "desc", "parquet"}
    assert out and all(need <= set(e) for e in out)
    for e in out:
        assert Path(e["parquet"]).exists() and e["carpeta"].endswith(".csv")
        assert e["carpeta"].startswith(("3 Macro por pais/", "4 Forecasts y sorpresas/"))
        if e["pais"]:
            assert e["carpeta"].startswith(f"3 Macro por pais/{e['pais']}/")
            assert (pd.read_parquet(e["parquet"]).pais == e["pais"]).all()
    names = {e["nombre"] for e in out}
    assert {"mp_calendario", "mp_sorpresas", "mp_indice_sorpresas", "mp_forecasts"} <= names
    assert {"mp_calendario_US", "mp_series_oficiales_US", "mp_vintages_EA", "mp_banco_central_JP"} <= names


def test_calendar_point_in_time():
    E = _eng()
    if E is None:
        return _skip()
    eng, _ = E
    C = pd.read_parquet(eng / "db" / "tablas" / "macro_pais" / "_global" / "calendario.parquet")
    both = C[C.tk_consenso.notna() & C.tk_actual.notna()]
    assert (both.tk_consenso < both.tk_actual).all()
    assert (both.tk_consenso_ultimo < both.tk_actual).all()
    assert (both.tk_consenso <= both.tk_consenso_ultimo).all()
    assert not C.evento_id.duplicated().any()
    S = pd.read_parquet(eng / "db" / "tablas" / "macro_pais" / "_global" / "sorpresas.parquet")
    assert (S.tk_consenso < S.tk).all()
    F = pd.read_parquet(eng / "db" / "tablas" / "macro_pais" / "_global" / "forecasts.parquet")
    fz = F[F.fuente == "sokovia_congelado"]
    assert (fz.tk < fz.fecha_pub).all()                          # frozen before the release


def test_consensus_matches_every_capture():
    """Re-derive from the raw captures: the last consensus seen before the actual (or the latest one) = table."""
    E = _eng()
    if E is None:
        return _skip()
    eng, _ = E
    C = pd.read_parquet(eng / "db" / "tablas" / "macro_pais" / "_global" / "calendario.parquet")
    L = C[C.fuente == "ff_live"].set_index(["moneda", "titulo", "fecha_pub"])
    last = {}
    for rec in _raw_ecal(eng):
        tk = pd.Timestamp(rec["tk"], unit="ms", tz="UTC")
        for it in rec["items"]:
            k = (it["c"], it["t"], pd.Timestamp(it["d"]).tz_convert("UTC"))
            if k in L.index and it["f"]:
                ta = L.loc[k, "tk_actual"]
                if pd.isna(ta) or tk < ta:
                    last[k] = it["f"]
    assert last
    for k, f in last.items():
        assert L.loc[k, "consenso_ultimo"] == mp.en_unidad(f, L.loc[k, "unidad"])


def test_last_print_matches_ecal():
    """The last release with a print in the sample: consensus = ForexFactory's last forecast in ecal before it,
    actual = the engine's new observation (and fclog's first print when it has one), surprise = actual - consensus."""
    E = _eng()
    if E is None:
        return _skip()
    eng, _ = E
    S = pd.read_parquet(eng / "db" / "tablas" / "macro_pais" / "_global" / "sorpresas.parquet")
    C = pd.read_parquet(eng / "db" / "tablas" / "macro_pais" / "_global" / "calendario.parquet")
    live = S[S.fuente == "ff_live"]
    if live.empty:
        return _skip()
    x = live.sort_values("tk").iloc[-1]
    ev = C.set_index("evento_id").loc[x.evento_id]
    f_last = None
    for rec in _raw_ecal(eng):
        if pd.Timestamp(rec["tk"], unit="ms", tz="UTC") >= x.tk:
            break
        for it in rec["items"]:
            if it["c"] == ev.moneda and it["t"] == ev.titulo and pd.Timestamp(it["d"]).tz_convert("UTC") == ev.fecha_pub and it["f"]:
                f_last = it["f"]
    assert f_last is not None and mp.en_unidad(f_last, ev.unidad) == x.consenso
    assert abs(x.sorpresa - (x.actual - x.consenso)) < 1e-9
    fl = json.loads((eng / "fclog.json").read_text())["e"]
    for e in fl.values():
        if mp.MOD_IND.get(e["k"]) == x.ind_id and pd.Timestamp(e["rel"]).tz_convert("UTC") == x.fecha_pub:
            assert mp.en_unidad(e["cons"], x.unidad) == x.consenso
            if e.get("ar") is not None:
                assert abs(float(e["ar"]) - x.actual) < 1e-6


def test_rebuild_is_identical():
    E = _eng()
    if E is None:
        return _skip()
    eng, out = E
    h1 = {e["nombre"]: int(pd.util.hash_pandas_object(pd.read_parquet(e["parquet"]), index=False).sum()) for e in out}
    out2 = mp.build(eng, hasta="2027-01-01")
    h2 = {e["nombre"]: int(pd.util.hash_pandas_object(pd.read_parquet(e["parquet"]), index=False).sum()) for e in out2}
    assert h1 == h2


if __name__ == "__main__":
    fails = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", k)
            except Exception as ex:  # noqa: BLE001
                fails += 1
                print("FAIL", k, type(ex).__name__, ex)
    sys.exit(1 if fails else 0)
