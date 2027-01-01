"""tablas.py: same content on every run, incremental == full rebuild, no duplicate keys, tk never null or in the future.

    python research/tests/test_tablas.py [engine folder with db/raw]

Without a folder it uses $SOKO_TEST_ENG, then ~/sample/eng, then a small synthetic raw written here. The engine folder
is never written: everything runs on a copy in a temporary folder."""
import gzip
import hashlib
import json
import re
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokoresearch import tablas  # noqa: E402

_TK = re.compile(r'^\{"tk":(\d+)')  # the engine writes tk first
T0 = 1798761600000  # 2027-01-01 00:00 UTC


def _synthetic(raw):
    """a few records of the main shapes, with one change and one revision."""
    def put(t, day, recs):
        (raw / t).mkdir(parents=True, exist_ok=True)
        with gzip.open(raw / t / f"{day}.ndjson.gz", "at", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r) for r in recs) + "\n")
    mk = lambda tk, last: {"tk": tk, "at": tk, "d": {"SPY": [["2026-12-30", 600.0], ["2026-12-31", last]], "EURUSD=X": [["2026-12-31", 1.05]]}}
    put("mkt", "2026-12-31", [mk(T0 - 7200000, 601.0)])
    put("mkt", "2027-01-01", [mk(T0 + 3600000, 601.0), mk(T0 + 7200000, 602.5)])
    put("yq", "2027-01-01", [{"tk": T0 + i * 900000, "at": 0, "q": {"^TNX": {"px": 5.1 + i / 100, "pc": 5.0, "t": T0, "sp": []}}} for i in range(3)])
    put("poly", "2027-01-01", [{"tk": T0 + i * 900000, "items": [{"id": "1", "q": "Q?", "p": 0.5 + (i > 1) / 10, "vol": 10, "liq": 1}]} for i in range(3)])
    put("ctx", "2027-01-01", [{"tk": T0 + i * 300000, "k": "Bitcoin", "mark": 50000 + i, "funding": 1e-5, "oi": 1, "vol": 1, "prev": 1} for i in range(4)])
    put("hluniv", "2027-01-01", [{"tk": T0 + i * 3600000, "list": [["BTC", "", 1, 2, 3, 4, 5], ["xyz:CL", "xyz", 70, 1, 1, 0, 1]]} for i in range(2)])


def _engine():
    arg = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SOKO_TEST_ENG")
    for c in (arg, Path.home() / "sample" / "eng"):
        if c and (Path(c) / "db" / "raw").is_dir():
            return Path(c)
    return None


def _tk(line):
    m = _TK.match(line)
    if m:
        return int(m.group(1))
    try:
        return json.loads(line)["tk"]
    except (ValueError, KeyError, TypeError):
        return None


def _copy_raw(src_raw, dst_raw, cut=None):
    """copy raw; with cut, keep only records with tk <= cut (what the PC had at that moment)."""
    for tdir in sorted(p for p in src_raw.iterdir() if p.is_dir()):
        for f in sorted(tdir.glob("*.ndjson.gz")):
            if cut is None:
                (dst_raw / tdir.name).mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst_raw / tdir.name / f.name)
                continue
            keep = []
            with gzip.open(f, "rt", encoding="utf-8") as g:
                for line in g:
                    tk = _tk(line)
                    if tk is not None and tk <= cut:
                        keep.append(line.rstrip("\n"))
            if keep:
                (dst_raw / tdir.name).mkdir(parents=True, exist_ok=True)
                with gzip.open(dst_raw / tdir.name / f.name, "wt", encoding="utf-8") as g:
                    g.write("\n".join(keep) + "\n")


def _hashes(eng):
    out = {}
    for f in sorted((eng / "db" / "tablas").rglob("*.parquet")):
        df = pd.read_parquet(f)
        h = hashlib.sha256(repr([(c, str(t)) for c, t in df.dtypes.items()]).encode())
        h.update(pd.util.hash_pandas_object(df, index=False).values.tobytes())
        out[str(f.relative_to(eng / "db" / "tablas"))] = h.hexdigest()
    return out


def _tks(raw):
    tks = []
    for f in raw.rglob("*.ndjson.gz"):
        with gzip.open(f, "rt", encoding="utf-8") as g:
            for line in g:
                tk = _tk(line)
                if tk is not None:
                    tks.append(tk)
    return sorted(tks)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="tablas_test_"))
    try:
        src = _engine()
        full = tmp / "full"
        if src:
            _copy_raw(src / "db" / "raw", full / "db" / "raw")
            print(f"raw: {src / 'db' / 'raw'}")
        else:
            _synthetic(full / "db" / "raw")
            print("raw: synthetic")

        # 1 · two runs give the same content (the second finds nothing new)
        t = time.time()
        e1 = tablas.build(full)
        t1 = time.time() - t
        h1 = _hashes(full)
        t = time.time()
        e2 = tablas.build(full)
        t2 = time.time() - t
        assert _hashes(full) == h1, "second run changed the content"
        assert [e["nombre"] for e in e1] == [e["nombre"] for e in e2]
        # and a forced rebuild too
        tablas.build(full, full=True)
        assert _hashes(full) == h1, "--full rebuild changed the content"
        print(f"1 · same hash over 3 runs ({len(h1)} Parquet files; first {t1:.1f} s, no-change rerun {t2:.1f} s)")

        # 2 · incremental (half the records, then the rest) == full rebuild
        inc = tmp / "inc"
        tks = _tks(full / "db" / "raw")
        cut = tks[len(tks) // 2]
        _copy_raw(full / "db" / "raw", inc / "db" / "raw", cut)
        tablas.build(inc)
        shutil.rmtree(inc / "db" / "raw")
        _copy_raw(full / "db" / "raw", inc / "db" / "raw")
        tablas.build(inc)
        hi = _hashes(inc)
        diff = [k for k in h1 if hi.get(k) != h1[k]]
        assert not diff and set(hi) == set(h1), f"incremental differs from full: {diff[:5]}"
        print(f"2 · incremental after a cut at tk {cut} == full rebuild")

        # 3 · keys unique, change log without repeated values, tk present and not in the future
        now = pd.Timestamp.now(tz="UTC") + pd.Timedelta(minutes=1)
        for spec in tablas.TABLES:
            f = full / "db" / "tablas" / f"{spec.nombre}.parquet"
            if not f.exists():
                continue
            df = pd.read_parquet(f)
            key = [c for c, _ in spec.cols[: spec.nkey]]
            vals = [c for c, _ in spec.cols[spec.nkey:]]
            assert df["tk"].notna().all(), f"{spec.nombre}: null tk"
            assert (df["tk"] <= now).all(), f"{spec.nombre}: tk in the future"
            assert (df["tk"] >= pd.Timestamp("2020-01-01", tz="UTC")).all(), f"{spec.nombre}: tk before 2020"
            dup = df.duplicated(["tk"] + key).sum()
            assert dup == 0, f"{spec.nombre}: {dup} duplicated (tk, key)"
            if spec.modo == "todo":
                continue
            if len(df) and vals:
                g = df.sort_values("tk", kind="stable").groupby(key, dropna=False)[vals]
                same = (g.shift().fillna("∅").astype(str) == df[vals].fillna("∅").astype(str)).all(axis=1)
                first = df.sort_values("tk", kind="stable").groupby(key, dropna=False).cumcount() == 0
                rep = int((same & ~first).sum())
                assert rep == 0, f"{spec.nombre}: {rep} rows repeat the previous value of their key"
        for e in e1:
            assert Path(e["parquet"]).exists(), e["nombre"]
            assert e["carpeta"].endswith(".csv") and "\\" not in e["carpeta"], e["carpeta"]
            for k in ("nombre", "pais", "clase", "carpeta", "fuente", "freq", "desc", "parquet"):
                assert k in e, (e["nombre"], k)
        names = [e["nombre"] for e in e1]
        assert len(names) == len(set(names)), "duplicated entry names"
        paths = [e["carpeta"] for e in e1]
        assert len(paths) == len(set(paths)), "two tables share a CSV path"
        print(f"3 · {len(e1)} entries: keys unique, no repeated values, tk valid")
        print("OK")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
