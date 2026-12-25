"""Module 3 · Sentinel-1 radar over the Cushing, Oklahoma tank farm (35.98, -96.76).

  * Finds new Sentinel-1 GRD passes in the free Copernicus Data Space catalogue (no account needed for the search).
  * Downloads the VV backscatter clip of the tank farm with openeo (Copernicus Data Space; needs a free account,
    created by you: run `python 03_satellite_sar.py --login` once, it prints a link and a code; afterwards the saved
    refresh token is used in the background).
  * With opencv: backscatter in dB, Otsu threshold, shadow_index = % of dark pixels in the clip. Floating roofs sink
    as tanks empty, so the roof sits deeper inside the wall and the radar shadow grows: a higher index = emptier
    tanks. Radar is a proxy (the classic method uses optical shadows); the series is saved and judged forward.

Run alone: python 03_satellite_sar.py [--login] [--days N]. Not investment advice."""
import datetime as dt
import sys
import tempfile
from pathlib import Path

import numpy as np
import requests

from oq_common import DATA, connect, journal, log, now_utc, run, update_state

IMG = DATA / "sar"   # quicklooks for the terminal: <date>.jpg (radar) and <date>_m.jpg (dark pixels in amber)

L = log("03_satellite_sar")
CUSHING = (35.98, -96.76)
BBOX = {"west": -96.80, "south": 35.94, "east": -96.72, "north": 36.02}
OPENEO_URL = "openeo.dataspace.copernicus.eu"
CATALOG = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"


def new_passes(days=30):
    """Sentinel-1 GRD acquisitions over Cushing in the last `days`, from the public OData catalogue."""
    start = (now_utc() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    flt = (f"Collection/Name eq 'SENTINEL-1' and contains(Name,'GRD') and ContentDate/Start gt {start} and "
           f"OData.CSC.Intersects(area=geography'SRID=4326;POINT({CUSHING[1]} {CUSHING[0]})')")
    r = requests.get(CATALOG, params={"$filter": flt, "$orderby": "ContentDate/Start asc", "$top": 100}, timeout=60)
    r.raise_for_status()
    out = {}
    for p in r.json().get("value", []):
        d = p["ContentDate"]["Start"][:10]
        out.setdefault(d, p["Name"])
    return out


def _say(msg):
    """Device-flow messages, one per line (the terminal's SIGN IN button relays them); progress bars dropped."""
    m = str(msg).strip()
    if m and ("Visit" in m or "uthoriz" in m.split("]")[-1][:30] or "http" in m):
        print(m.split("] ")[-1] if "]" in m[:60] else m, flush=True)


def openeo_conn(interactive=False):
    import openeo
    c = openeo.connect(OPENEO_URL)
    if interactive:
        c.authenticate_oidc(display=_say)     # device flow: a URL with the code, then a stored refresh token
    else:
        c.authenticate_oidc_refresh_token()   # background runs: only the saved token, never a prompt
    return c


def download_clip(conn, day, out):
    d1 = (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
    cube = conn.load_collection("SENTINEL1_GRD", spatial_extent=BBOX, temporal_extent=[day, d1], bands=["VV"])
    cube = cube.sar_backscatter(coefficient="sigma0-ellipsoid").reduce_dimension(dimension="t", reducer="mean")
    cube.download(str(out), format="GTiff")


def quicklook(img8, dark, day):
    """Two small JPEGs per scene: the radar clip (grey) and the same with the dark (shadow) pixels in amber."""
    import cv2
    IMG.mkdir(parents=True, exist_ok=True)
    h, w = img8.shape
    k = 520 / max(h, w)
    g = cv2.resize(img8, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA)
    m = cv2.resize(dark.astype(np.uint8), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
    q = [cv2.IMWRITE_JPEG_QUALITY, 82]
    cv2.imwrite(str(IMG / f"{day}.jpg"), g, q)
    col = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR)
    col[m] = (0.45 * col[m] + 0.55 * np.array([0, 160, 255])).astype(np.uint8)   # BGR amber
    cv2.imwrite(str(IMG / f"{day}_m.jpg"), col, q)


def shadow_index(tif, day=None):
    import cv2
    img = cv2.imread(str(tif), cv2.IMREAD_UNCHANGED | cv2.IMREAD_ANYDEPTH)
    if img is None:
        raise ValueError("could not read the clip")
    img = img.astype("float64")
    ok = np.isfinite(img) & (img > 0)
    db = np.full(img.shape, np.nan)
    db[ok] = 10 * np.log10(img[ok])
    v = db[ok]
    lo, hi = np.percentile(v, 1), np.percentile(v, 99)
    img8 = np.zeros(img.shape, np.uint8)
    img8[ok] = np.clip((db[ok] - lo) / max(hi - lo, 1e-6) * 255, 0, 255).astype(np.uint8)
    img8 = cv2.medianBlur(img8, 3)            # speckle
    thr, _ = cv2.threshold(img8[ok].reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    dark = (img8 <= thr) & ok
    if day:
        quicklook(img8, dark, day)
    return float(dark.sum() / ok.sum() * 100), int(ok.sum()), float(lo + thr / 255 * (hi - lo))


def run_sar(con, days=30, interactive=False):
    try:
        passes = new_passes(days)
    except Exception as e:
        update_state(sar={"status": f"catalogue unreachable: {e}"[:200]})
        return 0
    have = {str(r[0]) for r in run(con, "select date from sar_cushing") if (IMG / f"{r[0]}.jpg").exists()}  # re-fetch scenes without a picture
    todo = {d: n for d, n in passes.items() if d not in have}
    if not todo:
        update_state(sar={"status": "up to date", "hint": None, "error": None,
                          "scenes": [[str(d), float(v)] for d, v in run(con, "select date, shadow_index from sar_cushing order by date desc limit 30")], "passes_30d": len(passes), "checked": now_utc().isoformat(timespec="seconds")})
        return 0
    try:
        conn = openeo_conn(interactive)
    except Exception as e:
        update_state(sar={"status": "needs login", "hint": "Run python 03_satellite_sar.py --login once (free Copernicus Data Space account)",
                          "error": str(e)[:200], "pending_passes": len(todo)})
        return 0
    n = 0
    with tempfile.TemporaryDirectory() as tmp:
        for day, name in sorted(todo.items()):
            f = Path(tmp) / f"s1_{day}.tif"
            try:
                download_clip(conn, day, f)
                si, npx, thr = shadow_index(f, day)
            except Exception as e:
                L.warning("SAR %s: %s", day, e)
                continue
            run(con, "insert or replace into sar_cushing values (?,?,?,?,?)", [day, si, name, npx, thr])
            n += 1
            L.info("SAR %s shadow_index %.2f %%", day, si)
            journal("sar", f"Sentinel-1 pass {day} over Cushing: {si:.1f} % of the clip dark (radar shadow). Higher = emptier floating-roof tanks.", day=day, si=si)
    last = run(con, "select date, shadow_index from sar_cushing order by date desc limit 1")
    scenes = [[str(d), float(v)] for d, v in run(con, "select date, shadow_index from sar_cushing order by date desc limit 30")]
    update_state(sar={"status": "ok", "hint": None, "error": None, "added": n, "last": str(last[0][0]) if last else None,
                      "last_index": last[0][1] if last else None, "scenes": scenes, "checked": now_utc().isoformat(timespec="seconds")})
    return n


def login():
    """Sign in once (no database: run_paper.py holds it). Leaves a flag so the pipeline fetches scenes right away."""
    try:
        openeo_conn(interactive=True)
    except Exception as e:
        print(f"LOGIN FAILED: {e}", flush=True)
        return 1
    (DATA / ".sar_now").write_text(now_utc().isoformat(), encoding="utf-8")
    print("LOGIN OK: the refresh token is saved on this PC. Scenes will be fetched within a minute.", flush=True)
    return 0


if __name__ == "__main__":
    if "--login" in sys.argv:
        sys.exit(login())
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 90
    print(run_sar(connect(), days=days), "new scenes")
