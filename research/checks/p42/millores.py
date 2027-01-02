"""P42 (P31 Nasdaq opening + P41 Russell, Pau's «Research_P42»): can the portfolio be improved, and does the
improvement survive the overfitting battery? Every configuration below was written down before any was run;
all of them count as trials. Input: the P42 package folder (returns.csv, RTY.csv). Research only.

    python -I research/checks/p42/millores.py <P42 folder> <out folder> [prior trials]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sokoresearch import stats, validar  # noqa: E402

W0 = .85221508187357
src, out = Path(sys.argv[1]), Path(sys.argv[2])
prior = int(sys.argv[3]) if len(sys.argv) > 3 else 0
out.mkdir(parents=True, exist_ok=True)

r = pd.read_csv(src / "returns.csv", index_col=0, parse_dates=True).sort_index() / 1e4
N, R = r.P31, r.A
c = pd.read_csv(src / "RTY.csv", index_col=0, parse_dates=True).close.dropna()
v = np.log(c).diff().rolling(20).std()
s = pd.DataFrame(dict(close=c, sma=c.rolling(200).mean(), vol=v, med=v.shift().rolling(252).median()))
s = s.reindex(s.index.union(r.index)).ffill().shift().loc[r.index]     # last close known before the open
reg = (1 + 2 * (s.close < s.sma).astype(int) + (s.vol > s.med).astype(int))

def legvol(x, lb):
    sig = x.rolling(lb, min_periods=20).std().shift(1)
    return (x / sig.replace(0, np.nan)).fillna(0) * 1e-3

C = {}
for w in (.5, .6, .7, .75, .8, W0, .9, 1.0):                                  # F1 weights
    C["w%.2f" % w if w != W0 else "base (P31 85 % + P41)"] = w * N + (1 - w) * R
for lb in (60, 120, 250):                                                     # F2 equal risk per leg
    C[f"equal risk per leg {lb}d"] = .5 * legvol(N, lb) + .5 * legvol(R, lb)
base = C["base (P31 85 % + P41)"]
names = {1: "bull calm", 2: "bull volatile", 3: "bear calm", 4: "bear volatile"}
for k in (1, 2, 3, 4):                                                        # F3 regime overlays
    C[f"no Russell in {names[k]}"] = W0 * N + (1 - W0) * R * (reg != k)
    C[f"half Russell in {names[k]}"] = W0 * N + (1 - W0) * R * np.where(reg == k, .5, 1)
    C[f"half portfolio in {names[k]}"] = base * np.where(reg == k, .5, 1)
for lb in (20, 60, 120, 250):                                                 # F4 portfolio vol target
    C[f"vol target 10 % ({lb}d)"] = base * validar.lev_dynamic(base, .10, lb)
for k in ("P39", "B", "A08", "A12", "B60", "B75"):                            # F5 other Russell legs
    C[f"P31 + {k}"] = W0 * N + (1 - W0) * r[k]
M = pd.DataFrame(C).fillna(0.0)
M = M.loc[M.index >= "2020-01-29"]   # first 20 days: no vol history for the F2/F4 rules

tab = pd.DataFrame({k: {"Sharpe": stats.sharpe_ann(x, 252), "anual %": x.mean() * 252 * 100,
                        "vol %": validar.ann_vol(x) * 100,
                        "max DD %": float(((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100)}
                    for k, x in M.items()}).T.sort_values("Sharpe", ascending=False)
tab.to_csv(out / "millores_configs.csv")
best = tab.index[0]

def plac_regime(col, n=300, seed=0):
    """The best overlay against the same regime path circularly shifted (keeps how often each regime occurs)."""
    if col not in M or not any(t in col for t in names.values()):
        return None
    k = [k for k, t in names.items() if t in col][0]
    g = reg.loc[M.index].to_numpy()
    def build(gg):
        if col.startswith("no Russell"):
            return W0 * N.loc[M.index] + (1 - W0) * R.loc[M.index] * (gg != k)
        if col.startswith("half Russell"):
            return W0 * N.loc[M.index] + (1 - W0) * R.loc[M.index] * np.where(gg == k, .5, 1)
        return base.loc[M.index] * np.where(gg == k, .5, 1)
    obs = stats.sharpe(build(g))
    rng = np.random.default_rng(seed)
    hits = sum(stats.sharpe(build(np.roll(g, int(rng.integers(len(g) // 10, len(g) - len(g) // 10))))) >= obs for _ in range(n))
    return (hits + 1) / (n + 1)

pl = plac_regime(best)
if pl is None and best.startswith("vol target"):
    pl = validar.placebo_voltarget(base.loc[M.index], lb=int(best.split("(")[1].rstrip("d)")))
bat = validar.battery(M, best, prior, placebo=pl, baseline="base (P31 85 % + P41)")
bat["best"] = best
bat["base_sharpe"] = stats.sharpe_ann(M["base (P31 85 % + P41)"], 252)
bat["dsr_by_trials"] = {n: stats.deflated_sharpe(M[best], [stats.sharpe(M[c]) for c in M], n)["dsr"]
                        for n in (len(M.columns), 50, 100, 200, 400, 800, 1600)}
bat["dsr_base_by_trials"] = {n: stats.deflated_sharpe(M["base (P31 85 % + P41)"], [stats.sharpe(M[c]) for c in M], n)["dsr"]
                             for n in (7, len(M.columns), 50, 100, 200, 400, 800, 1600)}
(out / "millores_overfit.json").write_text(json.dumps(bat, indent=1, default=str))
M.to_csv(out / "millores_retorns.csv")
print(tab.round(3).to_string())
print(json.dumps(bat, indent=1, default=str))

# one page for Pau: QuantStats by vol target + both batteries + the improvement table
import html as H  # noqa: E402
r7 = r[["mixP39", "mixA", "mixB", "mixA08", "mixA12", "mixB60", "mixB75"]].fillna(0.0)
bench = validar.bench_from(str(src / "RTY.csv") + ":close", r.mixA.index)
dyn, dl = validar.vol_table(r.mixA, bench, how="dynamic")
fix, fl = validar.vol_table(r.mixA, bench, how="fixed")
met = pd.concat([dyn, fix.drop(columns=["As is"])], axis=1)
met.to_csv(out / "metriques_quantstats.csv")
b0 = validar.battery(r7, "mixA", prior, placebo=validar.placebo_voltarget(r.mixA))
dsr_t = "".join(f"<tr><td>{n}</td><td>{validar._fmt(v)}</td><td class={'ok' if v >= .70 else 'ko'}>{'✓' if v >= .70 else '✗'}</td></tr>"
                for n, v in bat["dsr_base_by_trials"].items())
top = tab.head(10)
if "base (P31 85 % + P41)" not in top.index:
    top = pd.concat([top, tab.loc[["base (P31 85 % + P41)"]]])
tt = "<tr><th>Configuració</th><th>Sharpe</th><th>Rendiment anual %</th><th>Vol %</th><th>Caiguda màx. %</th></tr>" + "".join(
    f"<tr><td>{H.escape(k)}</td>" + "".join(f"<td>{validar._fmt(x)}</td>" for x in row) + "</tr>" for k, row in top.iterrows())
sec = [("3 · Quantes proves s'han fet abans?",
        "<div class=n>El DSR depèn de quantes proves s'han fet per arribar a P42. Al fitxer n'hi ha 7 (les variants de la cama Russell), "
        "però la sèrie P1-P42 i el registre del projecte en sumen centenars. El model tal com és:</div>"
        f"<table><tr><th>Proves comptades</th><th>DSR</th><th>≥ 0,70</th></tr>{dsr_t}</table>"),
       ("4 · Es pot millorar?",
        f"<div class=n>{len(M.columns)} configuracions escrites abans de provar-ne cap: pesos, risc igual per cama, "
        "reduir el Russell o la cartera en cada règim, objectiu de vol amb 4 finestres i les 6 altres cames Russell. "
        "Les 10 millors (Sharpe de tot el període, de 29/01/2020 a 30/04/2026):</div>"
        f"<table>{tt}</table>"
        + "<h3>La millor, «%s»: p de millora %s sense corregir, %s corregint per les %d proves</h3>" % (
            H.escape(best), validar._fmt(bat["diff_p"]), validar._fmt(min(1, bat["diff_p"] * (len(M.columns) - 1))), len(M.columns) - 1)
        + "<table>" + "".join(f"<tr><td>{H.escape(validar._ca(k))}</td><td class={'ok' if v else 'ko'}>{'✓' if v else '✗'}</td></tr>"
                              for k, v in bat["checks"].items()) + "</table>"
        + f"<div class=n>Walk-forward (cada any tria la millor amb les dades anteriors): Sharpe {validar._fmt(bat['wf_sharpe_ann'])} "
          f"contra {validar._fmt(bat['wf_baseline_same_years'])} del model actual els mateixos anys. Últims 12 mesos: "
          f"{validar._fmt(bat['holdout_sharpe_ann'])} contra {validar._fmt(bat['holdout_baseline_ann'])}. PBO {validar._fmt(bat['pbo'])}.</div>")]
std = validar.std_sections(r7, "mixA", label="cames Russell del fitxer")
wf33 = validar.wf_table(M, "base (P31 85 % + P41)")
std[0] = (std[0][0], std[0][1] + "<h3>Entre les %d millors possibles (secció 4)</h3>" % len(M.columns)
          + "<div class=n>Sharpe triant cada any: %s contra %s de la base els mateixos anys. Compara el Sharpe: el rendiment de les files «vol target» va palanquejat al 10 %%.</div>" % (
              validar._fmt(bat["wf_sharpe_ann"]), validar._fmt(bat["wf_baseline_same_years"])) + validar._tab(wf33, "Any"))
pbo_txt = ("<div class=n><b>Què vol dir el PBO.</b> Es talla la història en 16 trossos i es fan milers de repartiments: "
           "amb la meitat dels trossos es tria la millor configuració i es mira en quina posició queda a l'altra meitat. "
           "El PBO és la proporció de vegades que la triada queda per sota de la mitjana a la meitat no vista. 0,64 vol dir que "
           "en 2 de cada 3 repartiments la variant «guanyadora» acaba a la meitat dolenta: la tria entre variants és soroll. "
           "No vol dir que l'estratègia perdi diners, sinó que escollir P41 en lloc de B60 o A12 no aporta res demostrable. "
           "Per sota de 0,30 es considera bo; 0,50 és com triar a l'atzar.</div>")
sec.insert(0, ("El PBO, en paraules", pbo_txt))
page = validar.resum_html("P42 · P31 + P41", met, pd.concat([dl, fl], axis=1), b0, sections=sec + std,
                          note="Retorns diaris nets simulats del paquet P42 (2020-01-02 a 2026-04-30), benchmark RTY. "
                               "Futurs continus sense auditoria de venciments; l'històric ja s'havia fet servir per triar models.")
(out / "P42_resum.html").write_text(page, encoding="utf-8")
(out / "overfit_base.json").write_text(json.dumps(b0, indent=1, default=str))
