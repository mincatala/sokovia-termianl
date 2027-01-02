"""P45 (risk overlay for the P31 Nasdaq opening + P41 Russell portfolio, Pau's «Sokovia_P45»): QuantStats at
5-25 % vol targets, then can the overlay be improved, and does any improvement survive the overfitting battery?

Family written down before any run (every cell counts as a trial):
  * vol estimator (known at the close of t-1): 60d (Base), 20d, max(5,20,60) (P45), max(20,60), EWMA hl 10,
    EWMA hl 30, max(EWMA hl 5, 60d), downside semideviation 60d;
  * vol floor (the cap written as a floor, so it scales with the target): none, 2.5 %, 4 % (= cap 5 at 20 %), 6.67 % (= cap 3);
  * Nasdaq filter (half P31 that day, the study's own H1-H5): none, H1, H2, H3, H4, H5.
Leverage_t = target / max(estimator, floor), on the unfiltered portfolio (the study's «common multiplier»).
Input: the P45 package folder. Research only, not investment advice.

    python -I research/checks/p45/millores.py <P45 folder> <out folder> [prior trials]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sokoresearch import stats, validar  # noqa: E402

src, out = Path(sys.argv[1]), Path(sys.argv[2])
prior = int(sys.argv[3]) if len(sys.argv) > 3 else 0
out.mkdir(parents=True, exist_ok=True)
A = math.sqrt(252)
Q = .14778491812643194
TGT = validar.TARGETS


def read(n):
    return pd.read_csv(src / f"{n}.csv", index_col=0, parse_dates=True).sort_index()


y = read("returns")
r0 = y.mixA / 1e4                                          # unlevered net portfolio (P31 85 % + P41 15 %)
h, w = read("history"), read("weights").R
est = {
    "60d": r0.rolling(60).std(),
    "20d": r0.rolling(20).std(),
    "max(5,20,60)": pd.concat([r0.rolling(j).std() for j in (5, 20, 60)], axis=1).max(axis=1),
    "max(20,60)": pd.concat([r0.rolling(j).std() for j in (20, 60)], axis=1).max(axis=1),
    "EWMA10": np.sqrt((r0 ** 2).ewm(halflife=10, min_periods=20).mean()),
    "EWMA30": np.sqrt((r0 ** 2).ewm(halflife=30, min_periods=20).mean()),
    "max(EWMA5,60d)": pd.concat([np.sqrt((r0 ** 2).ewm(halflife=5, min_periods=20).mean()), r0.rolling(60).std()],
                                axis=1).max(axis=1),
    "semi60": np.sqrt((r0.clip(upper=0) ** 2).rolling(60).mean() * 2),
}
est = {k: (v.shift() * A) for k, v in est.items()}          # annual, known before the open
ix = est["60d"].dropna().index                              # 2020-03-25 on, as in the study
FLOORS = {"no floor": 0.0, "floor 2.5%": .025, "floor 4%": .04, "floor 6.7%": .2 / 3}


def ratio(x):
    return x / x.shift().rolling(60, min_periods=40).median()


def move(n):
    b = read(n)
    return np.log(b.p / b.pre)


m, b = move("ES"), move("RTY")
F = pd.DataFrame({"H1": h.z.abs() >= 3, "H2": ratio((h.hi - h.lo) / h.pre) >= 2,
                  "H3": ratio(np.log(h.p / h.pre).abs() / h.vol.replace(0, np.nan)) >= 2,
                  "H4": (m * h.side < 0) | (b * h.side < 0),
                  "H5": r0.rolling(5).std().shift() > r0.rolling(60).std().shift()}).reindex(ix)
F.loc[m.reindex(ix).isna() | b.reindex(ix).isna(), "H4"] = np.nan
traded = w.index.intersection(ix)
raw = {"no filter": r0.loc[ix]}
for j in F:
    cut = F[j].eq(True) & F.index.isin(traded)
    raw[j] = r0.loc[ix] - (1 - Q) * y.P31.loc[ix] / 1e4 * .5 * cut


def lev(e, floor, target):
    return target / np.maximum(est[e].loc[ix], floor)


def series(e, floor, filt, target=.20):
    return raw[filt] * lev(e, FLOORS[floor], target)


C = {f"{e} · {f} · {k}": series(e, f, k) for e in est for f in FLOORS for k in raw}
M = pd.DataFrame(C).fillna(0.0)
P45, BASE, H3 = "max(5,20,60) · floor 4% · no filter", "60d · no floor · no filter", "max(5,20,60) · floor 4% · H3"
assert abs(M[P45].std() * A - .15077) < 2e-4, M[P45].std() * A      # reproduces summary.csv
assert abs(M[H3].std() * A - .13250) < 2e-4, M[H3].std() * A


def dd(x):
    e = (1 + x).cumprod()
    return float((e / e.cummax().clip(lower=1) - 1).min())


def row(x):
    return {"Sharpe": stats.sharpe_ann(x, 252), "CAGR %": ((1 + x).prod() ** (252 / len(x)) - 1) * 100,
            "vol %": x.std() * A * 100, "max DD %": dd(x) * 100, "worst day %": x.min() * 100,
            "cVaR 1% %": x.nsmallest(max(1, len(x) // 100)).mean() * 100,
            "worst day ex 4 Sep 2020 %": x.drop(pd.Timestamp("2020-09-04"), errors="ignore").min() * 100}


tab = pd.DataFrame({k: row(x) for k, x in M.items()}).T.sort_values("Sharpe", ascending=False)
tab["worst day at P45 vol %"] = tab["worst day %"] * (tab.loc[P45, "vol %"] / tab["vol %"])
tab["worst day ex 4 Sep at P45 vol %"] = tab["worst day ex 4 Sep 2020 %"] * (tab.loc[P45, "vol %"] / tab["vol %"])
tab["cVaR 1% at P45 vol %"] = tab["cVaR 1% %"] * (tab.loc[P45, "vol %"] / tab["vol %"])
tab.to_csv(out / "millores_configs.csv")
best = tab.index[0]
best_tail = tab["worst day at P45 vol %"].idxmax()


def plac_shift(col, n=300, seed=0):
    """Same leverage path and same filter days, circularly shifted: keeps how much and how often, breaks when."""
    e, f, k = col.split(" · ")
    L = lev(e, FLOORS[f], .20).to_numpy()
    cut = (raw["no filter"] - raw[k]).to_numpy()
    base_r = raw["no filter"].to_numpy()
    obs = stats.sharpe((base_r - cut) * L)
    rng = np.random.default_rng(seed)
    T = len(L)
    hits = 0
    for _ in range(n):
        s1, s2 = (int(rng.integers(T // 10, T - T // 10)) for _ in range(2))
        hits += stats.sharpe((base_r - np.roll(cut, s2)) * np.roll(L, s1)) >= obs
    return (hits + 1) / (n + 1)


def boot_monthly(a, bcol, n=10000, seed=45):
    """Monthly block bootstrap of the Sharpe and worst-5 % -day difference (a − b), the study's own method."""
    g = pd.DataFrame({"a": a, "b": bcol}).groupby(a.index.to_period("M"))
    blocks = [v.to_numpy() for _, v in g]
    rng = np.random.default_rng(seed)
    d_sr, d_tail = [], []
    for _ in range(n):
        x = np.concatenate([blocks[i] for i in rng.integers(len(blocks), size=len(blocks))])
        sr = x.mean(0) / x.std(0, ddof=1) * A
        k = max(1, len(x) // 100)
        tl = np.sort(x, 0)[:k].mean(0)
        d_sr.append(sr[0] - sr[1]); d_tail.append(tl[0] - tl[1])
    return {"dSR_ci95": np.quantile(d_sr, [.025, .975]).round(3).tolist(), "p_dSR_le0": float(np.mean(np.array(d_sr) <= 0)),
            "dcVaR_ci95_pct": (np.quantile(d_tail, [.025, .975]) * 100).round(3).tolist(),
            "p_dcVaR_le0": float(np.mean(np.array(d_tail) <= 0))}


res = {"family": len(M.columns), "prior_trials": prior, "start": str(ix[0].date()), "end": str(ix[-1].date())}
for name, col in (("best_sharpe", best), ("P45", P45), ("P45+H3", H3)):
    bat = validar.battery(M, col, prior, placebo=plac_shift(col), baseline=BASE)
    bat["config"] = col
    bat["dsr_by_trials"] = {n: stats.deflated_sharpe(M[col], [stats.sharpe(M[c]) for c in M], n)["dsr"]
                            for n in (9, len(M.columns), 400, 800, 1600)}
    bat["boot_monthly_vs_base_at_equal_vol"] = boot_monthly(M[col], M[BASE] * (M[col].std() / M[BASE].std()))
    res[name] = bat
res["best_tail"] = best_tail

# tail claim, out of sample: each year pick the config with the best past cVaR at equal vol, hold it next year
def wf_tail(Mx):
    outs, picks = [], {}
    for yr in sorted(set(Mx.index.year))[2:]:
        p = Mx[Mx.index.year < yr]
        p = p / (p.std() * A) * .15
        k = p.apply(lambda x: x.nsmallest(max(1, len(x) // 100)).mean()).idxmax()
        picks[yr] = k
        outs.append(Mx.loc[Mx.index.year == yr, k])
    return pd.concat(outs), picks


wt, pk = wf_tail(M)
same = wt.index
res["wf_tail"] = {"picks": {int(k): v for k, v in pk.items()},
                  **{n: row(s.loc[same] / (s.loc[same].std() * A) * .15) for n, s in
                     (("wf_pick", wt), ("P45", M[P45]), ("Base", M[BASE]), ("P45+H3", M[H3]))}}
(out / "millores_overfit.json").write_text(json.dumps(res, indent=1, default=str))
M.to_csv(out / "millores_retorns.csv")

# QuantStats by vol target, the P45 rule and P45 + H3, in validar's format (columns = target)
def tgt_table(e, f, k):
    cols, levs = {}, {}
    for t in TGT:
        s = series(e, f, k, t)
        cols[f"{int(t * 100)}%"] = validar.qs_metrics(s, None)
        L = lev(e, FLOORS[f], t)
        levs[f"{int(t * 100)}%"] = {"avg lev": float(L.mean()), "max lev": float(L.max()),
                                    "p95 lev": float(L.quantile(.95)), "realised vol": validar.ann_vol(s)}
    return pd.DataFrame(cols), pd.DataFrame(levs)


mets = {}
for nm, col in (("P45", P45), ("P45+H3", H3), ("Base", BASE)):
    mt, lv = tgt_table(*col.split(" · "))
    mt.to_csv(out / f"metriques_quantstats_{nm}.csv"); lv.to_csv(out / f"palanquejament_{nm}.csv")
    mets[nm] = (mt, lv)
if "--html" in sys.argv:
    import quantstats as qs
    for t in TGT:
        for nm, col in (("P45", P45), ("P45+H3", H3)):
            e, f, k = col.split(" · ")
            qs.reports.html(series(e, f, k, t).rename(nm), benchmark=series("60d", "no floor", "no filter", t).rename("Base"),
                            output=str(out / f"QuantStats_{nm.replace('+', '_')}_vol{int(t * 100)}.html"),
                            title=f"{nm} · vol target {int(t * 100)}% · benchmark = Base (60d) at the same target",
                            periods_per_year=252)
print(tab.head(12).round(3).to_string())
print(tab.loc[[P45, H3, BASE]].round(3).to_string())
print(json.dumps(res, indent=1, default=str))

# one page for Pau, in Catalan, in validar's style
import html as H  # noqa: E402
fm = validar._fmt
KEYS = [k for k, _ in validar.KEY]


def key_block(nm):
    mt, lv = mets[nm]
    k = mt.loc[[x for x in KEYS if x in mt.index]].rename(index=dict(validar.KEY))
    l = lv.rename(index={"avg lev": "Palanquejament mitjà ×", "max lev": "Palanquejament màxim ×",
                         "p95 lev": "Palanquejament p95 ×", "realised vol": "Vol realitzada %"})
    l.loc["Vol realitzada %"] *= 100
    return pd.concat([k, l])


def tbl(df, first=""):
    h = f"<tr><th>{H.escape(first)}</th>" + "".join(f"<th>{H.escape(str(c))}</th>" for c in df.columns) + "</tr>"
    for i, rw in df.iterrows():
        h += f"<tr><td>{H.escape(str(i))}</td>" + "".join(f"<td>{H.escape(fm(v))}</td>" for v in rw) + "</tr>"
    return f"<table>{h}</table>"


def chk(b, title):
    rows = "".join(f"<tr><td>{H.escape(validar._ca(k))}</td><td class={'ok' if v else 'ko'}>{'✓' if v else '✗'}</td></tr>"
                   for k, v in b["checks"].items())
    bm = b["boot_monthly_vs_base_at_equal_vol"]
    return (f"<h3>{H.escape(title)} · {b['passed']} de {b['of']}</h3><div class=n>{H.escape(b['config'])} · Sharpe "
            f"{fm(b['sharpe_ann'])} · DSR {fm(b['dsr'])} · PBO {fm(b['pbo'])} · placebo p {fm(b.get('placebo_p'))} · "
            f"p de superar la base {fm(b.get('diff_p'))} · remostreig mensual a igual vol: ΔSharpe IC95 "
            f"[{fm(bm['dSR_ci95'][0])}, {fm(bm['dSR_ci95'][1])}], ΔcVaR IC95 [{fm(bm['dcVaR_ci95_pct'][0])}, "
            f"{fm(bm['dcVaR_ci95_pct'][1])}] %</div><table>{rows}</table>")


eq = pd.DataFrame({n: row(M[c] / (M[c].std() * A) * .15) for n, c in
                   (("Base 60 dies", BASE), ("P45", P45), ("P45 + H3", H3), ("Millor Sharpe", best))}).T
cap_days = int((lev("max(5,20,60)", .04, .20) >= 5 - 1e-9).sum())
dims = {}
for i, nmx in enumerate(("Estimador de vol", "Terra de vol", "Filtre Nasdaq")):
    g = tab.groupby(tab.index.str.split(" · ").str[i]).Sharpe
    dims[nmx] = pd.DataFrame({"Sharpe mitjà": g.mean(), "mínim": g.min(), "màxim": g.max()}).sort_values("Sharpe mitjà", ascending=False)
top = tab.head(10)[["Sharpe", "CAGR %", "vol %", "max DD %", "worst day at P45 vol %", "cVaR 1% at P45 vol %"]]
top = pd.concat([top, tab.loc[[P45, H3, BASE], top.columns]]).rename(columns={
    "CAGR %": "Rendiment anual %", "vol %": "Vol %", "max DD %": "Caiguda màx. %",
    "worst day at P45 vol %": "Pitjor dia a vol P45 %", "cVaR 1% at P45 vol %": "cVaR 1 % a vol P45 %"})
dsr = pd.DataFrame({n: res[k]["dsr_by_trials"] for n, k in (("P45", "P45"), ("P45 + H3", "P45+H3"), ("Millor Sharpe", "best_sharpe"))})
dsr.index = [f"{i} proves" for i in dsr.index]
wt_tab = pd.DataFrame({k: v for k, v in res["wf_tail"].items() if k != "picks"}).T.rename(index={"wf_pick": "Tria walk-forward"})
wt_tab = wt_tab[["Sharpe", "max DD %", "worst day %", "cVaR 1% %"]]
picks = ", ".join(f"{k}: {v}" for k, v in res["wf_tail"]["picks"].items())
css = ("body{font:14px/1.45 'Segoe UI',system-ui,sans-serif;margin:28px auto;max-width:1180px;color:#16202b;padding:0 16px}"
       "h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px;color:#00695c}h3{font-size:14px;margin:16px 0 6px}"
       "table{border-collapse:collapse;font-variant-numeric:tabular-nums;margin:4px 0 10px}"
       "td,th{border-bottom:1px solid #e3e7ec;padding:4px 10px;text-align:right;white-space:nowrap}"
       "td:first-child,th:first-child{text-align:left}th{background:#f3f6f8;font-weight:600}"
       ".ok{color:#0a7d4f;font-weight:700}.ko{color:#b3261e;font-weight:700}.n{color:#5b6773;font-size:12.5px}"
       "details summary{cursor:pointer;color:#00695c;margin:14px 0}")
body = (f"<h1>P45 · validació</h1><div class=n>Retorns diaris nets simulats del paquet P45, {res['start']} a {res['end']} "
        f"({len(ix)} dies). Cartera P31 85 % + P41 15 %, costos inclosos. {len(M.columns)} configuracions provades. "
        "L'històric ja s'havia fet servir per dissenyar P45 (selecció retrospectiva).</div>"
        "<h2>1 · Per objectiu de volatilitat</h2><div class=n>Regla P45 amb l'objectiu canviat: palanquejament = objectiu ÷ "
        "màxim de les vols a 5, 20 i 60 dies fins ahir, amb el límit 5× a 20 % escrit com un terra de vol del 4 % (així escala amb "
        f"l'objectiu: 1,25× a 5 %, 6,25× a 25 %). Amb l'objectiu del 20 %, P45 és al límit {cap_days} de {len(ix)} dies i dóna una vol real "
        "del 15 %: com que pren la vol més alta de tres, sempre queda per sota de l'objectiu. El Sharpe, el Sortino i les ràtios "
        "no canvien amb l'objectiu; el rendiment, les caigudes i el VaR hi escalen gairebé en proporció.</div>"
        "<h3>P45</h3>" + tbl(key_block("P45"), "Mètrica") + "<h3>P45 + H3 (Nasdaq a mitja mida els dies d'impacte alt)</h3>"
        + tbl(key_block("P45+H3"), "Mètrica") + "<h3>Base (60 dies, sense límit), per comparar</h3>" + tbl(key_block("Base"), "Mètrica")
        + "<h2>2 · A la mateixa volatilitat (15 %)</h2><div class=n>Comparar a objectius iguals enganya: P45 porta menys risc. "
          "Aquí totes les sèries estan escalades a posteriori a un 15 % de vol per veure si la forma del risc millora.</div>"
        + tbl(eq[["Sharpe", "CAGR %", "max DD %", "worst day %", "worst day ex 4 Sep 2020 %", "cVaR 1% %"]].rename(columns={
            "CAGR %": "Rendiment anual %", "max DD %": "Caiguda màx. %", "worst day %": "Pitjor dia %",
            "worst day ex 4 Sep 2020 %": "Pitjor dia sense el 4/9/2020 %", "cVaR 1% %": "cVaR 1 % %"}))
        + "<h2>3 · Proves d'overfitting</h2><div class=n>Les proves del gate, contra la base de 60 dies. El placebo desplaça en el temps "
          "el mateix camí de palanquejament i els mateixos dies de filtre: conserva quant i quantes vegades, trenca quan.</div>"
        + chk(res["P45"], "P45 tal com és") + chk(res["P45+H3"], "P45 + H3") + chk(res["best_sharpe"], "La millor de les 192")
        + "<h3>Sharpe deflactat segons quantes proves es compten</h3><div class=n>9 = les de l'estudi P45; 192 = aquesta família. "
          "La sèrie P1-P45 en porta moltes més sobre les mateixes dades.</div>" + tbl(dsr.T, "")
        + "<h2>4 · Es pot millorar?</h2><div class=n>Família escrita abans de provar-ne cap: 8 estimadors de vol × 4 terres × 6 filtres "
          "(cap, H1-H5 de l'estudi). Les 10 millors per Sharpe de tot el període, i P45, P45 + H3 i la base:</div>" + tbl(top, "Configuració")
        + "".join(f"<h3>{H.escape(k)}</h3>" + tbl(v, "") for k, v in dims.items())
        + "<h3>El risc de cua fora de mostra</h3><div class=n>Cada any, de 2022 a 2026, es tria la configuració amb el millor cVaR "
          f"dels anys anteriors (a igual vol) i es manté l'any següent. Tries: {H.escape(picks)}. Tot a 15 % de vol, els mateixos anys:</div>"
        + tbl(wt_tab.rename(columns={"max DD %": "Caiguda màx. %", "worst day %": "Pitjor dia %", "cVaR 1% %": "cVaR 1 % %"}), "")
        + "<h2>5 · Es pot automatitzar?</h2><ul>"
          "<li><b>La regla P45, sí, i és fàcil.</b> Només necessita els retorns nets diaris de la cartera fins ahir: abans de les 09.30 ET "
          "es calcula la vol a 5, 20 i 60 dies i surt el multiplicador del dia. Cap dada externa.</li>"
          "<li><b>H3 també</b>, però necessita el volum i el preu del NQ de 09.30 a 09.35 en temps real i la mediana de 60 sessions: "
          "un feed de futurs CME d'un minut (IBKR, Tradovate o similar, de pagament).</li>"
          "<li><b>L'execució real és el problema.</b> El multiplicador és fraccionari (1,1× a 5,5×) i els futurs van per contractes sencers: "
          "amb MNQ i M2K (micros) l'arrodoniment és gros si el compte és petit. Cal broker amb API, marge i control de venciments, i "
          "l'ordre s'ha de posar a les 09.35 ET (15.35 a Madrid) amb el PC encès.</li>"
          "<li><b>La validació, sí:</b> aquest script i l'eina validar.py es poden tornar a passar sols cada setmana amb els retorns nous "
          "(per exemple des de tools/autorun/daily.py), i així el registre fora de mostra creix sense tocar res.</li>"
          "<li><b>Recomanació:</b> primer en paper, com el bot del petroli, amb les regles congelades i el registre amb cadena de hash. "
          "Cap variant passa el gate, i el paper és l'única manera d'aconseguir una mostra nova.</li></ul>"
        + "<details><summary>Totes les mètriques de QuantStats de P45 per objectiu</summary>" + tbl(mets["P45"][0], "Mètrica") + "</details>"
        "<p class=n>Recerca, no una recomanació. Not investment advice.</p>")
(out / "P45_resum.html").write_text(f"<!DOCTYPE html><html lang=ca><meta charset=utf-8><title>P45 · validació</title>"
                                    f"<style>{css}</style>{body}</html>", encoding="utf-8")
