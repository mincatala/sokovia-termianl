"""Point-in-time weekly FX dossiers for the Claude FX agent, the playbook control and the memory probe.

Everything for decision day t is computed from rows known by t (H.10 noon fix of t; yields closed by t; REER 75 days
after its month starts; CFTC at its release time; VIX and S&P closes of t-1, since they close after the noon fix;
release and meeting days as scheduled). Dates and price levels are hidden: rates are shown as differentials and
changes, prices as returns, the VIX as a percentile, time as «week N». Currency names stay because the theory
(dollar smile, safe-haven funders, commodity currencies) needs them.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sokoresearch import paths  # noqa: E402
from sokoresearch.fx1 import CCYS, load  # noqa: E402
from sokoresearch.fx2 import _cot, _reer  # noqa: E402

RH = Path(os.environ.get("SOKO_RH", "/mnt/attach/project-files/research-hist"))
if os.environ.get("FXAGENT_DATA"):  # one folder with every input (the bundle in the project files)
    RH = paths.HIST = Path(os.environ["FXAGENT_DATA"])
EVERY = 5
FIRST = "2001-01-02"


def _yahoo(sym):
    y = pd.read_parquet(RH / "yahoo_daily.parquet", filters=[("sym", "==", sym)])
    s = y.set_index(pd.to_datetime(y.ts).dt.tz_localize(None).dt.normalize()).c.astype(float)
    return s[~s.index.duplicated(keep="last")].sort_index()


def _events():
    fomc = pd.to_datetime(pd.read_csv(RH / "fomc_scheduled.csv").fomc_date)
    ecb = pd.to_datetime(pd.read_csv(RH / "ecb_meetings.csv").date)
    a = pd.concat([pd.read_parquet(RH / "alfred_releases.parquet"), pd.read_parquet(RH / "alfred_more.parquet")])
    rel = a[a.sid.isin(["PAYEMS", "CPIAUCSL"])].copy()
    rel["d"] = pd.to_datetime(rel.tk).dt.tz_convert(None).dt.normalize()
    rel = rel.drop_duplicates(["sid", "d"])
    return {"USD": sorted(set(fomc)), "EUR": sorted(set(ecb)),
            "US data": sorted(set(rel.d))}


class Panel:
    def __init__(self):
        r = pd.read_parquet(paths.HIST / "g10_rates.parquet")
        self.usd, self.y2, self.pol = load()
        idx = self.usd.index
        al = lambda k: r[r.k == k].pivot_table(index="date", columns="ccy", values="v").sort_index() \
            .reindex(columns=CCYS).pipe(lambda d: d.reindex(d.index.union(idx)).ffill(limit=8).reindex(idx))
        self.r6, self.r12 = al("r6"), al("r12")
        self.f6 = 2 * self.r12 - self.r6  # 6×12 forward: «in 6M»
        lu = np.log(self.usd)
        self.ix = lu.sub(lu.mean(axis=1), axis=0)
        self.dl = lu.diff()
        self.reer = _reer(idx)  # −deviation (log) vs 10y mean
        self.cot = _cot(idx)    # −z (contrarian sign); we show +z
        vix = pd.read_csv(RH / "vixcls.csv", parse_dates=["observation_date"]).set_index("observation_date").VIXCLS
        vix = pd.to_numeric(vix, errors="coerce").dropna()
        spx = _yahoo("^GSPC")
        sh = lambda s: s.reindex(s.index.union(idx)).ffill().shift(1).reindex(idx)  # close of t-1 at the noon fix of t
        self.vix, self.spx = sh(vix), sh(spx)
        self.ev = _events()
        self.idx = idx
        self.pairs = [(a, b) for i, a in enumerate(CCYS) for b in CCYS[i + 1:]]
        self._cross()

    def _cross(self):
        G = {}
        for a, b in self.pairs:
            lp = np.log(self.usd[a] / self.usd[b])
            s = (self.y2[a] - self.y2[b]) * 100
            dlp, ds = lp.diff(), s.diff()
            beta = dlp.rolling(252, min_periods=126).cov(ds) / ds.rolling(252, min_periods=126).var()
            gap = beta.clip(lower=0) * (s - s.shift(20)) - (lp - lp.shift(20))
            gz = gap / gap.rolling(504, min_periods=252).std()
            sd20 = dlp.rolling(63, min_periods=40).std() * np.sqrt(20)
            G[a + b] = pd.DataFrame({"lp": lp, "ds20": s - s.shift(20), "dfx20": lp - lp.shift(20), "beta": beta,
                                     "gap": gap, "gz": gz, "sd20": sd20, "tr126": lp - lp.shift(126)})
        self.X = G

    def decision_days(self, start=FIRST, end=None):
        d = self.idx[(self.idx >= start) & ((self.idx <= end) if end else True)]
        return d[::EVERY]

    # ------------------------------------------------------------------ the dossier
    def state(self, t):
        """Numbers known at t, keyed by real names (used by the control and turned into text for the agent)."""
        i = self.idx.get_loc(t)
        g = lambda df, k=0: df.iloc[i - k]
        polm = g(self.pol).mean()
        cur = {}
        for c in CCYS:
            vol = self.dl[c].iloc[max(0, i - 62):i + 1].std() * np.sqrt(252) if c != "USD" else np.nan
            cur[c] = {"pol_vs_avg": g(self.pol)[c] - polm, "dpol_63": g(self.pol)[c] - g(self.pol, 63)[c],
                      "y2_vs_avg": g(self.y2)[c] - g(self.y2).mean(), "dy2_5": (g(self.y2)[c] - g(self.y2, 5)[c]) * 100,
                      "dy2_20": (g(self.y2)[c] - g(self.y2, 20)[c]) * 100, "df6_20": (g(self.f6)[c] - g(self.f6, 20)[c]) * 100,
                      "ix_20": (g(self.ix)[c] - g(self.ix, 20)[c]) * 100, "ix_126": (g(self.ix)[c] - g(self.ix, 126)[c]) * 100,
                      "reer_dev": -g(self.reer)[c] * 100, "cftc_z": -g(self.cot)[c], "vol_vs_usd": vol * 100}
        v = self.vix.iloc[max(0, i - 251):i + 1]
        risk = {"vix_pct_1y": float((v <= v.iloc[-1]).mean() * 100) if v.notna().any() else np.nan,
                "vix_chg_5d_pct": float((v.iloc[-1] / v.iloc[-6] - 1) * 100) if len(v) > 6 else np.nan,
                "spx_20d": float((self.spx.iloc[i] / self.spx.iloc[i - 20] - 1) * 100),
                "spx_vs_200d": float((self.spx.iloc[i] / self.spx.iloc[max(0, i - 199):i + 1].mean() - 1) * 100)}
        crosses = {}
        for k, f in self.X.items():
            r = f.iloc[i]
            if np.isfinite(r.sd20):
                crosses[k] = {kk: float(r[kk]) for kk in ("ds20", "dfx20", "beta", "gap", "gz", "sd20", "tr126")}
        nxt = {}
        for k, days in self.ev.items():
            fut = [d for d in days if d >= t]
            if fut:
                nxt[k] = int(((self.idx > t) & (self.idx <= fut[0])).sum())
        return {"t": t, "i": i, "cur": cur, "risk": risk, "x": crosses, "events_in_sessions": nxt}

    def text(self, st, week, open_trades=()):
        """The dossier as the agent reads it: no dates, no levels."""
        f = lambda x, d=1: "—" if x is None or not np.isfinite(x) else f"{x:+.{d}f}"
        L = [f"WEEK {week} · decision at today's noon New York fix; entry at the next fix.", "",
             "CURRENCIES (rates in % vs the G10 average, changes in bp, index returns in % vs an equal-weighted basket)",
             "ccy | policy vs avg | Δpolicy 3M | 2Y vs avg | Δ2Y 5d | Δ2Y 20d | Δ«in 6M» 20d | index 20d | index 126d | real rate vs 10y avg % | CFTC spec z | vol vs USD %"]
        for c, d in st["cur"].items():
            L.append(" | ".join([c, f(d["pol_vs_avg"], 2), f(d["dpol_63"], 2), f(d["y2_vs_avg"], 2), f(d["dy2_5"], 0), f(d["dy2_20"], 0),
                                 f(d["df6_20"], 0), f(d["ix_20"]), f(d["ix_126"]), f(d["reer_dev"]), f(d["cftc_z"]), f(d["vol_vs_usd"])]))
        r = st["risk"]
        L += ["", f"RISK: VIX percentile over 1 year {r['vix_pct_1y']:.0f} · VIX change 5d {f(r['vix_chg_5d_pct'], 0)} % · "
                  f"S&P 500 20d {f(r['spx_20d'])} % · S&P vs 200-day average {f(r['spx_vs_200d'])} %", "",
              "CROSSES with the largest repricing gap (A/B: long A; Δ2Y spread 20d in bp; Δcross 20d %; beta = % per 100 bp; gap z vs 2y; σ20 = 20-session σ %; trend 126d %)",
              "cross | Δ2Y spread 20d | Δcross 20d | beta | gap z | σ20 | trend 126d"]
        top = sorted(st["x"].items(), key=lambda kv: -abs(kv[1]["gz"]) if np.isfinite(kv[1]["gz"]) else 0)[:10]
        for k, x in top:
            L.append(" | ".join([k[:3] + "/" + k[3:], f(x["ds20"], 0), f(x["dfx20"] * 100), f(x["beta"] * 1e4, 2), f(x["gz"]), f(x["sd20"] * 100, 2), f(x["tr126"] * 100)]))
        L += ["", "σ20 of every other cross (%): " + ", ".join(f"{k[:3]}/{k[3:]} {x['sd20'] * 100:.2f}" for k, x in st["x"].items() if k not in dict(top))]
        ev = st["events_in_sessions"]
        L += ["", "NEXT EVENTS (sessions from now): " + (", ".join(f"{'Fed' if k == 'USD' else 'ECB' if k == 'EUR' else 'US CPI/payrolls'} in {v}" for k, v in ev.items()) or "none known")
              + " · other central banks' meetings are not in this dossier"]
        L += ["", "OPEN TRADES: " + ("; ".join(f"#{o['id']} {o['side']} {o['a']}/{o['b']} {o['sess']} sessions, {o['R']:+.2f} R" for o in open_trades) or "none")]
        return "\n".join(L)


def main(argv):
    P = Panel()
    t = P.decision_days()[-1] if len(argv) < 2 else pd.Timestamp(argv[1])
    t = P.idx[P.idx <= t][-1]
    print(P.text(P.state(t), 1))


if __name__ == "__main__":
    main(sys.argv)
