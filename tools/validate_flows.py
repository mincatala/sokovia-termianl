import json, sys
sys.path.insert(0, "/home/user/sokovia-termianl/research")
import numpy as np, pandas as pd
from sokoresearch import flows
y = pd.read_parquet("/mnt/project-files/research-hist/yahoo_daily.parquet")
px = flows.closes(y)
j = json.load(open("/tmp/val/dbmf.json"))["chart"]["result"][0]
adj = j["indicators"].get("adjclose", [{}])[0].get("adjclose") or j["indicators"]["quote"][0]["close"]
dbmf = pd.Series(adj, index=pd.to_datetime(j["timestamp"], unit="s").normalize(), name="DBMF").dropna()
dr = dbmf.pct_change()
tff = pd.DataFrame(json.load(open("/tmp/val/tff_es.json")))
tff["day"] = pd.to_datetime(tff.report_date_as_yyyy_mm_dd)
for c in ["open_interest_all", "lev_money_positions_long", "lev_money_positions_short"]: tff[c] = tff[c].astype(float)
tff = tff.set_index("day"); lev = (tff.lev_money_positions_long - tff.lev_money_positions_short) / tff.open_interest_all
res = {}
for name, f in (("nomura", flows.nomura_signal), ("bofa", flows.bofa_signal)):
    sig = f(px); w, ret = flows.book(sig, px)
    a = pd.concat([ret.rename("m"), dr], axis=1).dropna(); a = a[a.index >= "2019-06-01"]
    wk = (1 + a).resample("W-FRI").prod() - 1
    spx = w["SPY"].reindex(lev.index, method="ffill")
    b = pd.concat([spx.rename("m"), lev.rename("cftc")], axis=1).dropna(); b = b[b.index >= "2010-01-01"]
    b26 = b[b.index >= "2019-06-01"]
    res[name] = {"dbmf_daily": round(a.m.corr(a.DBMF), 3), "dbmf_weekly": round(wk.m.corr(wk.DBMF), 3), "n_days": len(a),
                 "cftc_level_2010": round(b.m.corr(b.cftc), 3), "cftc_level_2019": round(b26.m.corr(b26.cftc), 3),
                 "cftc_chg_4w": round(b.m.diff(4).corr(b.cftc.diff(4)), 3), "n_weeks": len(b)}
print(json.dumps(res, indent=1))
# supplementary (added after the CFTC check failed, so it is disclosed as such): DBMF's own rolling equity beta vs model SPY weight
r = px.pct_change()
eq = r[["SPY"]].join(dr, how="inner").dropna()
beta = eq.DBMF.rolling(63).cov(eq.SPY) / eq.SPY.rolling(63).var()
for name, f in (("nomura", flows.nomura_signal), ("bofa", flows.bofa_signal)):
    w, _ = flows.book(f(px), px)
    eqw = w[["SPY", "QQQ", "IWM", "EFA", "EWJ", "EEM"]].sum(axis=1)
    m = (eqw.rolling(63).mean()).reindex(beta.index)
    x = pd.concat([m, beta], axis=1).dropna()
    print(name, "rolling-63d DBMF equity beta vs model equity weight (63d avg): corr", round(x.iloc[:,0].corr(x.iloc[:,1]), 3), len(x))
