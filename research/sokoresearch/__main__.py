"""python -m sokoresearch <command>

  compact                 raw NDJSON from the engine → Parquet
  backfill <name|all>     one-off history downloads (see backfill.SOURCES)
  fcpit [out.json]        TRIANGLE scored on first prints (ALFRED) vs a simple rule and the consensus (ForexFactory, Polymarket) → fcpit.json
  explore                 stage 1: scan every feature x target x horizon for relationships (findings/_explore_scan.md)
  test <hypothesis id>    run a registered hypothesis through the gate
  status                  every hypothesis, its last result and the family FDR
  sql "<query>"           DuckDB over raw_* and hist_* views
  desk factor|vol|alloc|tear <HID|csv>   Alphalens, ARCH, PyPortfolioOpt/Riskfolio and QuantStats on the lab's data (desk.py)
  signals freeze|score|show   live register of the signals that passed the gate (signals.py)
"""
import json
import sys


def main(argv):
    if not argv:
        print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "compact":
        from . import store; print(store.compact(), "files")
    elif cmd == "backfill":
        from . import backfill; backfill.run(rest)
    elif cmd == "fcpit":
        from . import fcpit, paths
        return fcpit.main(sys.argv[2:] or [str(paths.REPO.parent / "fcpit.json")])
    elif cmd == "fx1":
        from . import fx1; fx1.main(rest)
    elif cmd == "fx2":
        from . import fx2; fx2.main(rest)
    elif cmd == "g10":
        from . import g10; g10.main(rest)
    elif cmd == "explore":
        from . import explore, paths
        R = explore.scan()
        R.to_csv(paths.FINDINGS / "_explore_scan.csv", index=False)
        top = explore.report(R, paths.FINDINGS / "_explore_scan.md")
        print(f"{len(R)} pairs, {int(R.bh_disc.sum())} pass BH on discovery, {len(top)} hold, {int(R.consistent.sum())} consistent")
    elif cmd == "test":
        from . import experiments
        for hid in rest or list(experiments.EXPERIMENTS):
            r = experiments.EXPERIMENTS[hid]()
            print(f"{hid}: {r['status']}  OOS Sharpe {r['oos']['sharpe_ann']:.2f}  DSR {r['dsr']['dsr']:.2f}  PBO {r['pbo'].get('pbo')}  "
                  f"boot p {r['boot_p']:.3f}  " + ("; ".join(r["why"]) or "all checks passed"))
    elif cmd == "status":
        from . import gate
        for r in gate.status(): print(json.dumps(r))
    elif cmd == "desk":
        from . import desk; return desk.main(rest)
    elif cmd == "signals":
        from . import signals; signals.main(rest)
    elif cmd == "sql":
        from . import store; print(store.connect().execute(" ".join(rest)).df().to_string())
    else:
        print(__doc__); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
