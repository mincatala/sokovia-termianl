"""Download for the winning-wallets study: Polymarket leaderboard (PnL, several categories and windows), then for each
wallet its resolved positions (closed, redeemable won and lost; most recent first, capped) and its last week of trades (all fills and taker-only, to get
the maker share). Public on-chain data from data-api v2; written to SOKO_DB/hist, never to the repository.
Usage: python research/checks/pm_wallets_download.py OUTDIR [max_wallets] [max_positions]"""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

OUT = sys.argv[1]
MAXW = int(sys.argv[2]) if len(sys.argv) > 2 else 400
MAXP = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
API = "https://data-api.polymarket.com/v2"
CATS = ["overall", "politics", "sports", "crypto", "culture", "economics", "finance", "tech", "weather", "esports"]


def get(url):
    for k in range(6):
        r = subprocess.run(["curl", "-s", "--compressed", "-m", "60", "-w", "\n%{http_code}", url], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition("\n")
        if code == "200":
            try:
                return json.loads(body)
            except ValueError:
                pass
        time.sleep(2 * (k + 1) if code != "429" else 10 * (k + 1))
    return None


def pages(url, cap):
    out, cur = [], None
    while len(out) < cap:
        d = get(url + (f"&cursor={cur}" if cur else ""))
        if not d or not d.get("data"):
            break
        out += d["data"]
        cur = (d.get("pagination") or {}).get("next_cursor")
        if not cur or not (d.get("pagination") or {}).get("has_more"):
            break
    return out[:cap]


lb = []
for per in ("all", "month"):
    for c in CATS:
        for i, r in enumerate(pages(f"{API}/leaderboard?time_period={per}&category={c}&sort_by=PNL&limit=100", 100)):
            lb.append({"period": per, "cat": c, "rank": r.get("rank", i + 1), "wallet": r["user_id"], "pnl": r.get("pnl"), "volume": r.get("volume")})
LB = pd.DataFrame(lb)
LB.to_parquet(f"{OUT}/pm_lb.parquet")
# wallets: best rank anywhere first
W = LB.sort_values("rank").drop_duplicates("wallet").head(MAXW).wallet.tolist()
print("leaderboard rows", len(LB), "unique wallets", LB.wallet.nunique(), "studied", len(W), flush=True)

KEEP = ["status", "condition_id", "avg_price", "total_size", "total_cost_usdc", "entry_fees_usdc", "realized_pnl", "total_pnl", "outcome",
        "outcome_index", "negative_risk", "title", "slug", "event_slug", "end_date", "first_entry_at", "last_event_at", "current_price"]


def one(w):
    pos = []
    for st in ("CLOSED", "REDEEMABLE", "REDEEMABLE_LOST"):     # losers often never redeem: CLOSED alone is biased to wins
        for p in pages(f"{API}/positions?user={w}&status={st}&limit=500&sort_by=TIMESTAMP&sort_direction=DESC", MAXP):
            p["status"] = st
            pos.append(p)
    now = int(time.time())
    allf = pages(f"{API}/trades?user={w}&taker_only=false&start={now - 7 * 86400}&limit=500", 20000)
    tak = pages(f"{API}/trades?user={w}&taker_only=true&start={now - 7 * 86400}&limit=500", 20000)
    stats = get(f"{API}/user-stats?user={w}") or {}
    P = pd.DataFrame([{k: p.get(k) for k in KEEP} for p in pos])
    P["wallet"] = w
    tx_t = {t["transaction_hash"] + str(t["size"]) for t in tak}
    T = pd.DataFrame([{"t": t["timestamp"], "side": t["side"], "price": t["price"], "size": t["size"], "slug": t.get("slug"),
                       "cond": t.get("condition_id"), "taker": (t["transaction_hash"] + str(t["size"])) in tx_t} for t in allf])
    T["wallet"] = w
    return P, T, {"wallet": w, "n_pos": len(pos), "n_fills_7d": len(allf), "n_taker_7d": len(tak), **{k: v for k, v in stats.items() if not isinstance(v, (dict, list))}}


Ps, Ts, Ss = [], [], []
with ThreadPoolExecutor(6) as ex:
    for k, (P, T, S) in enumerate(ex.map(one, W)):
        Ps.append(P), Ts.append(T), Ss.append(S)
        if k % 25 == 0:
            print(f"  {k}/{len(W)}", flush=True)
pd.concat(Ps, ignore_index=True).to_parquet(f"{OUT}/pm_wallet_pos.parquet")
pd.concat(Ts, ignore_index=True).to_parquet(f"{OUT}/pm_wallet_trades7d.parquet")
pd.DataFrame(Ss).to_parquet(f"{OUT}/pm_wallet_stats.parquet")
print("done")
