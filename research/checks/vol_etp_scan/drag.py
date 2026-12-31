"""Leveraged-ETP drag between twins. UVXY resets to L x the daily move of the same index VIXY tracks 1x (L = 2 before
28 Feb 2018, 1.5 after). Held without daily rebalancing, short 1 $ UVXY + long L $ VIXY is flat on the first-order move,
collects the drag (L^2 - L)/2 x daily variance and pays the convexity (L^2 - L)/2 x (horizon return)^2. It earns only if
the index mean-reverts within the horizon (variance ratio < 1): retail holders of UVXY pay the drag, the static hedger
keeps what the convexity does not take back. Rebalanced every h trading days; P&L per 1 $ short; no borrow fee here."""
import numpy as np, pandas as pd
END, MID, CH = '2025-12-23', '2018-12-31', pd.Timestamp('2018-02-28')
H = '/mnt/project-files/research-hist/'
d = pd.concat([pd.read_parquet(H + 'yahoo_vix_etp.parquet'), pd.read_parquet(H + 'yahoo_vol.parquet')])
d['d'] = pd.to_datetime(d.ts).dt.tz_localize(None).dt.normalize(); d = d.drop_duplicates(['sym', 'd'], keep='last')
C = d.pivot(index='d', columns='sym', values='ac').loc[:END, ['UVXY', 'VIXY', 'SVXY']].dropna()
lr = np.log(C.VIXY).diff().dropna()
def vr(x, h):
    return x.rolling(h).sum().iloc[::h].var() / (h * x.var())
for per, sl in [('2011-18', slice(None, MID)), ('2019-25', slice(MID, None))]:
    print(per, 'variance ratio VIXY', {h: round(vr(lr.loc[sl], h), 2) for h in (5, 10, 21, 63)})
rows = []
for h in (5, 10, 21):
    starts = C.index[::h]
    out = []
    for i in range(len(starts) - 1):
        a, b = starts[i], starts[i + 1]
        if a < CH <= b: continue
        L = 2.0 if a < CH else 1.5
        u, v = C.UVXY.loc[b] / C.UVXY.loc[a] - 1, C.VIXY.loc[b] / C.VIXY.loc[a] - 1
        out.append((b, -u + L * v))
    s = pd.Series(dict(out))
    for per, sl in [('2011-18', slice(None, MID)), ('2019-25', slice(MID, None))]:
        x = s.loc[sl]
        rows.append(dict(h=h, per=per, n=len(x), mean_pct=x.mean() * 100, ann_pct=x.mean() * 252 / h * 100, sharpe=x.mean() / x.std() * np.sqrt(252 / h),
                         worst_pct=x.min() * 100, hit=(x > 0).mean()))
print(pd.DataFrame(rows).round(2).to_string(index=False))
