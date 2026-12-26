"""Download for the Hyperliquid winning-wallets study. Public data only: the leaderboard
(stats-data.hyperliquid.xyz) and, per wallet, `portfolio` (account value and PnL history) and
`userFillsByTime` (most recent fills, the API keeps the last 10,000). Written to OUTDIR, never to the
repository; no addresses are committed.
Usage:
  python research/checks/hl_wallets_download.py portfolio OUTDIR WALLETS.txt
  python research/checks/hl_wallets_download.py fills OUTDIR WALLETS.txt [max_fills]
  python research/checks/hl_wallets_download.py candles OUTDIR COINS.txt [interval] [days]"""
import json, os, subprocess, sys, time, gzip, threading
from concurrent.futures import ThreadPoolExecutor

API = "https://api.hyperliquid.xyz/info"
LOCK = threading.Lock()
STATE = {"next": 0.0}
GAP = float(os.environ.get("HL_GAP", "0.9"))  # seconds between calls (the API allows 1200 weight/min per IP)


def post(body):
    for k in range(8):
        with LOCK:
            w = STATE["next"] - time.time()
            STATE["next"] = max(time.time(), STATE["next"]) + GAP
        if w > 0:
            time.sleep(w)
        r = subprocess.run(["curl", "-s", "-m", "60", "-w", "\n%{http_code}", "-X", "POST", API,
                            "-H", "Content-Type: application/json", "-d", json.dumps(body)],
                           capture_output=True, text=True)
        out, _, code = r.stdout.rpartition("\n")
        if code == "200":
            try:
                return json.loads(out)
            except ValueError:
                pass
        with LOCK:  # back off everyone on a 429
            STATE["next"] = time.time() + (15 * (k + 1) if code == "429" else 2 * (k + 1))
    return None


def save(path, obj):
    with gzip.open(path + ".tmp", "wt") as f:
        json.dump(obj, f)
    os.replace(path + ".tmp", path)


def do_portfolio(out, a):
    p = f"{out}/portfolio/{a}.json.gz"
    if os.path.exists(p):
        return
    d = post({"type": "portfolio", "user": a})
    if d is not None:
        save(p, d)


def do_fills(out, a, cap):
    p = f"{out}/fills/{a}.json.gz"
    if os.path.exists(p):
        return
    # userFillsByTime returns the oldest 2000 fills at or after startTime among the last 10,000 kept: page forward.
    fills, start = [], 0
    while len(fills) < cap:
        d = post({"type": "userFillsByTime", "user": a, "startTime": start, "aggregateByTime": False})
        if not d:
            break
        fills += d
        if len(d) < 2000:
            break
        start = max(f["time"] for f in d)  # same-ms fills are deduplicated below
    seen, uniq = set(), []
    for f in fills:
        k = (f["tid"], f["oid"], f["time"], f["coin"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    save(p, uniq)


def do_candles(out, coin, interval, days):
    p = f"{out}/candles_{interval}/{coin.replace('/', '_')}.json.gz"
    if os.path.exists(p):
        return
    end = int(time.time() * 1000)
    start = end - days * 86400000
    bars = []
    while start < end:
        d = post({"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": start, "endTime": end}})
        if not d:
            break
        bars += d
        if len(d) < 4999:
            break
        start = d[-1]["t"] + 1
    save(p, bars)


if __name__ == "__main__":
    mode, out, lst = sys.argv[1], sys.argv[2], sys.argv[3]
    items = [x.strip() for x in open(lst) if x.strip()]
    sub = {"portfolio": "portfolio", "fills": "fills"}.get(mode, f"candles_{sys.argv[4] if len(sys.argv) > 4 else '1h'}")
    os.makedirs(f"{out}/{sub}", exist_ok=True)
    if mode == "portfolio":
        fn = lambda a: do_portfolio(out, a)
    elif mode == "fills":
        cap = int(sys.argv[4]) if len(sys.argv) > 4 else 10000
        fn = lambda a: do_fills(out, a, cap)
    else:
        iv = sys.argv[4] if len(sys.argv) > 4 else "1h"
        days = int(sys.argv[5]) if len(sys.argv) > 5 else 400
        fn = lambda c: do_candles(out, c, iv, days)
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for i, _ in enumerate(ex.map(fn, items)):
            if i % 100 == 0:
                print(mode, i, len(items), round(time.time() - t0), flush=True)
    print("done", mode, len(items), round(time.time() - t0), flush=True)
