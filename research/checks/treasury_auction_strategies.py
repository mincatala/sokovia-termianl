import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
exec(open('/tmp/opt/long.py').read().split("rows=[]")[0])
A=pd.read_csv('/tmp/opt/auc/auctions.csv',parse_dates=['d'])
idx=R.index; pos={d:i for i,d in enumerate(idx)}
def flags(ks,yrs=None):
    f=pd.Series(0.0,index=idx)
    for _,x in A.iterrows():
        if yrs is not None and x.yrs not in yrs: continue
        if x.d in pos:
            for k in ks:
                j=pos[x.d]+k
                if 0<=j<len(idx): f.iloc[j]=1
    return f
post=flags([1,2,3]); pre=flags([-3,-2,-1]); me=win.astype(float)
post_mid=flags([1,2,3],[3,10,30]); post_late=flags([1,2,3],[2,5,7])
r=R['DGS5']
def st(p,lab):
    out=[]
    for a,b in (('1990','2007'),('2008','2025-12-23')):
        x=(p*r)[a:b].dropna(); e=p[a:b].mean()
        out.append(f"{a}: Sharpe {x.mean()/x.std()*np.sqrt(252):+.2f} bp/día-en {((p*r)[a:b][p[a:b]>0].mean())*1e4:+.1f} exp {e:.0%}")
    print(f"{lab:38s}"," | ".join(out))
st(me,'month-end last 3')
st(post,'post-auction +1..+3 (all)')
st(post*(1-me),'post-auction excl. month-end days')
st(post_mid*(1-me),'post mid-month auctions (3/10/30y)')
st(post_late*(1-me),'post late-month auctions (2/5/7y) excl ME')
st(-pre*(1-me),'short pre-auction -3..-1 excl ME')
st(((me+post)>0).astype(float),'month-end OR post-auction')
comb=((me+post)>0).astype(float)-pre*(1-((me+post)>0))
st(comb,'long ME/post, short pre')
st(me-pre*(1-me),'ME long + short pre-auction (excl ME)')
for k in ([-5,-4,-3,-2,-1],[-2,-1],[-1,0]):
    pr=flags(k); st(-pr*(1-me),f'short pre {k} excl ME'); st(me-pr*(1-me),f'ME + short pre {k}')
# by tenor groups
st(-flags([-3,-2,-1],[2,5,7])*(1-me),'short pre late-month (2/5/7)')
st(-flags([-3,-2,-1],[3,10,30])*(1-me),'short pre mid-month (3/10/30)')
print('--- net of 1 bp per side (ZF) ---')
for lab,p in (('short pre [-2,-1] excl ME',-flags([-2,-1])*(1-me)),('short pre [-3..-1] excl ME',-pre*(1-me)),('ME',me)):
    for a,b in (('1990','2007'),('2008','2025-12-23')):
        x=(p*r-p.diff().abs()*1e-4)[a:b].dropna(); print(lab,a,f"Sharpe {x.mean()/x.std()*np.sqrt(252):+.2f} ann {x.mean()*252*1e4:+.0f}bp trades/yr {p[a:b].diff().abs().sum()/2/ (len(x)/252):.0f}")
