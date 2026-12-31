"""Paper record of the Treasury month-end trade in 2026 with 2 ZF (5-year) futures, IBKR costs.
Entry at the settlement-time close of business day -4, exit at the close of the last business day.
Prices: Yahoo daily closes. The contract a trader would hold is used when Yahoo has it (ZF=F front, ZFZ26, ZFH27);
for Feb, Mar, May and Jun the right contract (next one after first notice) has no Yahoo history and the front month
is used instead (calendar spread moves over 3 days are a tick or two). Usage: python zf_paper_2026.py <yahoo json dir> <out dir>"""
import json, sys, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

SRC, OUT = sys.argv[1], sys.argv[2]
N, MULT, CAP = 2, 1000.0, 50000.0
COST_RT = 2 * (0.85 + 0.80 + 0.02 + 7.8125 / 2)          # per contract round trip: commission, CBOT fee, NFA, half tick
USE = {1: ("ZF=F", "H26"), 2: ("ZF=F", "H26*"), 3: ("ZF=F", "H26/M26*"), 4: ("ZF=F", "M26"), 5: ("ZF=F", "M26*"),
       6: ("ZFZ26.CBT", "Z26*"), 7: ("ZF=F", "U26"), 8: ("ZFZ26.CBT", "Z26"), 9: ("ZFZ26.CBT", "Z26"),
       10: ("ZFZ26.CBT", "Z26"), 11: ("ZFH27.CBT", "H27"), 12: ("ZFH27.CBT", "H27")}

def load(s):
    r = json.load(open(f"{SRC}/{s}.json"))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    f = pd.Series(q["close"], index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return f[~f.index.duplicated(keep="last")]

px = {s: load(s) for s in {u[0] for u in USE.values()}}
cal = px["ZF=F"].index
cal = cal.append(pd.DatetimeIndex(["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31"])).unique().sort_values()
cal = cal[(cal >= "2026-01-01") & (cal <= "2026-12-31")]
fd = pd.read_parquet("/mnt/project-files/research-hist/fred_daily.parquet")
eu = fd[fd.sid == "DEXUSEU"].assign(d=lambda x: pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index("d").v.sort_index()

rows = []
for m in range(1, 13):
    days = cal[cal.month == m]
    ent, ex = days[-4], days[-1]
    sym, ctr = USE[m]
    p = px[sym]
    pin = p.get(ent, np.nan); pout = p.get(ex, np.nan)
    done = not np.isnan(pout)
    gross = (pout - pin) * MULT * N if done else np.nan
    cost = COST_RT * N
    fx = float(eu[:ex].iloc[-1]) if done else np.nan
    rows.append(dict(mes=f"2026-{m:02d}", contrato=ctr, entrada=ent.date(), salida=ex.date(), precio_entrada=round(pin, 6),
                     precio_salida=round(pout, 6) if done else None, ticks=round((pout - pin) * 128) if done else None,
                     bruto_usd=round(gross, 2) if done else None, coste_usd=round(cost, 2),
                     neto_usd=round(gross - cost, 2) if done else None, eurusd=round(fx, 4) if done else None,
                     neto_eur=round((gross - cost) / fx, 2) if done else None, estado="cerrada" if done else "pendiente"))
T = pd.DataFrame(rows)
T.to_csv(f"{OUT}/zf_paper_2026_operaciones.csv", index=False)
c = T[T.estado == "cerrada"]
eq = CAP + c.neto_eur.cumsum()
dd = (eq - eq.cummax()).min()
summ = dict(operaciones=len(c), ganadoras=int((c.neto_eur > 0).sum()), neto_eur=round(c.neto_eur.sum()),
            mejor=round(c.neto_eur.max()), peor=round(c.neto_eur.min()), max_dd_eur=round(dd), costes_eur=round((c.coste_usd / c.eurusd).sum()))
print(T.to_string(index=False)); print(summ)
json.dump(summ, open(f"{OUT}/zf_paper_2026_resumen.json", "w"), indent=1)

fig, ax = plt.subplots(1, 2, figsize=(11, 4), dpi=150, gridspec_kw=dict(width_ratios=[1.4, 1]))
x = pd.to_datetime(c.salida)
ax[0].step([pd.Timestamp("2026-01-01")] + list(x), [0] + list(c.neto_eur.cumsum()), where="post", color="#2a6df4", lw=2)
ax[0].axhline(0, color="#999", lw=0.8); ax[0].set_title("Paper 2026 · 2 ZF fin de mes · neto acumulado (€)", fontsize=10, loc="left")
ax[0].grid(alpha=0.25); [s.set_visible(False) for s in (ax[0].spines["top"], ax[0].spines["right"])]
ax[1].bar(c.mes.str[5:], c.neto_eur, color=["#16a34a" if v > 0 else "#dc2626" for v in c.neto_eur], width=0.7)
ax[1].axhline(0, color="#999", lw=0.8); ax[1].set_title("Neto por operación (€)", fontsize=10, loc="left")
ax[1].grid(axis="y", alpha=0.25); [s.set_visible(False) for s in (ax[1].spines["top"], ax[1].spines["right"])]
fig.text(0.01, 0.01, "Precios Yahoo (cierre diario); costes IBKR. Feb, Mar, May, Jun con el contrato front como aproximación. No es consejo de inversión.", fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f"{OUT}/zf_paper_2026.png")
