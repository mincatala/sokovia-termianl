"""Where the research database lives. Default: the engine's folder on the PC (~/.terminal-geomacro/db).
Override with the SOKO_DB environment variable. The database never goes into the repo (it is public)."""
import os
from pathlib import Path

ENGINE = Path(os.environ.get("SOKO_ENGINE") or os.environ.get("SOKO_ENG") or Path.home() / ".terminal-geomacro")  # collector.mjs folder
DB = Path(os.environ.get("SOKO_DB") or ENGINE / "db")
RAW = DB / "raw"      # written by collector.mjs, append only
PQ = DB / "pq"        # compacted Parquet, one file per type and UTC day
HIST = DB / "hist"    # one-off backfills, one Parquet per dataset
REPO = Path(__file__).resolve().parents[1]
HYP = REPO / "hypotheses"
FINDINGS = REPO / "findings"
TRIALS = REPO / "registry" / "trials.ndjson"


def ensure():
    for p in (RAW, PQ, HIST):
        p.mkdir(parents=True, exist_ok=True)
