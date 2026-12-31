# Reversió a la mitjana · 7 proves registrades a PREREG-reversio.md
import sys;sys.path.insert(0,'/tmp/res')
import pandas as pd,numpy as np,json,warnings;warnings.filterwarnings('ignore')
from pp_pre import P0,mkcal,early
from statistics import NormalDist
CB=1.8e-4;NF=1e-4;rng=np.random.default_rng(2027)
cal=mkcal(['NQ','ES'],pd.Timestamp('2006-01-05'),pd.Timestamp('2026-05-01'))
def piv(f,k):return P0[f][k].reindex(cal).reindex(columns=range(570,960))
F={}
for f in ['NQ','ES']:
  O,H,L,C=[piv(f,k) for k in ['Open','High','Low','Close']]
  E=O[959].fillna(C.ffill(axis=1)[958])
  F[f]=dict(O=O,H=H,L=L,C=C,E=E.values,C58=C.ffill(axis=1)[958].values,HH=H.loc[:,570:958].max(1).values,LL=L.loc[:,570:958].min(1).values,
            O900=O.bfill(axis=1)[900].values,O585=O.bfill(axis=1)[585].values,O841=O.bfill(axis=1)[841].values)
n=len(cal);yr=cal.year
def sr(x):x=np.asarray(x);return np.sqrt(252)*x.mean()/x.std() if x.std()>0 else 0.0
def nwt(x):
  x=np.asarray(x);m=x.mean();e=x-m;T=len(e);g=e@e/T
  for L in range(1,6):g+=2*(1-L/6)*(e[L:]@e[:-L])/T
  return m/np.sqrt(g/T)
# ---------- generic trade -> daily series
def series(trades,mtm):
  """trades: list of (d,k,side). mtm[d]: array of close-to-close (E) returns per day. daily pnl on days d+1..d+k, costs on day d+1"""
  s=np.zeros(n)
  for d,k,side,cost in trades:
    for j in range(1,k+1):
      if d+j<n:s[d+j]+=side*mtm[d+j]
    if d+1<n:s[d+1]-=cost
  return s
def placebo(trades,pool,pertrade):
  act=np.mean([pertrade(d,k,s) for d,k,s,_ in trades]);R=[]
  for _ in range(2000):
    dd=rng.choice(pool,size=len(trades));R.append(np.nanmean([pertrade(d,k,s) for d,(_,k,s,__) in zip(dd,trades)]))
  return act,np.mean(np.array(R)>=act)
OUT={}
def report(name,ser,trades,disc,conf,halves,pertrade,extra=None):
  res={}
  for lab,(a,b) in {'disc':disc,'conf':conf,'h1':halves[0],'h2':halves[1]}.items():
    m=(cal>=a)&(cal<=b);res[lab]=round(sr(ser[m]),2)
  m=(cal>=conf[0])&(cal<=conf[1]);idx=np.where(m)[0];tc=[t for t in trades if m[t[0]]]
  res['n_conf']=len(tc);res['t_conf']=round(nwt(ser[m]),2)
  act,p=placebo(tc,idx[:-5],pertrade);res['bp_trade_conf']=round(act*1e4,1);res['placebo_p']=round(p,4)
  if extra:res.update(extra)
  OUT[name]=dict(res=res,ser=ser);print(name,res)
# ---------- D1 on futures (confirmation 2006-2026; discovery on index daily below)
def d1_fut(f,rule):
  X=F[f];E=X['E'];mtm=np.r_[np.nan,E[1:]/E[:-1]-1]
  ibs=(X['C58']-X['LL'])/(X['HH']-X['LL'])
  rday=np.r_[np.nan,X['C58'][1:]/E[:-1]-1];sig=pd.Series(mtm).rolling(20).std().shift().values
  tr=[];busy=-1
  for d in range(21,n-3):
    if d<=busy:continue
    if rule=='R1a' and ibs[d]<0.2:tr.append((d,1,1,CB+NF))
    if rule=='R1c' and ibs[d]>0.8:tr.append((d,1,-1,CB+NF))
    if rule=='R1b' and rday[d]<=-1.5*sig[d]:tr.append((d,3,1,CB+3*NF));busy=d+3
  ptr=lambda d,k,s:(s*(E[min(d+k,n-1)]/E[d]-1)-(CB+k*NF))
  return series(tr,np.nan_to_num(mtm)),tr,ptr
# ---------- D1 discovery on index daily 1990-2005
def yahoo(sym):
  r=json.load(open(f'/tmp/mr/y_{sym}.json'))['chart']['result'][0];q=r['indicators']['quote'][0]
  df=pd.DataFrame({k:q[k] for k in ['open','high','low','close']},index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna()
  return df[~df.index.duplicated()]
def d1_idx(sym,rule,a='1990-01-01',b='2005-12-31'):
  df=yahoo(sym);C=df.close.values;ibs=((df.close-df.low)/(df.high-df.low)).values;m=len(df)
  ret=np.r_[np.nan,C[1:]/C[:-1]-1];sig=pd.Series(ret).rolling(20).std().shift().values;s=np.zeros(m);busy=-1
  for d in range(21,m-3):
    if d<=busy:continue
    if rule=='R1a' and ibs[d]<0.2:s[d+1]+=ret[d+1]-CB-NF
    if rule=='R1c' and ibs[d]>0.8:s[d+1]+=-ret[d+1]-CB-NF
    if rule=='R1b' and ret[d]<=-1.5*sig[d]:
      for j in (1,2,3):s[d+j]+=ret[d+j]
      s[d+1]-=CB+3*NF;busy=d+3
  S=pd.Series(s,index=df.index)[a:b];return sr(S)
for rule in ['R1a','R1b','R1c']:
  disc=np.mean([d1_idx('%5EGSPC',rule),d1_idx('%5ENDX',rule)])
  sers=[];trs=[];pts=[]
  for f in ['NQ','ES']:
    s,t,p=d1_fut(f,rule);sers.append(s);trs.append(t);pts.append(p)
  ser=(sers[0]+sers[1])/2
  # placebo on combined: average of the two instruments' trade returns, using NQ trades and ES trades pooled
  tr=[(d,k,s_,c) for d,k,s_,c in trs[0]]+[(d+100000,k,s_,c) for d,k,s_,c in trs[1]]
  def ptr(d,k,s_,pts=pts):return pts[1](d-100000,k,s_) if d>=100000 else pts[0](d,k,s_)
  # placebo pool must respect instrument: do separately and average
  res={}
  m=(cal>=pd.Timestamp('2006-01-05'));idx=np.where(m)[0][:-5]
  a0,p0=placebo(trs[0],idx,pts[0]);a1,p1=placebo(trs[1],idx,pts[1])
  OUT[rule]=dict(res=dict(disc_idx_1990_05=round(disc,2),conf_06_26=round(sr(ser),2),h06_15=round(sr(ser[cal<='2015-12-31']),2),h16_26=round(sr(ser[cal>='2016-01-01']),2),
     NQ=round(sr(sers[0]),2),ES=round(sr(sers[1]),2),n_NQ=len(trs[0]),n_ES=len(trs[1]),t=round(nwt(ser),2),bp_NQ=round(a0*1e4,1),bp_ES=round(a1*1e4,1),placebo_p=round(max(p0,p1),4),p_NQ=p0,p_ES=p1),ser=ser)
  print(rule,OUT[rule]['res'])
pd.to_pickle(OUT,'/tmp/mr/d1.pkl')
