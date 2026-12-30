"""Round 2: core CPI from the bottom up (SPEC2_core_bottomup.md, fixed before this run).

python3 bottomup.py [work dir] [--confirm]
  Development scores (2012-17, 2018-Feb 2023) always; the confirmation sample (Apr 2023-Mar 2025) only with --confirm,
  and only if both forecasts' development pass rule is printed as met.
Inputs: FRED csv (curl, into the work dir), research-hist/manheim_muvvi.parquet (Cox Automotive), ff_consensus*.parquet.
"""
import os, subprocess, sys
import numpy as np, pandas as pd
from surprise import dm

H = '/mnt/project-files/research-hist/'
W = next((a for a in sys.argv[1:] if not a.startswith('--')), '/tmp/fredwork')
CONFIRM = '--confirm' in sys.argv
os.makedirs(W, exist_ok=True)


def fred(sid):
    f = os.path.join(W, sid + '.csv')
    if not os.path.exists(f) or open(f).read(1) == '<':
        subprocess.run(['curl', '-s', '-m', '60', '-o', f, f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}'], check=True)
    d = pd.read_csv(f)
    d.columns = ['d', 'v']
    d['v'] = pd.to_numeric(d.v, errors='coerce')
    return pd.Series(d.v.values, index=pd.to_datetime(d.d)).dropna()


def mom(s):
    m = s.groupby(s.index.to_period('M')).mean()
    return (m / m.shift(1) - 1) * 100


SKIP = lambda p: pd.Period('2020-03', 'M') <= p <= pd.Period('2021-06', 'M')
core = mom(fred('CPILFESL'))
C = {k: mom(fred(sid)) for k, sid in [('oer', 'CUSR0000SEHC'), ('rent', 'CUSR0000SEHA'), ('lodg', 'CUSR0000SEHB'), ('used', 'CUSR0000SETA02'),
                                       ('new', 'CUSR0000SETA01'), ('air', 'CUSR0000SETG01'), ('trsv', 'CUSR0000SAS4'), ('medsv', 'CUSR0000SAM2'),
                                       ('medgd', 'CUSR0000SAM1'), ('app', 'CPIAPPSL'), ('hh', 'CUSR0000SAH3'), ('rec', 'CPIRECSL'),
                                       ('edu', 'CPIEDUSL'), ('oth', 'CPIOGSSL')]}
mh = pd.read_parquet(H + 'manheim_muvvi.parquet')
manh = mom(pd.Series(mh.idx.values, index=pd.to_datetime(mh.month)))
jet = mom(fred('DJFUELUSGULF'))
used_lvl = fred('CUSR0000SETA02')
used_lvl = used_lvl.groupby(used_lvl.index.to_period('M')).mean()
used12 = (used_lvl / used_lvl.shift(12) - 1) * 100


def L(s, n):          # value n months before
    return s.shift(n)


def A(s, n):          # average of the n months before
    return s.shift(1).rolling(n).mean()


X = {  # regressors per component, all known before CPI(T) is released (own data to T-1; Manheim and jet fuel to T)
    'oer': lambda s: [L(s, 1), L(s, 2), L(s, 3), L(s, 6)],
    'rent': lambda s: [L(s, 1), L(s, 2), L(s, 3), L(s, 6)],
    'lodg': lambda s: [A(s, 12)],
    'used': lambda s: [manh, L(manh, 1), L(manh, 2), L(s, 1)],
    'new': lambda s: [A(s, 3), L(manh, 2)],
    'air': lambda s: [jet, L(jet, 1), L(s, 1)],
    'trsv': lambda s: [A(s, 3), L(used12, 6)],
    'medsv': lambda s: [A(s, 3), A(s, 12)],
}
own12 = lambda s: [A(s, 12)]
FR = {}
for k, s in C.items():
    cols = (X.get(k) or own12)(s)
    FR[k] = pd.concat([s.rename('y')] + [c.rename(f'x{i}') for i, c in enumerate(cols)], axis=1)
CM = pd.concat(C, axis=1)


def forecast(T):
    """Bottom-up forecast of core m/m for month T, from data before CPI(T)."""
    f = {}
    for k, D in FR.items():
        tr = D[(D.index < T) & (D.index >= pd.Period('1999-01', 'M'))].dropna()
        tr = tr[[not SKIP(p) for p in tr.index]]
        x = D.loc[T].drop('y') if T in D.index else None
        if len(tr) < 60 or x is None or x.isna().any():
            return None
        b = np.linalg.lstsq(np.c_[np.ones(len(tr)), tr.iloc[:, 1:].values], tr.y.values, rcond=None)[0]
        f[k] = b[0] + np.dot(b[1:], x.values)
    wtr = pd.concat([core.rename('core'), CM], axis=1)
    wtr = wtr[(wtr.index < T)].dropna().iloc[-60:]
    w = np.linalg.lstsq(wtr[list(C)].values, wtr.core.values, rcond=None)[0]
    return float(np.dot(w, [f[k] for k in C]))


def run(ff):
    rows = []
    for r, x in ff.set_index('ref').iterrows():
        T = pd.Period(r, 'M')
        if SKIP(T):
            continue
        bu = forecast(T)
        if bu is not None:
            rows.append(dict(ref=r, ts=x.ts, y=x.actual, cons=x.cons, bu=bu))
    R = pd.DataFrame(rows).sort_values('ts').reset_index(drop=True)
    comb = []
    for i in range(len(R)):          # consensus + b (bottom-up - consensus), b from earlier releases only
        tr = R.iloc[:i]
        if len(tr) < 24:
            comb.append(np.nan)
            continue
        g, s = (tr.bu - tr.cons).values, (tr.y - tr.cons).values
        b = float(np.dot(g, s) / np.dot(g, g))
        comb.append(R.cons[i] + b * (R.bu[i] - R.cons[i]))
    R['comb'] = comb
    return R


def score(R, label):
    out = []
    for per, a, z in label:
        x = R[(R.ts >= a) & (R.ts < z)].dropna()
        ec = (x.y - x.cons).values
        for m in ('bu', 'comb'):
            e = (x.y - x[m]).values
            s, p = dm(e, ec, 0)
            out.append(dict(model=m, per=per, n=len(x), rmse=np.sqrt((e ** 2).mean()), rmse_cons=np.sqrt((ec ** 2).mean()),
                            skill=1 - np.sqrt((e ** 2).mean() / (ec ** 2).mean()), dm=s, p=p, p_adj=min(1, 2 * p),
                            hit=np.mean(np.abs(e) < np.abs(ec)), sign=np.mean(np.sign(x[m] - x.cons)[x.y != x.cons] == np.sign(x.y - x.cons)[x.y != x.cons])))
    return pd.DataFrame(out)


if __name__ == '__main__':
    dev = pd.read_parquet(H + 'ff_consensus.parquet')
    R = run(dev[dev.key == 'corecpi'])
    T = score(R, [('2012-17', '2012-01-01', '2018-01-01'), ('2018-23', '2018-01-01', '2023-04-01')])
    pd.set_option('display.width', 200)
    print(T.round(3).to_string(index=False))
    ok = {m: all(T[(T.model == m)].skill > 0) for m in ('bu', 'comb')}
    print('development pass (better than the consensus in both halves):', ok)
    R.to_csv('/tmp/bottomup_dev.csv', index=False)
    if '--trial2b' in sys.argv:  # registered follow-up (SPEC2, trial 2b): one look at Apr 2023-Mar 2025 whatever development said
        from math import comb
        cf = pd.read_parquet(H + 'ff_consensus_2325.parquet')
        Rc = run(pd.concat([dev[dev.key == 'corecpi'], cf[cf.key == 'corecpi']]))
        Tc = score(Rc, [('2023-25', '2023-04-01', '2025-04-01')])
        print(Tc.round(3).to_string(index=False))
        x = Rc[(Rc.ts >= '2023-04-01') & (Rc.y != Rc.cons)].dropna()
        for m in ('bu', 'comb'):
            k, n = int((np.sign(x[m] - x.cons) == np.sign(x.y - x.cons)).sum()), len(x)
            print(m, f'sign right {k} of {n}, one-sided binomial p', round(sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n, 3))
        Rc[Rc.ts >= '2023-04-01'].to_csv('/tmp/bottomup_2b.csv', index=False)
    if CONFIRM:
        if not any(ok.values()):
            print('confirmation not run: nothing passed development')
        else:
            cf = pd.read_parquet(H + 'ff_consensus_2325.parquet')
            Rc = run(pd.concat([dev[dev.key == 'corecpi'], cf[cf.key == 'corecpi']]))
            print(score(Rc, [('confirm', '2023-04-01', '2025-04-01')]).round(3).to_string(index=False))
