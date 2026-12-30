import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
H='/mnt/project-files/research-hist/'
y=pd.read_parquet(H+'yahoo_daily.parquet'); print(y.columns.tolist(), y.sym.unique()[:60], y.ts.min())
A=y.pivot_table(index='ts',columns='sym',values='ac').sort_index()
def rsi(c,n): d=c.diff(); u=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+u/dn)
def rule(c,th=10,cost=2e-4):
    r=c.pct_change(); ma200=c.rolling(200).mean(); ma5=c.rolling(5).mean(); x=rsi(c,2)
    pos=pd.Series(0.0,index=c.index); inpos=False
    for i in range(len(c)):
        if not inpos and x.iloc[i]<th and c.iloc[i]>ma200.iloc[i]: inpos=True
        elif inpos and c.iloc[i]>ma5.iloc[i]: inpos=False
        pos.iloc[i]=1.0 if inpos else 0.0
    p=pos.shift(1).fillna(0)   # signal at close, trade next close? use next-day open unavailable -> next close entry (delay 1)
    p=pos.shift(2).fillna(0)
    pnl=p*r-p.diff().abs()*cost
    return pnl,p
for s in ['SPY','QQQ','IWM','DIA','EFA','EEM','XLK','XLF','XLE','XLV','XLI','XLY','XLP','XLU','GLD','TLT']:
    if s not in A: continue
    c=A[s].dropna(); pnl,p=rule(c); out=[]
    for a,b in (('1990','2012'),('2013','2026')):
        q=pnl[a:b]; pp=p[a:b]; 
        if len(q)<300: out.append('  n/a'); continue
        exp=pp.mean(); bh=c.pct_change()[a:b]
        out.append(f"{a}-{b}: Sharpe {q.mean()/q.std()*np.sqrt(252):+.2f} ret/yr {q.mean()*252*100:+.1f}% inmkt {exp:.0%} perday-in {q[pp>0].mean()*1e4:+.1f}bp vs bh-day {bh.mean()*1e4:+.1f}bp trades {int((pp.diff()>0).sum())}")
    print(s,c.index[0].year,' | '.join(out))
