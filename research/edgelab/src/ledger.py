"""Append-only JSONL ledger of every run, failed or not, with a SHA-256 hash chain.

Each line: run id, time, config digest and full config, data hash, code hash, metrics, gate verdict, previous hash,
own hash. Nothing is ever rewritten: the number of trials per family (for the Deflated Sharpe Ratio) is counted
from here, so a hypothesis cannot be re-run until it passes without the ledger knowing."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Iterator

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "ledger" / "runs.jsonl"


def data_hash(df: pd.DataFrame) -> str:
    """Hash of the exact rows used (values + index), so a silent data change shows up as a new hash."""
    h = hashlib.sha256()
    h.update(pd.util.hash_pandas_object(df, index=True).values.tobytes())
    return h.hexdigest()[:16]


def code_hash() -> str:
    h = hashlib.sha256()
    for p in sorted((ROOT / "src").rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def _clean(o: Any) -> Any:
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def _line_hash(rec: dict[str, Any]) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def read(path: Path = DEFAULT) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def verify(path: Path = DEFAULT) -> tuple[bool, int]:
    """(chain intact, number of lines). A broken chain means someone edited the ledger."""
    prev = "0" * 64
    rows = read(path)
    for i, r in enumerate(rows):
        if r.get("prev") != prev or _line_hash(r) != r.get("hash"):
            return False, i
        prev = r["hash"]
    return True, len(rows)


def append(rec: dict[str, Any], path: Path = DEFAULT) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = read(path)
    rec = _clean({**rec, "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "code": code_hash()})
    rec["id"] = rec.get("id") or f"R{len(rows) + 1:05d}"
    rec["prev"] = rows[-1]["hash"] if rows else "0" * 64
    rec["hash"] = _line_hash(rec)
    with path.open("a") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec


def trials(family: str, path: Path = DEFAULT) -> list[dict[str, Any]]:
    """Every scored run of a family (all models and variants count as trials)."""
    return [r for r in read(path) if r.get("family") == family and r.get("kind") == "trial"]


def iter_family_sharpes(family: str, path: Path = DEFAULT) -> Iterator[float]:
    for r in trials(family, path):
        s = (r.get("metrics") or {}).get("sharpe")
        if s is not None:
            yield float(s)
