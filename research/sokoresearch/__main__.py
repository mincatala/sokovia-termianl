"""python -m sokoresearch <command>

  compact                 raw NDJSON from the engine → Parquet
  backfill <name|all>     one-off history downloads (see backfill.SOURCES)
  fcpit [out.json]        TRIANGLE scored on first prints (ALFRED) vs a simple rule and the consensus (ForexFactory, Polymarket) → fcpit.json
  explore                 stage 1: scan every feature x target x horizon for relationships (findings/_explore_scan.md)
  test <hypothesis id>    run a registered hypothesis through the gate
  status                  every hypothesis, its last result and the family FDR
  sql "<query>"           DuckDB over raw_* and hist_* views
  signals freeze|score|show   live register of the signals that passed the gate (signals.py)
  validar <returns.csv> --col C [...]   QuantStats at 5-25 % vol targets + overfitting battery for a model (validar.py)

PC database («Sokovia Datos»; engine folder $SOKO_ENG or ~/.terminal-geomacro, output $SOKO_OUT or ~/Desktop/Sokovia Datos):
  tablas [--full]         raw recordings → long tables db/tablas/*.parquet (tablas.py)
  macropais               calendar, surprises, index, forecasts, official series by country (macro_pais.py)
  tradier [build|auto|plan|capture ...|backfill ...]   Tradier option chains (tradier_cap.py; default build)
  calidad                 gaps, checks per table, key scan → 9 Calidad (calidad.py)
  espejo [OUT]            CSV mirror for Excel + CATALOGO.csv + MANIFEST.csv (espejo.py)
  datos [OUT]             tablas + macropais + tradier build + calidad + espejo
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
    elif cmd == "signals":
        from . import signals; signals.main(rest)
    elif cmd == "validar":
        from . import validar; return validar.main(rest)
    elif cmd in ("tablas", "macropais", "tradier", "calidad", "espejo", "datos"):
        return datos_cmd(cmd, rest)
    elif cmd == "sql":
        from . import store; print(store.connect().execute(" ".join(rest)).df().to_string())
    else:
        print(__doc__); return 2
    return 0


def _eng():
    import os
    from pathlib import Path
    from . import paths
    return Path(os.environ.get("SOKO_ENG") or paths.ENGINE)


def datos_cmd(cmd, rest):
    """the PC database steps; every step is run even if an earlier one failed (exit 1 then)."""
    import traceback
    from pathlib import Path
    from . import espejo, paths
    eng = _eng()
    args = [a for a in rest if not a.startswith("--")]
    if cmd == "tradier" and args and args[0] != "build":
        from . import tradier_cap
        return tradier_cap.main(rest)
    out = Path(args[0]) if cmd in ("espejo", "datos") and args else espejo.salida()
    repo = paths.REPO.parent
    bad = 0
    steps = {"tablas": ["tablas"], "macropais": ["macropais"], "tradier": ["tradier"], "calidad": ["calidad"],
             "espejo": ["espejo"], "datos": ["tablas", "macropais", "tradier", "calidad", "espejo"]}[cmd]
    for s in steps:
        try:
            if s == "tablas":
                from . import tablas
                es = tablas.build(eng, full="--full" in rest)
                espejo.guardar_entradas(eng, es, "tablas")
            elif s == "macropais":
                from . import macro_pais
                es = macro_pais.build(eng)
                espejo.guardar_entradas(eng, es, "macro_pais")
            elif s == "tradier":
                from . import tradier_cap
                es = tradier_cap.build(eng)
                espejo.guardar_entradas(eng, es, "tradier_cap")
            elif s == "calidad":
                from . import calidad
                es = calidad.build(eng, out if out.exists() else None, repo, espejo.entradas_guardadas(eng))
                espejo.guardar_entradas(eng, es, "calidad")
            elif s == "espejo":
                r = espejo.export(eng, out, espejo.entradas_guardadas(eng) + espejo.entradas_cadenas(eng)
                                  + espejo.entradas_hist(eng, out))
                bad += bool(r["fallos"])
                print(json.dumps(r, ensure_ascii=False))
                continue
            for e in es:
                print(f"{e.get('filas', ''):>9}  {e['carpeta']}")
        except Exception:
            bad += 1
            print(f"{s}: FAILED")
            traceback.print_exc()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
