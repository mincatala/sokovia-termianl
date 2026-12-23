"""Raw NDJSON (from the engine) → Parquet, and DuckDB views over everything.

Every row keeps `tk`: the time (UTC ms) the engine knew the value. Research code must join on `tk`,
never on the time the value refers to. Days that are over are compacted once; today is rewritten."""
import datetime as dt
import gzip
import json

import pandas as pd

from . import paths


def _rows(t, rec):
    tk = rec.get("tk")
    if t == "ctx":
        yield {"tk": tk, "k": rec.get("k"), "mark": rec.get("mark"), "funding": rec.get("funding"),
               "oi": rec.get("oi"), "vol": rec.get("vol"), "prev": rec.get("prev")}
    elif t == "hluniv":
        for r in rec.get("list") or []:
            c, d, px, v, p, f, oi = (list(r) + [None] * 7)[:7]
            yield {"tk": tk, "coin": c, "dex": d, "px": px, "vol": v, "prev": p, "funding": f, "oi": oi}
    elif t == "cflow":
        for r in rec.get("liq") or []:
            yield {"tk": tk, "coin": rec.get("coin"), "liq": json.dumps(r)}
    else:
        yield {"tk": tk, "j": json.dumps({k: v for k, v in rec.items() if k != "tk"}, separators=(",", ":"))}


def read_raw_file(path, t):
    out = []
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.extend(_rows(t, json.loads(line)))
                except json.JSONDecodeError:
                    continue  # a cut line from a crash: skip it, keep the rest
    except (EOFError, OSError):
        pass  # a gzip member cut by a crash: keep what was read before it
    return pd.DataFrame(out)


def compact(verbose=True):
    """Compact every raw day that has no Parquet yet, plus today. Returns the number of files written."""
    paths.ensure()
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    n = 0
    for tdir in sorted(p for p in paths.RAW.iterdir() if p.is_dir()):
        t = tdir.name
        for f in sorted(tdir.glob("*.ndjson.gz")):
            day = f.name[:10]
            dst = paths.PQ / t / f"{day}.parquet"
            if dst.exists() and day != today and dst.stat().st_mtime >= f.stat().st_mtime:
                continue
            df = read_raw_file(f, t)
            if df.empty:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            df.to_parquet(dst, index=False)
            n += 1
            if verbose:
                print(f"{t}/{day}: {len(df)} rows")
    return n


def connect():
    """DuckDB connection with one view per recorded type (raw_<type>) and per backfill (hist_<name>)."""
    import duckdb
    paths.ensure()
    con = duckdb.connect()
    for tdir in sorted(p for p in paths.PQ.iterdir() if p.is_dir()):
        if any(tdir.glob("*.parquet")):
            con.execute(f"CREATE VIEW raw_{tdir.name} AS SELECT * FROM read_parquet('{(tdir / '*.parquet').as_posix()}')")
    for f in sorted(paths.HIST.glob("*.parquet")):
        con.execute(f"CREATE VIEW hist_{f.stem} AS SELECT * FROM read_parquet('{f.as_posix()}')")
    return con
