import sys;sys.path.insert(0,'/tmp/res')
import pandas as pd,numpy as np,json,warnings;warnings.filterwarnings('ignore')
from pp_pre import P0,mkcal
CB=1.8e-4;NF=1e-4;rng=np.random.default_rng(99)
sr=lambda x:np.sqrt(252)*np.mean(x)/np.std(x) if np.std(x)>0 else 0.0
def yahoo(sym):
  r=json.load(open(f'/tmp/mr/y_{sym}.json'))['chart']['result'][0];q=r['indicators']['quote'][0]
  df=pd.DataFrame({k:q[k] for k in ['open','high','low','close']},index=pd.to_datetime(r['timestamp'],unit='s').normalize()).dropna()
  df=df[~df.index.duplicated()];return df[(df.high>df.low)]
def idx_r1a(sym):
  df=yahoo(sym);C=df.close.values;ibs=((df.close-df.low)/(df.high-df.low)).values;ret=np.r_[np.nan,C[1:]/C[:-1]-1]
  s=np.zeros(len(df));tr=[]
  for d in range(21,len(df)-1):
    if ibs[d]<0.2:s[d+1]=ret[d+1]-CB-NF;tr.append(d)
  return pd.Series(s,index=df.index),tr,ret,df.index
def fut_r1a(f,start):
  cal=mkcal([f],pd.Timestamp(start),pd.Timestamp('2026-05-01'))
  O,H,L,C=[P0[f][k].reindex(cal).reindex(columns=range(570,960)) for k in ['Open','High','Low','Close']]
  E=O[959].fillna(C.ffill(axis=1)[958]).values;C58=C.ffill(axis=1)[958].values;HH=H.loc[:,570:958].max(1).values;LL=L.loc[:,570:958].min(1).values
  ibs=(C58-LL)/(HH-LL);ret=np.r_[np.nan,E[1:]/E[:-1]-1];s=np.zeros(len(cal));tr=[]
  for d in range(21,len(cal)-1):
    if ibs[d]<0.2:s[d+1]=ret[d+1]-CB-NF;tr.append(d)
  return pd.Series(np.nan_to_num(s),index=cal),tr,ret,cal
def plac(tr,ret,lo,hi):
  act=np.nanmean([ret[d+1] for d in tr]);pool=np.arange(lo,hi-1)
  R=np.array([np.nanmean(ret[rng.choice(pool,size=len(tr))+1]) for _ in range(2000)]);return act,R
rows=[];pooled_act=[];pooled_R=[]
names={'%5EGDAXI':'DAX','%5EFTSE':'FTSE 100','%5EN225':'Nikkei 225','%5ESTOXX50E':'Euro Stoxx 50','%5EFCHI':'CAC 40','%5EHSI':'Hang Seng','%5EAXJO':'ASX 200','%5EGSPTSE':'TSX','%5EDJI':'Dow Jones','%5ERUT':'Russell 2000'}
SER={}
for sym,nm in names.items():
  s,tr,ret,ix=idx_r1a(sym);m=(ix>='2006-01-01')&(ix<='2026-12-31');lo,hi=np.where(m)[0][[0,-1]]
  trc=[d for d in tr if m[d]];act,R=plac(trc,ret,lo,hi);pooled_act.append(act);pooled_R.append(R)
  pre=s[(ix<'2006-01-01')&(ix>='1990-01-01')]
  rows.append(dict(mercat=nm,sr_06_26=round(sr(s[m]),2),sr_06_15=round(sr(s[(ix>='2006')&(ix<'2016')]),2),sr_16_26=round(sr(s[ix>='2016']),2),n=len(trc),bp=round(act*1e4,1),p=round((R>=act).mean(),4),sr_pre06=round(sr(pre),2) if len(pre)>500 else None))
  SER[nm]=s
for f,st in [('YM','2006-01-05'),('RTY','2017-07-10')]:
  s,tr,ret,ix=fut_r1a(f,st);act,R=plac(tr[1:],ret,21,len(ix));pooled_act.append(act);pooled_R.append(R)
  rows.append(dict(mercat=f+' futur',sr_06_26=round(sr(s),2),sr_06_15=round(sr(s[ix<'2016']),2) if f=='YM' else None,sr_16_26=round(sr(s[ix>='2016']),2),n=len(tr),bp=round(act*1e4,1),p=round((R>=act).mean(),4)))
  SER[f]=s
T=pd.DataFrame(rows);print(T.to_string())
idx=T.iloc[:10];print('mean SR 10 indices',round(idx.sr_06_26.mean(),3),'positive',int((idx.sr_06_26>0).sum()),'/10')
pa=np.mean(pooled_act);pR=np.mean(np.array(pooled_R),0);print('pooled placebo p',(pR>=pa).mean())
# cash S&P 500 and Nasdaq-100 by period (descriptive)
for sym in ['%5EGSPC','%5ENDX']:
  s,tr,ret,ix=idx_r1a(sym)
  print(sym,{p:round(sr(s[(ix>=a)&(ix<=b)]),2) for p,(a,b) in {'1990-99':('1990','1999-12-31'),'2000-05':('2000','2005-12-31'),'2006-15':('2006','2015-12-31'),'2016-26':('2016','2026-12-31')}.items()})
pd.to_pickle({'T':T,'SER':SER},'/tmp/mr/rep.pkl')
